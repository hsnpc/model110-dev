#!/usr/bin/env python3
"""Trace v0.0.6 candidates in temporary copies. Require identical public output."""
import argparse
from pathlib import Path
import csv
import tempfile
import os
import subprocess
import math
import numpy as np
import soundfile as sf
from measure import HERE,DEV,build,write,sha

CALLS=['analyseMidrange(hop, nsdf);','mergeShortWindow(hop, bootShort);',
       'mergeLongWindow(hop, result, nsdf);','mergeSubBass(hop);','updatePersistence(hop);',
       'suppressOvertones(hop);','verifyTreble(hop);']
TRACE=r'''
    const double goal = std::atof(std::getenv("BENCHMARK_HZ"));
    auto point = [&](const char *stage) {
        const SwipeCandidate* pick=nullptr;
        for (const auto& item:hop.stateObs)
            if(item.valid && item.hz>0 && std::abs(std::log2(item.hz/goal))*1200 < 50 &&
               (!pick || item.score>pick->score)) pick=&item;
        std::fprintf(stderr, "%llu,%s,%.6f,%.5f,%.5f\n",
            static_cast<unsigned long long>(result.inputSamples),stage,
            pick?pick->hz:0.,pick?pick->score:0.,pick?pick->clarity:0.);
    };
'''


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--app-root',type=Path,default=DEV.parent/'InstrumentTuner110_Android')
    p.add_argument('--corpus',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    cpp=a.app_root.resolve()/'app/src/main/cpp'
    cxx=os.getenv('CXX','g++')
    a.out.mkdir(exist_ok=True,parents=True)
    res=[]
    with tempfile.TemporaryDirectory() as folder:
        w=Path(folder)
        regular,info=build(a.app_root.resolve(),w)
        if info['reference_sources_match'] is not True:raise ValueError('Needs original v0.0.6 sources')
        traced=w/'trace'
        def read(name):
            return '#include <cstdio>\n#include <cstdlib>\n'+(cpp/'mono'/name).read_text()
        src=read('mono_engine.cpp')
        for call in CALLS:
            assert src.count(call)==1
            src=src.replace(call,(TRACE if call==CALLS[0] else '')+call+'\n    point("'+call.split('(')[0]+'");')
        (w/'engine.cpp').write_text(src)
        sel=read('selection.cpp')
        sel=sel.replace('const SwipeCandidate win = hmm_.step',TRACE+'\n    point("beforeHMM");\n    const SwipeCandidate win = hmm_.step')
        sel=sel.replace('    if (!win.valid) {',r'''
    std::fprintf(stderr,"%llu,winner,%.6f,%.5f,%.5f\n",
                 static_cast<unsigned long long>(result.inputSamples),
                 win.valid?win.hz:0.,win.valid?win.score:0.,win.valid?win.clarity:0.);
    if (!win.valid) {''',1)
        (w/'sel.cpp').write_text(sel)
        subprocess.run([cxx,'-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(cpp),HERE/'play.cpp',
                      w/'engine.cpp',w/'sel.cpp',w/'core.a','-pthread','-o',traced],check=True)
        with (a.corpus/'clips.csv').open() as f:
            clips={r['id']:r for r in csv.DictReader(f)}
        for m in [80,92,104]:
            for v in range(1,5):
                name=f'meta_{m:03}_{v}'
                path=a.corpus/clips[name]['clip']
                assert sha(path)==clips[name]['clip_sha256']
                x,sr=sf.read(path)
                assert sr==48000
                pcm=w/'in.f32'
                x[:sr].astype('=f4').tofile(pcm)
                for mode in ['standard','strong']:
                    args=[str(sr),mode,pcm,'direct']
                    plain=subprocess.check_output([regular,*args],text=True)
                    r=subprocess.run([traced,*args],capture_output=True,text=True,check=True,
                                     env=dict(os.environ,BENCHMARK_HZ=str(440*2**((m-69)/12))))
                    if r.stdout!=plain: raise ValueError('Public output changed')
                    positions={int(f['sample']):f for f in csv.DictReader(plain.splitlines())}
                    data={}
                    for s,stage,hz,score,clarity in csv.reader(r.stderr.splitlines()):
                        data[int(s),stage]=(hz,score,clarity)
                    for n,fr in positions.items():
                        if n<sr//2:continue
                        for stage in [c.split('(')[0] for c in CALLS]+['beforeHMM','winner']:
                            hz,score,clarity=data.get((n,stage),('','',''))
                            res.append(dict(id=name,mode=mode,ms=round(1000*n/sr-500,3),stage=stage,
                                  hz=hz,score=score,clarity=clarity,public_hz=fr['hz']))
    write(a.out/'trace.csv',res)
    print('24 identical public frame streams,',len(res),'stage rows')
if __name__=='__main__':main()
