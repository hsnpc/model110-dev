"""Recompute candidate displays from the chronological probe. Score exact native timestamps."""
import pandas as pd,numpy as np,os
from pathlib import Path
X=Path(os.environ['X']); W=Path(os.environ['SCRATCH'])
z=pd.read_csv(X/'effects.csv.gz'); z=z[z.branch=='root'].reset_index(drop=True)
q=pd.read_csv(X/'cohorts.csv')
names=z.merge(q[['pcm','mode','cohort']],on=['pcm','mode'],how='left')
f=pd.read_csv(X/'frames.csv.gz');d=pd.read_pickle(W/'detail.pkl')
assert len(d.drop_duplicates(['pcm','mode']))==len(z)
keys=['id','path','mode','amount','pad']; idx=z[keys].copy();idx['i']=np.arange(len(z))
d=d.drop(columns=['guide'],errors='ignore').merge(idx,on=keys,how='left')
d['j']=(d['sample']/np.where(d['sample']%1050==0,1050,1144)).round().astype(int)-1
f=f[f.branch=='root'].merge(idx,on=keys);f['j']=(f['sample']/np.where(f['sample']%1050==0,1050,1144)).round().astype(int)-1
def arr(u,col,fill=np.nan):
    y=np.full((len(z),66),fill,dtype=float)
    assert not u.duplicated(['i','j']).any()
    y[u.i,u.j]=u[col]
    return y
lag,root,upper,phase,vel,raw,rs,us,short,other,bs,cs,ok,applied,level,two,conf,hz,hops,sl,ul=[arr(d,col) for col in 'lag root upper phase vel raw rs us short other bs cs ok applied level two conf hz hops sl ul'.split()]
base,dev,guide,win,valid=[arr(f,col) for col in 'dev15 dev16 guide ms valid'.split()]
v=valid==1; inside=np.isfinite(win); nwin=inside.sum(axis=1)
mask=abs(applied)>1e-6; tol=np.minimum(abs(z.amount.to_numpy())/4,1.)[:,None]
assert np.allclose(np.nan_to_num((dev-base)[v]),np.nan_to_num(applied[v]),atol=1e-6)
idx=np.arange(66)
def three(x):return x[:,2:] & x[:,1:-1] & x[:,:-2]
def scores(new):
    err=abs(new-guide)
    band=v&(err<=tol)
    end=65-np.argmax(inside[:,::-1],axis=1)
    last=three(band)[np.arange(len(z)),end-2]
    hits=three(band)
    arrived=hits.any(axis=1)
    after=(idx[None,:]>(hits.argmax(axis=1)+2)[:,None]) & arrived[:,None]&v
    dep=three(after&~band).any(axis=1)
    miss=three(after&(err>1)).any(axis=1)&~last
    hold=last & (10*band.sum(axis=1)>=9*nwin)
    return np.stack((arrived,three(after).any(axis=1),dep,miss,hold,last,three(after&(err>5)).any(axis=1)),axis=1).astype(int)
ref=scores(dev);orig=scores(base)
for k,y in [('15',orig),('16',ref)]:
    for i,col in enumerate('arrived eligible_after departed unresolved hold terminal3 over5_run'.split()):
        assert (z[col+'_'+k].to_numpy()==y[:,i]).all(),(col,k)
jump=(np.abs(np.diff(dev))>5)&(np.abs(np.diff(base))<=5)&v[:,1:]&v[:,:-1]
j=jump.any(axis=1); assert j.sum()==53
def old(x,k):return np.roll(x,k,axis=1)
def prev(x,n):return old(x,n)+1200*np.log2(old(hz,n)/hz)
def summary(name,c,full=False):
    y=base+c
    cur=scores(y)
    jump=(np.abs(np.diff(y))>5)&(np.abs(np.diff(base))<=5)&v[:,1:]&v[:,:-1]
    fine=z.amount.abs()<=1
    masks=[(names.cohort==k).to_numpy() for k in ['shared','new_arrival','hold_only','resolved','unresolved']]
    s,n,h,r,u=masks
    m=z.cross&fine
    print(name,'j',jump.sum(),cur[j,0].sum(),'share',cur[s,2].sum(),'holds',cur[s|h,4].sum(),'new',cur[n,0].sum(),cur[n,5].sum(),'down',cur[u,0].sum(),cur[u,5].sum(),'lost',((cur[:,0]<ref[:,0])).sum(),(cur[:,4]<ref[:,4]).sum(),'relapse',cur[r,3].sum(),'sizesFineΔ',(cur-ref)[m].sum(axis=0)[[2,4]].tolist(),'phaseΔ',(cur-ref)[z.panel=='phase-15'].sum(axis=0).tolist(),flush=True)
    if full:
        for k,m in [('phase',z.panel=='phase-15'),('sizes',z.cross),('extra',z.panel=='extra'),('hist',z.history)]:
            print(k,(cur-ref)[m].sum(axis=0),np.maximum(0,ref-cur)[m].sum(axis=0))
        print(pd.concat([names[(ref[:,0]>cur[:,0])][['id','path','mode','amount','cohort']].value_counts(dropna=False)],axis=1).head(10))
    return cur
if __name__=='__main__':summary('current',np.nan_to_num(applied),True)
