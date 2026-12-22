"""Run the portable core under GCC address and undefined behavior sanitizers."""
from pathlib import Path
import argparse
import csv
import json
import os
import subprocess
import tempfile
import numpy as np

HERE=Path(__file__).resolve().parent
DEV=HERE.parents[1]

def exercise(a):
    cpp=a.app/'app/src/main/cpp'
    core=json.loads((DEV/'validation/v018/build/build.json').read_text())['core_files']
    targets=sorted({r['id'] for r in csv.DictReader((HERE/'prestudy/results/late-queue.csv').open())})
    assert len(targets)==24
    env=dict(os.environ,UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1',ASAN_OPTIONS='abort_on_error=1:detect_leaks=0')
    with tempfile.TemporaryDirectory()as folder:
        exe=Path(folder)/'safe'
        cmd=['g++','-std=c++17','-O1','-no-pie','-fno-omit-frame-pointer','-fsanitize=address,undefined',
             '-fno-sanitize-recover=all','-Wall','-Wextra','-I'+str(cpp),*[cpp/unit for unit in core],
             DEV/'tests/real/play.cpp','-pthread','-o',exe]
        subprocess.run(cmd,check=True)
        print('Compiled',len(core),'units with address and undefined behavior sanitizers (leak check disabled)',flush=True)
        for sr in [44100,48000]:
            t=np.arange(sr*6)/sr
            time=np.maximum(t-.28,0.)
            d=np.interp(time,[0.5,0.8,1.7,1.79,2.4,2.9,3.4],[0,17,17,4,4,-12,0])
            amplitude=(time>0)*np.minimum(1,time*60)*.25*np.exp(-.2*time)
            amplitude*=1-.995*np.exp(-((time-1.75)/.05)**2)
            amplitude[t>5.5]=0
            for freq in (16.35,115.,220.,494.,1109.,4150.):
                phase=2*np.pi*np.cumsum(freq*2**(d/1200)/sr)
                sound=amplitude*sum((.62 if k==3 else 1/k)*np.sin(phase*k+.88*k)
                                    for k in range(1,6) if freq*k<.47*sr)
                sound.astype('=f4').tofile(Path(folder)/str(freq))
            for mode,route in [('standard','direct'),('strong','mic')]:
                cases=[a.pcm/(x+'-'+str(sr)+'-'+route) for x in targets]
                cases.extend(Path(folder)/str(f) for f in (16.35,115.,220.,494.,1109.,4150.))
                result=subprocess.check_output([exe,str(sr),mode,'-',route],env=env,
                     input=('\n'.join(map(str,cases))+'\n').encode()).splitlines()
                assert sum(x.startswith(b'sample,tracked,') for x in result)==len(cases)
                print(sr,mode,route,len(cases),'inputs',sum(1 for x in result if x and x[0:1].isdigit()),'hops OK',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--pcm',type=Path,required=True)
    p.add_argument('--app',type=Path,required=True)
    exercise(p.parse_args())
