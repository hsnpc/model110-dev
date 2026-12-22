"""Independent synthetic transition panel, generated after the engine freeze."""
from pathlib import Path
import os, sys, io, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from sweep import np, MODES, compile_driver, save, sha

def sample(i):
    rng=np.random.default_rng(73261593+i)
    sr=(48000,44100)[i%2]
    ref=rng.uniform(390,490)
    f=np.exp(rng.uniform(np.log(185),np.log(1770)))
    rate=rng.uniform(1.55,2.95)
    depth=rng.uniform(8,23)
    angle=rng.uniform(-np.pi,np.pi)
    start=rng.uniform(1.3,2.05)
    duration=rng.uniform(.083,.412)
    stop=start+duration
    target=(-8,-4.5,-2.5,-.75,0,.75,2.5,4.5,8)[i%9]
    t=np.arange(round(sr*(stop+.64)))/sr
    u=np.clip((t-start)/duration,0,1)
    path=depth*np.sin(2*np.pi*rate*np.minimum(t-start,0)+angle)+target*(.5-.5*np.cos(np.pi*u))
    phase=np.cumsum(f*np.exp2(path/1200))*(2*np.pi/sr)
    gain=np.clip((t-.08)/.015,0,1)*np.exp(-t*rng.uniform(.04,.57))
    wave=sum(w*np.sin(k*phase+rng.uniform(0,2*np.pi)) for k,w in enumerate([1,rng.uniform(.2,.8),rng.uniform(.06,.48),.09,.05],1))
    return (wave*gain*.084).astype('<f4').tobytes(),t,path,dict(seed=i,sr=sr,ref=ref,hz=f,rate=rate,depth=depth,
        angle=angle,start=start,stop=stop,delta=target)

def compare(key):
    i,m=key
    pcm,t,truth,desc=sample(i)
    raw=[subprocess.check_output([exe,str(desc['sr']),str(desc['ref']),m,'mic',str(desc['hz'])],input=pcm)for exe in exes]
    a,b=[np.loadtxt(io.BytesIO(y),delimiter=',') for y in raw]
    assert np.isfinite([a,b]).all()
    assert np.array_equal(a[:,np.r_[0:5,7:39]],b[:,np.r_[0:5,7:39]])
    x=a[:,0]/desc['sr']
    guide=np.interp(x,t,truth)
    pre=x<desc['start']
    early=~pre&(x<desc['stop']+.1)
    late=(x>=desc['stop']+.1)&(x<desc['stop']+.6)
    valid=a[:,4]==1
    diff=a[:,5]!=b[:,5]
    row=dict(**desc,mode=m,pcm=sha(pcm),frames=len(x),missing=sum(~valid&(early|late)),pre=sum(diff&pre),
             early=sum(early&diff),late=sum(late&diff),n=sum(early&valid),end_n=sum(late&valid))
    trace=[x,guide]
    for v,output,z in zip(('dev2','dev3'),raw,[a,b]):
        row['stream_'+v]=sha(output)
        estimates=1200*np.log2(np.maximum(z[:,5],.01)/desc['hz'])
        trace.append(np.where(valid,estimates,np.nan))
        e=np.abs(guide-estimates)
        row['early_abs_'+v]=sum(e[valid&early])
        row['late_abs_'+v]=sum(e[valid&late])
        for c in (1,5):
            row[f'hold{c}_'+v]=int(np.all(valid[late]&(e[late]<=c)))
        ok=(x>=desc['stop'])&(x<desc['stop']+.6)&(e<=1)&valid
        hit=np.flatnonzero(ok[:-2]&ok[1:-1]&ok[2:])
        row['arrival_'+v]=round(1000*(x[hit[0]]-desc['stop']),4) if len(hit) else ''
    return row,np.column_stack(trace)

def review(rows):
    groups=[]
    for name in ['all','zero','positive','negative',*MODES]:
        t=[r for r in rows if (name=='all' or r['mode']==name or
            name==('zero' if r['delta']==0 else 'positive' if r['delta']>0 else 'negative'))]
        paired=[r for r in t if r['arrival_dev2']!='' and r['arrival_dev3']!='']
        stats=dict(group=name,trials=len(t),changed=sum(bool(r['pre']+r['early']+r['late']) for r in t),
            pre=sum(r['pre']for r in t),early=sum(r['early'] for r in t),late=sum(r['late'] for r in t),
            missing=sum(r['missing']for r in t),sooner=sum(r['arrival_dev3']<r['arrival_dev2'] for r in paired),
            later=sum(r['arrival_dev3']>r['arrival_dev2']for r in paired))
        for v in ('dev2','dev3'):
            for k in ('hold1','hold5'):
                stats[k+'_'+v]=sum(r[k+'_'+v]for r in t)
            stats['arrival_'+v]=sum(r['arrival_'+v]!='' for r in t)
            for k,n in [('early','n'),('late','end_n')]:
                stats[k+'_mae_'+v]=sum(r[k+'_abs_'+v] for r in t)/sum(r[n] for r in t)
        for k in ('hold1','hold5','arrival'):
            ok=lambda r,v:r[k+'_'+v]!='' if k=='arrival' else bool(r[k+'_'+v])
            stats[k+'_gain']=sum(ok(r,'dev3') and not ok(r,'dev2') for r in t)
            stats[k+'_loss']=sum(ok(r,'dev2') and not ok(r,'dev3') for r in t)
        groups.append(stats)
    return groups

if __name__=='__main__':
    dest=Path(sys.argv[1])
    dest.mkdir(exist_ok=True,parents=True)
    exes=[]
    with tempfile.TemporaryDirectory() as d:
        for v in ('BASE','FINAL'):
            path=Path(d)/v
            path.mkdir()
            exes.append(compile_driver(Path(os.environ[v+'_APP']),Path(os.environ[v+'_CORE']),path))
        with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
            rows,native=zip(*pool.map(compare,[(i,m)for i in range(243)for m in MODES]))
    save(dest/'confirm.csv',rows)
    np.savez_compressed(dest/'confirm.npz',native=np.concatenate(native))
    groups=review(rows)
    save(dest/'confirm-summary.csv',groups)
    print(groups[0])
