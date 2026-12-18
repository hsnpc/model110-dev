#!/usr/bin/env python3
"""Inspect the A4 fast-turn dropout using logs in temporary v0.0.6 translation units."""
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
        eng=source('mono_engine.cpp')
        eng=insert(eng,'    analyseMidrange(hop, nsdf);',r'''
    std::fprintf(stderr, "%llu,%.7f,%.5f,", static_cast<unsigned long long>(result.inputSamples),
                 hop.prePllF0,hop.prePllConf);''')
        def checkpoint(s):
            return insert(s[0],s[1],r'''
    std::fprintf(stderr, "%.5f,", hop.stateObs[62].valid ? hop.stateObs[62].score : 0.0);''')
        for tag in ('    mergeShortWindow(hop, bootShort);','    updatePersistence(hop);',
                    '    const double hmmEnvRms =','        verifyTreble(hop);',
                    '    return selectAndPublish(hop, result, hmmEnvRms);'):
            eng=checkpoint((eng,tag))
        sel=source('selection.cpp')
        sel=insert(sel,'    const SwipeCandidate win = hmm_.step',r'''
    std::fprintf(stderr, "%d,%.7f,%.5f,%.7f,", hmm_.activeState_,hop.stateObs[62].hz,
                 hop.stateObs[62].score,hmmEnvRms);''')
        sel=insert(sel,'    if (!win.valid) {',r'''
    std::fprintf(stderr, "%d,%u\n", hmm_.activeState_,hmm_.releaseGuardHops_);''')
        tr=source('tracker.cpp')
        tr=insert(tr,'        nextLog[s] = bestPrior + lObs;',r'''
        if (s==62) std::fprintf(stderr, "%d,%d,%.5f,", cand.valid,zombieTailBlocked,lObs);''')
        paths=[]
        for s,f in [(eng,'mono_engine.cpp'),(sel,'selection.cpp'),(tr,'tracker.cpp')]:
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
            names='sample pll_hz pll_conf mid_score merged_score persist_score suppress_score verify_score active_before hmm_hz hmm_score rms valid tail_blocked log_observation active_after guard_remaining'.split()
            for row in csv.reader(io.StringIO(proc.stderr.decode())):
                ms=round(int(row[0])/48-500,7)
                if 1000<=ms<2650:
                    if len(row)!=len(names):
                        raise ValueError(row)
                    events.append(dict(mode=mode,ms=ms,**dict(zip(names,row))))
        assert not traces
        write(args.run/'gaptrace.csv',events)


if __name__=='__main__':
    main()
