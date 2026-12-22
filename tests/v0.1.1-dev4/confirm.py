"""Verify the archived 729 controls, compare fresh streams and score the exact same window."""
import io,sys,subprocess,csv,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'v0.1.1-dev3/curves'))
from confirm import sample,save,np,sha,review
from sweep import MODES
inputdir=here.parents[1]/'validation/v0.1.1-dev3/curves'
def compare(key):
    r,baseline=key
    i,m=int(r['seed']),r['mode']
    pcm,t,path,d=sample(i)
    assert sha(pcm)==r['pcm']
    raw=subprocess.check_output([exe,str(d['sr']),str(d['ref']),m,'mic',str(d['hz'])],input=pcm)
    a=np.loadtxt(io.BytesIO(raw),delimiter=',')
    x=a[:,0]/d['sr']
    assert np.array_equal(x,baseline[:,0])
    valid=a[:,4]==1
    assert np.array_equal(valid,np.isfinite(baseline[:,3]))
    y=np.where(valid,1200*np.log2(np.maximum(a[:,5],.01)/d['hz']),np.nan)
    assert np.isfinite(a).all()
    diff=valid&(y!=baseline[:,3])
    assert bool(diff.any())==(sha(raw)!=r['stream_dev3'])
    early=(x>=d['start'])&(x<d['stop']+.1)
    late=(x>=d['stop']+.1)&(x<d['stop']+.6)
    e=abs(y-baseline[:,1])
    hit=(x>=d['stop'])&(x<d['stop']+.6)&valid&(e<=1)
    runs=np.flatnonzero(hit[:-2]&hit[1:-1]&hit[2:])
    q=dict(**d,mode=m,pcm=r['pcm'],pre=sum((x<d['start'])&diff),early=sum(early&diff),late=sum(late&diff),
           n=int(r['n']),end_n=int(r['end_n']),missing=int(r['missing']),stream_dev3=r['stream_dev3'],stream_dev4=sha(raw))
    for m in ['arrival','hold1','hold5','early_abs','late_abs']:
        v=r[m+'_dev3']
        q[m+'_dev3']=float(v) if v else ''
    q.update(arrival_dev4=round((x[runs[0]]-d['stop'])*1000,4) if len(runs) else '',
             hold1_dev4=int(np.all(valid[late]&(e[late]<=1))),hold5_dev4=int(np.all(valid[late]&(e[late]<=5))),
             early_abs_dev4=sum(e[early&valid]),late_abs_dev4=sum(e[late&valid]))
    return q,np.column_stack((x,baseline[:,1],baseline[:,3],y))
if __name__=='__main__':
    out=Path(sys.argv[1]);exe=sys.argv[2];out.mkdir(parents=True,exist_ok=True)
    data=np.load(inputdir/'confirm.npz')['native']
    items=list(csv.DictReader((inputdir/'confirm.csv').open()))
    ends=np.cumsum([int(r['frames']) for r in items])
    assert ends[-1]==len(data)
    jobs=list(zip(items,np.split(data,ends[:-1]),strict=True))
    with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
        rows,frames=zip(*pool.map(compare,jobs))
    save(out/'confirm.csv',rows)
    np.savez_compressed(out/'confirm.npz',native=np.concatenate(frames))
    swap=lambda d,a,b:[{k.replace(a,b).replace('dev4','dev3'):v for k,v in r.items()}for r in d]
    summary=review(swap(rows,'dev3','dev2'))
    summary=[{k.replace('dev3','dev4').replace('dev2','dev3'):v for k,v in r.items()}for r in summary]
    save(out/'confirm-summary.csv',summary)
    print(summary[0])
