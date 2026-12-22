"""Compare slow modulation at fixed dev2 positions, candidate boundaries and all adjacent pairs."""
import csv,sys,io,subprocess
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'v0.1.1-dev2/continuity'))
from probe import signal,save,REF,sha
def read(f):
    return list(csv.DictReader(f.open()))
def run(out,v,exe=None):
    out.mkdir(parents=True,exist_ok=True)
    delta={(int(z['seed']),z['mode'],int(z['frame'])):float(z['now'])-float(z['prev']) for z in read(REF/'changed.csv') if z['scene']=='waver'}
    a=np.load(REF/'baseline.npz')['native']
    j=0
    rows=[]
    point=[]
    for z,r in zip(read(REF/'baseline.csv'),read(REF/'candidate.csv'),strict=True):
        b=a[j:j+int(z['rows'])];j+=len(b)
        if z['scene']!='waver':continue
        i=int(z['seed']);m=z['mode']
        data,sr,f,ref,t,c=signal(i,'waver')
        x=b[:,0]/sr
        y=1200*np.log2(np.maximum(.01,b[:,5])/f)
        true=np.interp(x,t,c)
        mask=(x>=.5)&(x<1.8)&(b[:,4]==1)
        d=np.array([delta.get((i,m,k),0.)for k in range(len(y))])
        assert mask.sum()==55
        ys={'dev1':y,'dev2':y+d}
        if exe:
            resp=subprocess.check_output([exe,str(sr),str(ref),m,'mic',str(f)],input=data)
            if v=='dev2': assert sha(resp)==r['stream']
            rec=np.loadtxt(io.BytesIO(resp),delimiter=',')
            assert np.array_equal(rec[:,np.r_[0:5,7:39]],b[:,np.r_[0:5,7:39]])
            ys[v]=1200*np.log2(np.maximum(.01,rec[:,5])/f)
        def bounds(active):
            return active&~np.r_[False,active[:-1]],active&~np.r_[active[1:],False]
        first,last=bounds(d!=0)
        for label,outc in ys.items():
            e=abs(outc-true)
            own1,own2=bounds(outc!=y)
            a1,a2=own1&mask,own2&mask
            step=np.diff(outc[mask]);dt=np.diff(true[mask]);jump=abs(step)>5
            rows.append(dict(engine=label,seed=i,mode=m,n=sum(mask),pairs=len(step),true5=sum(abs(dt)>5),
                    abs_c=e[mask].sum(),jump5=sum(jump),conflict=sum(jump&(dt*step<0)),
                    conflict1=sum(jump&(dt*step<0)&(abs(dt)>1)),step_error=sum(abs(step-dt)>5),step_abs=sum(abs(step-dt)),
                    fixed_n=sum(first&mask),first=e[first&mask].sum(),last=e[last&mask].sum(),
                    own_first_n=sum(a1),own_last_n=sum(a2),own_first=e[a1].sum(),own_last=e[a2].sum(),
                    dropped=sum(last&mask&(outc==y)),changed=sum(mask&(outc!=y))))
            for k in np.flatnonzero(mask&(first|last|own1|own2)):
                point.append(dict(engine=label,seed=i,mode=m,frame=k,ref=true[k],pitch=outc[k],
                    fixed_start=int(first[k]),fixed_end=int(last[k]),start=int(own1[k]),end=int(own2[k])))
    summary=[]
    for label in ys:
        g=[r for r in rows if r['engine']==label]
        result={k:sum(r[k]for r in g)for k in list(g[0])[3:]}
        for k,n in [('abs_c','n'),('step_abs','pairs'),('first','fixed_n'),('last','fixed_n'),('own_first','own_first_n'),('own_last','own_last_n')]:
            result[k]=round(result[k]/result[n],6) if result[n] else ''
        summary.append(dict(engine=label,**result))
        print(*summary[-1].values())
    save(out/'panel.csv',rows);save(out/'summary.csv',summary);save(out/'positions.csv',point)
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2],sys.argv[3] if len(sys.argv)>3 else None)
