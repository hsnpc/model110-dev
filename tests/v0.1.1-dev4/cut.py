"""Interrupt the frozen candidate during modulation, checking both engines on identical input."""
import sys,io,argparse,csv,subprocess,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"v0.1.1-dev3/curves"))
from sweep import compile_driver,sha,save,here
from probe import signal
from interrupt import EVENTS,OFFSETS

def runs(o):
    old,new=[compile_driver(app,lib,folder) for app,lib,folder in o]
    changed=here.parents[2]/'validation/v0.1.1-dev3/continuity/changed.csv'
    first={}
    for r in csv.DictReader(changed.open()):
        if r['scene']=='waver' and float(r['seconds'])<1.31:
            first.setdefault((int(r['seed']),r['mode']),float(r['seconds']))
    assert first
    for (i,m),x in first.items():
        data,sr,root,ref,t,c=signal(i,'waver')
        for off in OFFSETS:
            k=round((x+off)*sr)
            for e,st in zip(EVENTS,(0,0,-2,2,12,-12),strict=True):
                hz=root*np.exp2(c[k]/1200+st/12)
                u=t[k:]-t[k]
                theta=2*np.pi*hz*u+1.94
                tone=sum(amp*np.sin(order*theta+.07*i*order) for order,amp in enumerate((1.,.5,.29,.18,.07),1)
                         if hz*order<.44*sr)
                y=np.frombuffer(data,dtype='<f4').copy()
                y[k:]=0. if e=='mute' else .145*tone*np.minimum(1,u/.001)*np.exp(-1.3*u)
                yield old,new,i,m,x,k,sr,ref,hz,off,e,y.tobytes()

def score(q):
    old,new,i,m,x,k,sr,ref,hz,off,e,pcm=q
    a,b=[np.loadtxt(io.BytesIO(subprocess.check_output([exe,str(sr),str(ref),m,'mic',str(hz)],input=pcm)),delimiter=',')for exe in (old,new)]
    assert np.array_equal(a[:,np.r_[0:5,7:39]],b[:,np.r_[0:5,7:39]])
    time=(a[:,0]-k)*1e3/sr
    change=a[:,5]!=b[:,5]
    # Frozen trigger. Both builds can still agree before the attack.
    r=dict(seed=i,mode=m,event=e,trigger=x,delay=off,pcm=sha(pcm),after=sum(change&(time>=0)),
           last=round(time[change][-1],4) if change.any() else '',late=sum(change&(time>=70)))
    for tag,z in [('dev3',a),('dev4',b)]:
        valid=z[:,4]==1
        err=abs(1200*np.log2(np.maximum(z[:,5],.01)/hz))
        ok=(~valid if e=='mute' else valid&(err<=50))&(time>=0)
        hit=np.where(ok[:-2]&ok[1:-1]&ok[2:])[0]
        watch=(time>=120)&(time<450)
        r[tag+'_ms']=round(time[hit[0]+2],4) if hit.size else ''
        r[tag+'_miss']=sum(watch&~ok)
        r[tag+'_over5']=sum(watch&valid&(err>5)) if e!='mute' else 0
    return r

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base_app','base_core','app','core','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=1)
    opts=p.parse_args()
    with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
        with ThreadPoolExecutor(opts.jobs) as pool:
            rows=list(pool.map(score,runs([(opts.base_app,opts.base_core,Path(a)),(opts.app,opts.core,Path(b))])))
    save(opts.out/'cut.csv',rows)
    for evt in EVENTS:
        r=[z for z in rows if z['event']==evt]
        print(evt,len(r),max((z['last'] for z in r if z['last']!=''),default=None),sum(z['after'] for z in r),
              sum(z['dev3_ms']!=z['dev4_ms'] for z in r),sum(z['dev3_miss'] for z in r),sum(z['dev4_miss'] for z in r),
              sum(z['dev3_over5'] for z in r),sum(z['dev4_over5'] for z in r))
