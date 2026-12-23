"""Post-freeze stress test. Transition from slow modulation to a small physical turn."""
from pathlib import Path
import os,sys,subprocess,tempfile,io
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"v0.1.1-dev3/curves"))
from sweep import np, MODES, save, sha, compile_driver

def run(key):
    i,mode=key
    sr=(44100,48000)[i%2]
    ref=(390.,415.,442.,490.,433.7,456.3)[i%6]
    rate=(1.9,2.2,2.65)[i%3]
    f=ref*2**(((53,60,69,75,82,88,96,85,74,69,62,57)[i]-69)/12+(-9.4,4.7,2.9,-6.3)[i%4]/1200)
    sign=1 if i%4<2 else -1
    turn=1.69+.012*(i%4)
    length=(.135,.26)[(i//2)%2]
    stop=turn+length
    t=np.arange(round(sr*(stop+.66)))/sr
    k=np.clip((t-turn)/length,0,1)
    move=k*k*(3-2*k)
    envelope=np.clip((t-.14)/.007,0,1)*np.exp(-.24*t)
    carrier=sign*16*np.cos(2*np.pi*rate*np.minimum(t-turn,0))
    controls={}
    rows=[]
    for amount in [0,-.5,.5,-1,1,-3,3,-5,5]:
        truth=carrier+move*amount
        phase=np.cumsum(f*np.exp2(truth/1200))*(2*np.pi/sr)
        y=.11*envelope*sum(w*np.sin(j*phase+.29*i*j) for j,w in enumerate((1.,.5,.27),1))
        pcm=y.astype('<f4').tobytes()
        records=[]
        for label,exe in exes.items():
            raw=subprocess.check_output([exe,str(sr),str(ref),mode,'mic',str(f)],input=pcm)
            a=np.loadtxt(io.BytesIO(raw),delimiter=',')
            assert a.shape[1]==39 and np.isfinite(a).all()
            x=a[:,0]/sr
            valid=a[:,4]==1
            c=1200*np.log2(np.maximum(a[:,5],.01)/f)
            if amount==0:controls[label]=(c,valid)
            d,v=controls[label]
            watch=(x>=turn)&(x<stop+.6)
            early=(x>=turn)&(x<stop+.10)
            late=(x>=stop+.10)&(x<stop+.60)
            guide=np.interp(x,t,truth)
            e=np.abs(guide-c)
            rel=np.abs(np.interp(x,t,amount*move)-(c-d))
            assert (c[x<turn]==d[x<turn]).all()
            def held(a,b):
                return int(np.all(valid[late] & (abs(a[late])<=b)))
            def arrival():
                ok=valid&(e<=1)
                j=np.flatnonzero(ok[:-2]&ok[1:-1]&ok[2:]&(x[:-2]>=stop)&(x[2:]<stop+.60))
                return round((x[j[0]]-stop)*1000,4) if len(j) else ''
            rows.append(dict(engine=label,seed=i,mode=mode,delta=amount,sr=sr,ref=ref,hz=f,rate=rate,peak=sign*16,
                turn=turn,stop=stop,pcm=sha(pcm),stream=sha(raw),missing=int(sum(~valid&watch)),early_n=sum(early&valid),
                late_n=sum(late&valid),early=sum(e[early&valid]),late=sum(e[late&valid]),
                pair_n=sum(early&valid&v),pair=sum(rel[early&valid&v]),arrival_ms=arrival(),
                hold1=held(e,1),hold5=held(e,5)))
            records.append(a)
        a,b=records
        assert np.array_equal(a[:,np.r_[0:5,7:39]],b[:,np.r_[0:5,7:39]])
        for r in rows[-2:]:
            r.update(changed_before=sum((x<turn)&(a[:,5]!=b[:,5])),changed_early=sum(early&(a[:,5]!=b[:,5])),
                     changed_late=sum(late&(a[:,5]!=b[:,5])))
    return rows

if __name__=='__main__':
    out=Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=True)
    exes={}
    with tempfile.TemporaryDirectory() as temp:
        for name,source in [('dev5','BASE'),('dev6','FINAL')]:
            folder=Path(temp)/name
            folder.mkdir()
            exes[name]=compile_driver(Path(os.environ[source+'_APP']),Path(os.environ[source+'_CORE']),folder)
        with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
            rows=[q for group in pool.map(run,[(i,m)for i in range(12)for m in MODES]) for q in group]
    save(out/'step.csv',rows)
    results=[]
    for group in ['all',0,.5,1,3,5]:
        for name in exes:
            rr=[r for r in rows if r['engine']==name and (group=='all' or abs(r['delta'])==group)]
            r=dict(amplitude=group,engine=name,trials=len(rr),arrivals=sum(z['arrival_ms']!='' for z in rr))
            for k in ('missing','changed_before','changed_early','changed_late','hold1','hold5'):
                r[k]=sum(z[k] for z in rr)
            for k in ('early','late','pair'):
                r[k+'_mae']=sum(z[k] for z in rr)/sum(z[k+'_n'] for z in rr)
            results.append(r)
            print(*r.values())
    save(out/'step-summary.csv',results)
