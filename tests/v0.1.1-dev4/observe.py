"""Trace cycle termination in a temporary translation unit. Retain only digest-verified observations."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import tempfile, subprocess, csv, io, os, sys
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'v0.1.1-dev3/curves'))
from sweep import render, save, sha, compile_driver
from confirm import sample
from probe import signal
old=here.parents[1]/'validation/v0.1.1-dev3'
def read(p):return list(csv.DictReader(p.open()))
def build(tmp):
    app=Path(os.environ['FINAL_APP'])
    cpp=app/'app/src/main/cpp'
    src=(cpp/'mono/settling.cpp').read_text()
    key='void MonoEngine::refineTurn'
    start=src.index('    const bool continuing = ',src.index(key))
    code=r'''
    const double incoming = pitch.hz;
    const auto before = cycle_;
    auto log = [&](){
        const auto fresh = cycle_.end == end;
        const auto prev = before.end != 0 && before.end+n == end && before.target == pitch.targetHz;
        if (!fresh && !prev) return;
        std::fprintf(stderr,"%llu,%.17g,%.17g,%.17g,%d,%u,%u,%.17g,%.17g,%.17g,%.17g\n",
            (unsigned long long)(end*input_.factor_), incoming, pitch.hz, pitch.targetHz, fresh, cycle_.age, before.age,
            cycle_.live, cycle_.center, before.output, hop.turnCandidateHz);
    };
    struct Audit {decltype(log)& fn; ~Audit(){fn();}} audit{log};
'''
    (tmp/'audit.cpp').write_text('#include <cstdio>\n'+src[:start]+code+src[start:])
    import shutil
    shutil.copyfile(os.environ['FINAL_CORE'],tmp/'audit.a')
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-Wall','-Werror','-Wextra','-I'+str(cpp),
                    '-c',tmp/'audit.cpp','-o',tmp/'core_29.o'],check=True)
    subprocess.run(['ar','rcs',tmp/'audit.a',tmp/'core_29.o'],check=True)
    return compile_driver(app,tmp/'audit.a',tmp)
def replay(q):
    panel,r,exe=q
    i=int(r['seed'])
    mode=r['mode']
    scene=r.get('scene',panel)
    if panel=='confirm':
        data,t,p,d=sample(i)
        sr,hz,ref,stop=(d[k]for k in ('sr','hz','ref','stop'))
        expected=r['stream_dev4']
    elif panel=='sweep':
        data,sr,hz,ref,t,p,*_=render(i,scene,float(r['reference']))
        stop=float(r['stop'])
        expected=r['stream']
    else:
        data,sr,hz,ref,t,p=signal(i,'waver')
        stop=0.
        expected=r['stream']
    assert sha(data)==r['pcm']
    proc=subprocess.run([exe,str(sr),str(ref),mode,'mic',str(hz)],input=data,check=True,capture_output=True)
    assert sha(proc.stdout)==expected
    a=np.loadtxt(io.BytesIO(proc.stdout),delimiter=',')
    status={}
    for row in csv.reader(proc.stderr.decode().splitlines()):
        end=int(row[0])
        k=int(np.searchsorted(a[:,0],end))
        assert a[k,0]==end and a[k,5]==float(row[2]) and a[k,7]==float(row[3])
        if int(row[4]):
            assert int(row[5])<=8
            status[k]=row
    truth=np.interp(a[:,0]/sr,t,p)
    pitch=1200*np.log2(np.maximum(.01,a[:,5])/hz)
    rows=[]
    for j in sorted(set(status)|{k+1 for k in status if k+1<len(a)}):
        kind='exit' if j not in status else 'entry' if j-1 not in status else 'follow'
        age=int(status[j][5]) if j in status else ''
        prev=int(status[j-1][5]) if j-1 in status else ''
        if age:
            assert age==prev+1 and abs(a[j,7]-a[j-1,7])<1.e-9
        ok=j>0 and a[j,4]==a[j-1,4]==1 and a[j,7]==a[j-1,7]
        dt=truth[j]-truth[j-1]
        ds=pitch[j]-pitch[j-1]
        rows.append(dict(panel=panel,scene=scene,seed=i,mode=mode,frame=j,ms=1000*(a[j,0]/sr-stop),
            kind=kind,age=age,previous=prev,valid=int(ok),truth=truth[j],pitch=pitch[j] if a[j,4]==1 else '',
            underlying=1200*np.log2(float(status[j][1])/hz) if j in status else '',
            delta=ds if ok else '',step_error=abs(dt-ds) if ok else '',
            worse=abs(pitch[j]-truth[j])-abs(pitch[j-1]-truth[j-1]) if ok else '',
            opposite=int(ok and dt*ds<0 and abs(ds)>5),big=int(ok and abs(dt-ds)>5)))
    return rows
def run(exe,out,continuity):
    # Sweep every affected dev3 or dev4 stream, including all former boundaries.
    a=read(old/'curves/dev3.csv')
    b=read(old/'curves/dev2.csv')
    c=read(out/'dev4.csv')
    sweep=[z for x,y,z in zip(a,b,c,strict=True) if len({r['stream'] for r in (x,y,z)})>1]
    confirm=[r for r in read(out/'confirm.csv') if int(r['late']) or
        r['arrival_dev3']!=r['arrival_dev4'] or float(r['hold1_dev3'])!=int(r['hold1_dev4']) or
        float(r['hold5_dev3'])!=int(r['hold5_dev4']) or not int(r['hold5_dev4'])]
    cont=[r for r in read(continuity/'candidate.csv') if r['scene']=='waver']
    tasks=[(name,z,exe)for name,group in [('waver',cont),('sweep',sweep),('confirm',confirm)]for z in group]
    with ThreadPoolExecutor(int(os.getenv('JOBS','1'))) as pool:
        rows=[r for section in pool.map(replay,tasks) for r in section]
    save(out/'observed.csv',rows)
    summary=[]
    for name,n in (('waver',len(cont)),('sweep',len(sweep)),('confirm',len(confirm))):
        results=[r for r in rows if r['panel']==name]
        print(name,n,len(results))
        for d in ('entry','native','bridge','exit','expiry','early'):
            f=[q for q in results if (q['kind']==d or (d=='native' and q['kind']=='follow' and not q['age'])
                 or (d=='bridge' and q['age']) or (d in ('expiry','early') and q['kind']=='exit' and
                    (q['previous']==8)==(d=='expiry')))]
            g=[v for v in f if v['valid']]
            summary.append(dict(panel=name,checked=n,event=d,total=len(f),valid=len(g),opposing=sum(r['opposite']for r in g),
                step_error5=sum(r['big'] for r in g),worse5=sum(r['worse']>5 for r in g),
                max_error=max((r['step_error'] for r in g),default='')))
    save(out/'observed-summary.csv',summary)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:run(build(Path(folder)),*map(Path,sys.argv[1:]))
