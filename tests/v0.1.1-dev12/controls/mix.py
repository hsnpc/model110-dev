"""Examine the unequal-line controls both inside and before the original window."""
from pathlib import Path
import csv,gzip,sys
import numpy as np

def read(p):
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:return list(csv.DictReader(f))

def save(p,values):
    if not values:return
    with p.open('w') as f:
        w=csv.DictWriter(f,list(values[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(values)

def check(base,new,out):
    a,b=(p/'observed/controls/beat-holdout'for p in (base,new))
    plan=read(a/'plan.csv')
    assert len(plan)==60 and plan==read(b/'plan.csv')
    left,right=(read(p/'frames.csv.gz')for p in (a,b))
    assert len(left)==len(right)==8100
    detailed=[];changed=[]
    for z in plan:
        key=z['id']
        old,cur=([r for r in rows if r['id']==key]for rows in (left,right))
        assert len(old)==len(cur)==135
        assert all(x[k]==y[k] for x,y in zip(old,cur)for k in x if k!='measured_c')
        t=np.array([float(x['ms'])for x in old])
        f,g=(np.array([float(x['measured_c'] or 'nan')for x in w])for w in (old,cur))
        valid=np.isfinite(f)
        assert np.array_equal(valid,np.isfinite(g))
        center=float(z['ref'])*2**(({'A2':45,'E2':40,'A4':69}[z['key']]-69)/12)
        lo,hi=1200*np.log2(1+float(z['beat'])*.5*np.array([-1.,1.])/center)
        delta=valid&(f!=g)
        for j in np.flatnonzero(delta):
            changed.append(dict(id=key,ms=t[j],first_partial=old[j]['h1_envelope'],low=lo,high=hi,
                       before_dev9=f[j-1],before_dev12=g[j-1],dev9=f[j],dev12=g[j],after_dev9=f[j+1],after_dev12=g[j+1]))
        for name,mask in [('full',t>=0),('late',t>=650)]:
            pairs=mask[1:]&valid[1:]&valid[:-1]
            r=dict(id=key,window=name,total=sum(mask),missing=sum(mask&~valid),changed=sum(mask&delta),pairs=sum(pairs))
            for version,q in [('dev9',f),('dev12',g)]:
                d=abs(np.diff(q))[pairs]
                v=q[mask&valid]
                outside=np.maximum(0,np.maximum(v-hi,lo-v))
                for threshold in (1,5):
                    r['over'+str(threshold)+'_'+version]=sum(d>threshold)
                    r['outside'+str(threshold)+'_'+version]=sum(outside>threshold)
                r['sum_step_'+version]=sum(d)
            detailed.append(r)
    save(out/'mixtures.csv',detailed)
    save(out/'mixture-changes.csv',changed)
    for name in ('full','late'):
        print(name,{k:round(float(sum(r[k]for r in detailed if r['window']==name)),4)for k in list(detailed[0])[2:]})

if __name__=='__main__':check(*map(Path,sys.argv[1:]))
