#!/usr/bin/env python3
"""Trace the first missing A4 observation using logs in temporary v0.0.6 translation units."""
import argparse
import csv
import gzip
import io
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
from dynamics import HERE,prepare
from score import write


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--app-root',type=Path,required=True)
    ap.add_argument('--run',type=Path,required=True,help='Directory produced by dynamics.py')
    ap.add_argument('--core-lib',type=Path)
    args=ap.parse_args()
    cpp=args.app_root.resolve()/'app/src/main/cpp'
    src=[cpp / f for f in re.findall(r'^\s*([\w/]+\.cpp)\s*$',(cpp/'core_sources.cmake').read_text(),re.M)]
    def insert(text,anchor,statement):
        if text.count(anchor)!=1:
            raise ValueError('Expected v0.0.6 source')
        return text.replace(anchor,statement+'\n'+anchor)
    def source(f):
        return '#include <cstdio>\n'+(cpp/'mono'/f).read_text()
    with gzip.open(args.run/'frames.csv.gz','rt') as f:
        traces={(r['mode'],float(r['ms'])):r for r in csv.DictReader(f)
            if (r['key'],r['scene'],r['motion'],r['sr'],r['ref'])==('A4','clear','fast','48000','440')}
    _,_,_,pcm=prepare('A4','clear','fast',48000,440)
    with tempfile.TemporaryDirectory() as folder:
        d=Path(folder)
        cand=source('candidates.cpp')
        cand=insert(cand,'                if (measured && f >= 880.0',r'''
                if (ctx_.sequence_>=95 && ctx_.sequence_<=100 && measured && f>420 && f<460)
                    std::fprintf(stderr,"merge,%llu,%.6f,%.7f,%.7f,%d\n",
                             static_cast<unsigned long long>(ctx_.sequence_),peaks.bin,rawPool[i],f,
                             int(nearestStiffPeak(peaks,rawPool[i],1.0)!=nullptr));
''')
        scoring=source('scoring.cpp')
        scoring=insert(scoring,'        if (!has1fSeed && !hasUnitHarmonicGcd',r'''
        if (ctx_.sequence_>=95 && ctx_.sequence_<=100 && seedF>420 && seedF<460) {
            const auto* pk=nearestPeak(peaks,seedF,8.);
            std::fprintf(stderr,"fit,%llu,%.6f,%.7f,%.7f,%.7f,%d,%d,%d,%d,%u,%.7f\n",
                static_cast<unsigned long long>(ctx_.sequence_),peaks.bin,seedF,pk?pk->hz:0.,
                std::min(.14*seedF,std::max(.62*peaks.bin,.0048*seedF)),int(has1fSeed),
                int(hasUnitHarmonicGcd(initialFit.evidence)),int(pllBackedCont),
                int(!has1fSeed&&!hasUnitHarmonicGcd(initialFit.evidence)&&!pllBackedCont),
                initialFit.evidence,lockIn_.carrierF0());
        }
''')
        persist=source('persistence.cpp')
        persist=insert(persist,'    const unsigned maxPllCoastHops',r'''
    if (ctx_.sequence_>=95 && ctx_.sequence_<=100) {
       double competitor=0.0;
       for (int s=1;s<=hop.nActiveVoices;++s) {
           const auto& c=hop.stateObs[static_cast<std::size_t>(s)];
           if (c.valid && std::abs(cents(c.hz,hop.prePllF0))>((hop.onsetActive||semitoneOverlapHops_>0)?62.:85.)
             && c.score>=(hop.strongMode?1.62:1.45) && !CausalPitchHmm::isUpperIntegerOvertone(c.hz,hop.prePllF0)) {
                competitor=c.hz;
                break;
           }
       }
       std::fprintf(stderr,"coast,%llu,%.6f,%d,%u,%d,%d,%d,%d,%u,%.7f,%.7f,%.6f\n",
                static_cast<unsigned long long>(ctx_.sequence_),hop.peaks.bin,
                int(hmm_.isVoiced()),hmm_.voicedHops_,int(hop.inAttackBlank),int(hop.hardPluckOnset),
                int(hop.onsetActive),int(lockIn_.hasPartialSurge()),pllCoastHops_,
                competitor,hop.prePllF0,hop.prePllConf);
    }
''')
        paths=[]
        for s,f in [(cand,'candidates.cpp'),(scoring,'scoring.cpp'),(persist,'persistence.cpp')]:
            paths.append(d/f)
            paths[-1].write_text(s)
        rest=[p for p in src if p.name not in {f.name for f in paths}]
        exe=d/'trace'
        subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-O3','-Wall','-Wextra','-Werror',
             '-I'+str(cpp),HERE/'probe.cpp',*paths,*([args.core_lib] if args.core_lib else rest),
             '-pthread','-o',exe],check=True)
        events=[]
        for mode in ('standard','strong'):
            proc=subprocess.run([exe,'48000','440',mode],input=pcm,capture_output=True,check=True)
            for s,tracked,hz,target,ring,conf,phase,ring_c in csv.reader(io.StringIO(proc.stdout.decode())):
                ms=round(int(s)/48-500,7)
                if ms<0:
                    continue
                r=traces.pop((mode,ms))
                assert int(tracked)==bool(r['measured_c'])
                if int(tracked):
                    assert round(1200*math.log2(float(hz)/440),7)==float(r['measured_c'])
                    assert round(1200*math.log2(float(target)/440),7)==float(r['target_c'])
                assert round(float(conf),7)==float(r['confidence'])
                assert int(ring)==bool(r['phase_rad'])
                if int(ring):
                    assert round(float(phase),7)==float(r['phase_rad'])
                    assert round(float(ring_c),7)==float(r['ring_c'])
            collected={}
            names=dict(merge='retained_hz measured_hz retained_fit',
                       fit='seed_hz actual_hz downward_hz has1f gcd pll_backed rejected mask carrier_hz',
                       coast='voiced voiced_hops blank hard_attack onset surge coast_hops competitor_hz prepll_hz prepll_conf')
            for row in csv.reader(io.StringIO(proc.stderr.decode())):
                typ,frame,bin_hz,*values=row
                k=(int(frame),bin_hz)
                collected.setdefault(k,{})[typ]=dict(zip(names[typ].split(),values,strict=True))
            for (frame,bins),logs in sorted(collected.items()):
                if 'coast' in logs:
                    result=dict(mode=mode,frame=frame,ms=round(frame*1144/48-500,4),bin_hz=bins)
                    for kind,fields in names.items():
                        for name in fields.split():
                            result[name]=logs.get(kind,{}).get(name,'')
                    events.append(result)
        assert not traces
        write(args.run/'initial.csv',events)


if __name__=='__main__':
    main()
