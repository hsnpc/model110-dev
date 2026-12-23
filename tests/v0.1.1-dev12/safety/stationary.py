"""Inspect the affected Standard-mode stationary pair, including every post-attack step."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from legacy import save, file_hash

D=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(D/'tests/v0.1.1-dev6'))
from scenes import inputs,render,settle,record

def run(out,arms):
    out.mkdir(parents=True,exist_ok=True)
    r=next(r for r in inputs() if r['index']==14 and r['shape']=='fixed')
    wav,t,guide,mins=render(r)
    details=[]
    summary=[]
    for i,(app,core) in enumerate(arms,10):
        tag='dev'+str(i)
        with TemporaryDirectory() as tmp:
            driver=settle.c.driver(app,core,Path(tmp))
            mode,pcm,sha,a=next(iter(settle.c.traces(driver,wav,r['rate'],r['ref'])))
            signals=[q for q in record(r,driver) if q['mode']==mode]
        assert mode=='standard' and all(q['sha']==sha for q in signals)
        assert (a[27:30,1]==1).all()
        mean=1200*np.log2(np.maximum(a[:,2],1.)/r['hz'])
        stamps=a[:,0]/r['rate']-r['lead']/r['rate']
        lo,hi=(np.interp(stamps,t,g) for g in (guide.min(0),guide.max(0)))
        distance=np.min(abs(stamps[:,None]-mins),axis=1)
        for j in np.flatnonzero(stamps>=.1):
            valid=a[j,1]==1
            details.append(dict(arm=tag,index=j,time_ms=1000*stamps[j],trough_ms=1000*distance[j],
                min_cents=lo[j],max_cents=hi[j],tracked=int(valid),pitch=mean[j] if valid else '',
                prev_step=mean[j]-mean[j-1] if valid and a[j-1,1]==1 else '',
                error=max(lo[j]-mean[j],mean[j]-hi[j],0) if valid else ''))
        for q in signals:
            summary.append(dict(arm=tag,core=file_hash(core),**q))
            print(tag,q['window'],q['over1'],q['over5'],q['step1'],q['step5'],q['variation'])
    assert len({q['pcm'] for q in summary})==1
    assert len({q['labels'] for q in summary})==len({q['rings'] for q in summary})==1
    save(out/'frames.csv',details)
    save(out/'summary.csv',summary)

if __name__=='__main__':
    assert len(sys.argv)==8
    run(Path(sys.argv[1]),[(Path(a),Path(b)) for a,b in zip(sys.argv[2::2],sys.argv[3::2])])
