"""Check every local fundamental-envelope minimum of each stationary mixture."""
from pathlib import Path
import csv,gzip,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'v0.1.1-dev1/beats'))
from render import ANCHORS,save,STOP

def read(p):
    with p.open() as f:return list(csv.DictReader(f))

def minima(row):
    n=int(row['strings'])
    sr=int(row['rate'])
    anchor=round(ANCHORS[row['anchor']]*sr)/sr
    # Use the same initial weights, relative phase and individual decays as
    # render.py. Global tapering is common to all oscillators and divides out.
    gain=np.ones(n)
    decay=np.full(n,.33)
    if row['balance']=='unequal':gain=np.array([1.,.62,.76])[:n]
    elif row['balance']=='decay':decay=np.array([.45,1.10,.62])[:n]
    def depth(t):
        coeff=gain[:,None]*np.exp(-decay[:,None]*t)
        phase=2*np.pi*(1/n+float(row['spacing_hz'])*(t-anchor))*np.arange(n)[:,None]
        return abs(np.sum(coeff*np.exp(1j*phase),axis=0))/coeff.sum(0)
    assert abs(depth(np.array([anchor]))[0]-float(row['depth']))<1.e-8
    # Bracket on one-millisecond intervals, then refine the squared magnitude.
    t=np.arange(-.1,STOP+.77,.001)
    sq=depth(t)**2
    k=np.flatnonzero((sq[1:-1]<sq[:-2])&(sq[1:-1]<=sq[2:]))+1
    shift=(sq[k-1]-sq[k+1])/(2*(sq[k-1]-2*sq[k]+sq[k+1]))
    x=t[k]+.001*shift
    return x,depth(x),depth

def compare(old,new,out):
    summary=[]; details=[]
    with gzip.open(old/'frames.f64.gz','rb') as a,gzip.open(new/'frames.f64.gz','rb') as b:
        for row,z in zip(read(old/'manifest.csv'),read(new/'manifest.csv'),strict=True):
            n=int(row['frames'])
            x,y=[np.frombuffer(h.read(n*30*8),dtype='<f8').reshape(n,30) for h in (a,b)]
            if row['path']!='fixed' or int(row['strings'])<=1:continue
            assert all(row[k]==z[k] for k in row if k!='stream_sha256')
            assert np.array_equal(np.delete(x,2,axis=1),np.delete(y,2,axis=1))
            t=(x[:,0]-int(row['lead_samples']))/int(row['rate'])
            times,levels,depth=minima(row)
            nearest=np.argmin(abs(t[:,None]-times),axis=1)
            dt=t-times[nearest]
            known=x[:,1]==1
            moved=x[:,2]!=y[:,2]
            pairs=known[1:]&known[:-1]
            change=moved[1:]|moved[:-1]
            labels={k:row[k] for k in ('index','seed','strings','anchor','balance','mode')}
            steps=[abs(1200*np.diff(np.log2(np.maximum(q[:,2],.1)))) for q in (x,y)]
            for j in np.flatnonzero(change&pairs):
                i=j+1
                details.append(dict(**labels,ms=t[i]*1000,minimum_ms=times[nearest[i]]*1000,
                         distance_ms=dt[i]*1e3,depth_at_minimum=levels[nearest[i]],depth_now=depth(t)[i],
                         updated=int(moved[i]),dev4=steps[0][j],dev5=steps[1][j]))
            for interval in (24,48,72):
                # Include all measurements from 100 ms after onset to the final hop.
                watch=(t>=.10)&(np.abs(dt)<=interval*.001)
                used=watch[1:]&pairs
                u,v=[a[used] for a in steps]
                summary.append(dict(half_ms=interval,frames=sum(watch),missing=sum(watch&~known),
                        changed=sum(watch&moved),adjacent=sum(used),affected_steps=sum(used&change),
                        over1_dev4=sum(u>1),over1_dev5=sum(v>1),over5_dev4=sum(u>5),over5_dev5=sum(v>5),
                        added1=sum((u<=1)&(v>1)),removed1=sum((u>1)&(v<=1)),
                        added5=sum((u<=5)&(v>5)),removed5=sum((u>5)&(v<=5)),total_dev4=u.sum(),total_dev5=v.sum()))
    groups=[]
    for half in (24,48,72):
        runs=[r for r in summary if r['half_ms']==half]
        assert len(runs)==660
        groups.append(dict(half_ms=half,runs=len(runs),**{k:sum(r[k]for r in runs)for k in list(runs[0])[1:]}))
    save(out/'minima.csv',groups)
    if details:save(out/'nearest.csv',details)
if __name__=='__main__':compare(*map(Path,sys.argv[1:]))
