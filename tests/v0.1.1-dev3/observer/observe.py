"""Build a temporary host-only observer. Compare the unmodified public frames by digest."""
import sys,csv,subprocess,os,io,argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'v0.1.1-dev2/continuity'))
from probe import signal,sha,save,compile_driver,REF,MODES

def instrument(cpp,core,out):
    out.mkdir(parents=True,exist_ok=True)
    src=(cpp/'mono/strobe.cpp').read_text()
    src=src.replace('double offset, level, spread;', 'double offset, level, spread, change;')
    src=src.replace('std::abs(f - g)};', 'std::abs(f - g), g - f};')
    part=src[src.index('void MonoEngine::refineTurn'):src.index('bool MonoEngine::trebleCarrier')]
    new=part.replace('return;', '{ cause=__LINE__; return; }')
    anchor='    const bool continuing = turn_.end + n == end && turn_.target == pitch.targetHz;'
    assert new.count(anchor)==1
    new=new.replace(anchor,anchor+'\n'+(here/'monitor.txt').read_text())
    new=new.replace('pitch = tracked(line, pitch.targetHz);','action = 5; pitch = tracked(line, pitch.targetHz);')
    new=new.replace('pitch = tracked(next,','action = weak ? 3 : 2; pitch = tracked(next,').replace(
        'pitch = tracked(corrected,','action = continuing ? 4 : 1; pitch = tracked(corrected,')
    new=new.replace('    if (disagree > agree','    partials=agree; discord=disagree;\n    if (disagree > agree')
    text='#include <cstdio>\n'+src.replace(part,new)
    (out/'observe.cpp').write_text(text)
    import shutil
    shutil.copyfile(core,out/'observed.a')
    subprocess.run([os.getenv('CXX','g++'),'-O3','-Wall','-Wextra','-Werror','-std=c++17','-I'+str(cpp),'-c',out/'observe.cpp','-o',out/'core_20.o'],check=True)
    subprocess.run(['ar','rcs',out/'observed.a',out/'core_20.o'],check=True)
    return compile_driver(cpp.parents[3],out/'observed.a',out)

def run(o):
    exe=instrument(o.app/'app/src/main/cpp',o.core,o.scratch)
    def trial(row):
        i,s,m,route=int(row['seed']),row['scene'],row['mode'],row['route']
        pcm,sr,f,ref,t,c=signal(i,s)
        z=subprocess.run([exe,str(sr),str(ref),m,route,str(f)],input=pcm,capture_output=True,check=True)
        assert sha(z.stdout)==row['stream']
        records=[]
        a=np.loadtxt(io.BytesIO(z.stdout),delimiter=',')
        prev=-1
        for line in z.stderr.decode().splitlines():
            vals=line.split(',')
            item=dict(zip('frame guide target pre actual pending action reason postdip supported onset level power f g before levelBefore agree disagree bridges'.split(),vals,strict=True))
            k=int(item['frame'])
            if k<prev: records.clear()
            if k>=len(a): continue
            prev=k
            true=np.interp(a[k,0]/sr,t,c)
            records.append(dict(seed=i,scene=s,mode=m,route=route,truth=true,hz=f,**item))
        return records
    rows=list(csv.DictReader(o.streams.open()))
    with ThreadPoolExecutor(o.jobs) as pool:
        log=[r for group in pool.map(trial,rows) for r in group]
    save(o.out,log)
    print(len(rows),'streams identical;',len(log),'refineTurn calls')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('app','core','out','scratch'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--streams',type=Path,default=REF/'candidate.csv')
    p.add_argument('--jobs',type=int,default=2)
    run(p.parse_args())
