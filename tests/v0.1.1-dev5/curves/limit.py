"""Fixed dev4 release clocks, independent alignments and two-second follow-up."""
import os,sys,subprocess,io,csv
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'tests/v0.1.1-dev3/curves'))
from confirm import sample,MODES,sha,save
base=root/'validation/v0.1.1-dev4/curves'
def schedule():
    prev=list(csv.DictReader((base/'observed.csv').open()))
    for r in prev:
        if r['panel']=='confirm' and r['age']=='8' and float(r['ms'])>0:
            yield from [(int(r['seed']),r['mode'],float(r['ms']),0,delay,act,'expiry')
                for delay in (-1,1,25,210) for act in ('-0.25','0.25','-2','2','-20','20','new','mute','strike','dip')]
            for pad in (0,2,5,8):
                yield int(r['seed']),r['mode'],float(r['ms']),pad,0,'none','pad'
    # Independent seeds with a different alignment and no selection by performance.
    for seed in range(5101,5197):
        for m in MODES:yield seed,m,0,seed%9,0,'none','fresh'
def render(key):
    i,mode,x,pad,delay,action,group=key
    orig,_,_,d=sample(i)
    rate=d['sr']
    duration=.095 if action not in ('mute','strike','new','none','dip') else 0.
    a=0 if action=='none' else (x+delay)*.001
    t=np.arange(round(rate*(d['stop']+a+duration+2.17)))/rate
    start=d['start']
    u=np.clip((t-start)/(d['stop']-start),0,1)
    p=d['depth']*np.sin(2*np.pi*d['rate']*np.minimum(t-start,0)+d['angle'])+d['delta']*(.5-.5*np.cos(np.pi*u))
    j=round((d['stop']+a)*rate)
    v=t-t[j]
    rng=np.random.default_rng(73261593+i)
    for _ in range(7):rng.uniform()
    gain=np.clip((t-.08)/.015,0,1)*np.exp(-t*rng.uniform(.04,.57))
    weights=[1,rng.uniform(.2,.8),rng.uniform(.06,.48),.09,.05]
    offsets=[rng.uniform(0,2*np.pi) for _ in weights]
    if duration:p=p+float(action)*.5*(1-np.cos(np.pi*np.clip(v/duration,0,1)))
    if action=='new':p[j:]+=200
    phase=np.cumsum(d['hz']*np.exp2(p/1200))*(2*np.pi/rate)
    if action in ('new','strike'):
        phase[j:]=v[j:]*2*np.pi*d['hz']*np.exp2(p[j:]/1200)
        gain[j:]=1.28*np.clip(v[j:]/.002,0,1)
    if action=='mute':gain[j:]=0
    if action=='dip':gain[j:]*=1-.998*np.sin(np.pi*np.clip(v[j:]/.097,0,1))**2
    y=(sum(w*np.sin(k*phase+off) for k,(w,off) in enumerate(zip(weights,offsets),1))*gain*.084).astype('<f4')
    assert y[:j].tobytes()==orig[:j*4]
    offset=round(pad*{44100:1050,48000:1144}[rate]/9)
    return bytes(4*offset)+y.tobytes(),t+offset/rate,p,d,(t[j] if action!='none' else d['stop'])+duration+offset/rate
def assess(raw,t,p,d,stop,action):
    a=np.loadtxt(io.BytesIO(raw),delimiter=',')
    assert np.isfinite(a).all() and a.shape[1]==39
    clock=a[:,0]/d['sr']
    rel=clock-stop
    valid=a[:,4]==1
    y=1200*np.log2(np.maximum(.01,a[:,5])/d['hz'])
    err=abs(y-np.interp(clock,t,p))
    post=(rel>=0)&(rel<2.1)
    muted=action=='mute'
    good=(~valid if muted else valid&(err<=1))&post
    bad=post&~good
    trip=lambda z:np.flatnonzero(z[2:]&z[1:-1]&z[:-2])+2
    k=trip(good)
    tail=(np.arange(len(err))>(k[0] if len(k) else len(err)))&post
    r=dict(stream=sha(raw),other=sha(a[:,np.r_[0:5,7:39]].tobytes()),arrived=int(bool(len(k))),
        hit=round(rel[k[0]]*1e3,4) if len(k) else '',lost=int(bool(len(trip(tail&bad)))),
        peak=max(err[tail&valid],default=0.) if not muted else '',n=post.sum(),missing=(post&~valid).sum())
    for z in (100,500,1000,2000):
        window=(rel>=0 if z==100 else rel>=.1)&(rel<(.1 if z==100 else .1+z/1e3))
        r['hold'+str(z)]=int(good[window].all())
        r['miss'+str(z)]=(bad&window).sum()
        r['over5_'+str(z)]=((err>5)&window&valid).sum() if not muted else 0
        r['sum'+str(z)]=err[window&valid].sum() if not muted else 0
    return r
def run(key):
    i,m,x,pad,delay,act,group=key
    pcm,t,p,d,stop=render(key)
    raw=subprocess.check_output([exe,str(d['sr']),str(d['ref']),m,'mic',str(d['hz'])],input=pcm)
    return dict(seed=i,mode=m,ms=x,pad=pad,delay=delay,action=act,group=group,pcm=sha(pcm),**assess(raw,t,p,d,stop,act))
if __name__=='__main__':
    exe=sys.argv[1]
    jobs=list(schedule())
    print(len(jobs),flush=True)
    with ThreadPoolExecutor(int(os.getenv('JOBS','3'))) as pool:rows=list(pool.map(run,jobs))
    save(Path(sys.argv[2]),rows)
    for g in ['expiry','pad','fresh']:
        w=[r for r in rows if r['group']==g]
        print(g,len(w),*[sum(r[k] for r in w) for k in ('arrived','lost','hold500','hold1000','hold2000','miss2000')])
