"""Capture production callbacks. Reference all 729 tests to the frozen dev4 clocks."""
from pathlib import Path
import sys,csv,io,subprocess,os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'tests/v0.1.1-dev3/curves'))
from confirm import sample, save, sha, review
def read(p):return list(csv.DictReader(p.open()))
old=root/'validation/v0.1.1-dev4/curves'
def trial(job):
    m,x=job
    raw,t,p,d=sample(int(m['seed']))
    assert sha(raw)==m['pcm']
    blob=subprocess.check_output([exe,str(d['sr']),str(d['ref']),m['mode'],'mic',str(d['hz'])],input=raw)
    a=np.loadtxt(io.BytesIO(blob),delimiter=',')
    assert a.shape==(len(x),39) and np.isfinite(a).all()
    clock=a[:,0]/d['sr']
    assert np.array_equal(clock,x[:,0]) and np.array_equal(np.interp(clock,t,p),x[:,1])
    valid=a[:,4]==1
    assert np.array_equal(valid,np.isfinite(x[:,3]))
    y=np.where(valid,1200*np.log2(np.maximum(a[:,5],.01)/d['hz']),np.nan)
    changed=valid&(y!=x[:,3])
    assert changed.any()==(sha(blob)!=m['stream_dev4'])
    early=(clock>=d['start'])&(clock<d['stop']+.1)
    late=(clock>=d['stop']+.1)&(clock<d['stop']+.6)
    err=abs(x[:,1]-y)
    ok=valid&(clock>=d['stop'])&(clock<d['stop']+.6)&(err<=1)
    triple=np.flatnonzero(ok[:-2]&ok[1:-1]&ok[2:])
    r=dict(**d,mode=m['mode'],pcm=m['pcm'],frames=len(x),stream_dev4=m['stream_dev4'],stream_dev5=sha(blob),
           n=int(m['n']),end_n=int(m['end_n']),missing=int(m['missing']),
           pre=sum(changed&(clock<d['start'])),early=sum(early&changed),late=sum(late&changed))
    for k in ('arrival','hold1','hold5','early_abs','late_abs'):
        v=m[k+'_dev4']
        r[k+'_dev4']=float(v) if v else ''
    r.update(arrival_dev5=round(1000*(clock[triple[0]]-d['stop']),4) if len(triple) else '',
             hold1_dev5=int(ok[late].all()),hold5_dev5=int(np.all(valid[late]&(err[late]<=5))),
             early_abs_dev5=sum(err[early&valid]),late_abs_dev5=sum(err[late&valid]))
    return r,np.column_stack((x[:,0],x[:,1],x[:,3],y)),a
if __name__=='__main__':
    out=Path(sys.argv[1]);exe=sys.argv[2]
    out.mkdir(exist_ok=True,parents=True)
    f=np.load(old/'confirm.npz')['native']
    lengths=[int(r['frames']) for r in read(old.parent.parent/'v0.1.1-dev3/curves/confirm.csv')]
    assert sum(lengths)==len(f)
    with ThreadPoolExecutor(int(os.environ.get('JOBS','2'))) as pool:
        rows,traces,callbacks=zip(*pool.map(trial,zip(read(old/'confirm.csv'),np.split(f,np.cumsum(lengths)[:-1]),strict=True)))
    save(out/'confirm.csv',rows)
    np.savez_compressed(out/'confirm.npz',native=np.concatenate(traces))
    if len(sys.argv)>3:np.savez_compressed(sys.argv[3],**{str(i):a for i,a in enumerate(callbacks)})
    def labels(rows,f,t):
        return [{k.replace('dev'+str(f),'dev'+str(t)).replace('dev'+str(f+1),'dev'+str(t+1)):v for k,v in r.items()}for r in rows]
    table=labels(review(labels(rows,4,2)),2,4)
    save(out/'confirm-summary.csv',table)
    print(table[0])
