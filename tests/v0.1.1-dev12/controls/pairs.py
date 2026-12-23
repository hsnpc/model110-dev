"""Audit every step on the 108 fixed-pair paths of the historical sweep."""
from pathlib import Path
from collections import defaultdict
import csv,gzip,sys
import numpy as np
from mix import save,read

def load(d):
    subset=defaultdict(list)
    with gzip.open(d/'aux/sweep/probes.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            if r['path']=='pair':
                subset[r['job'],r['mode']].append([float(q)for q in list(r.values())[3:]])
    return subset

def check(base,new,out):
    x,y=load(base),load(new)
    assert len(x)==108 and x.keys()==y.keys()
    detailed=[];changed=[]
    files=[p/'observed/controls/sweep' for p in (base,new)]
    a,b=[read(p/'sweep-trials.csv')for p in files]
    assert len(a)==len(b)==432
    assert read(files[0]/'ring-trials.csv')==read(files[1]/'ring-trials.csv')
    for old,cur in zip(a,b,strict=True):
        key=old['job'],old['mode']
        assert all(old[k]==cur[k]for k in old if k!='stream_sha256')
        if old['path']!='pair':
            assert old==cur
            continue
        X,Y=np.asarray(x[key]),np.asarray(y[key])
        assert np.array_equal(np.delete(X,2,axis=1),np.delete(Y,2,axis=1))
        t=X[:,0]/float(old['rate'])-.35
        f=float(old['base_hz'])
        spacing=float(old['rate_hz'])
        high=1200*np.log2((f+spacing)/f)
        v=X[:,1]==1
        c,d=[1200*np.log2(np.maximum(r[:,2],.1)/f)for r in (X,Y)]
        mask=(c!=d)
        assert bool(mask.any())==(old['stream_sha256']!=cur['stream_sha256'])
        lo=.54+float(old['duration_ms'])/1000+.10
        dip=(np.rint(t*spacing-.5)+.5)/spacing
        for j in np.flatnonzero(mask):
            changed.append(dict(job=key[0],mode=key[1],hz=f,spacing=spacing,high_c=high,
                          ms=1000*t[j],from_dip_ms=1000*(t[j]-dip[j]),before=c[j-1],dev9=c[j],dev12=d[j],after=c[j+1]))
        for name,active in [('full',t>=0),('late',t>=lo),('dip',(t>=.10)&(abs(t-dip)<=.048))]:
            ok=v&active
            pairs=ok[1:]&v[:-1]
            row=dict(job=key[0],mode=key[1],window=name,frames=sum(active),missing=sum(active&~v),
                      changed=sum(mask&active),pairs=sum(pairs))
            for tag,val in [('dev9',c),('dev12',d)]:
                shift=abs(np.diff(val))[pairs]
                error=np.maximum(0,np.maximum(-val[ok],val[ok]-high))
                for threshold in (1,5):
                    row['step'+str(threshold)+'_'+tag]=sum(shift>threshold)
                    row['outside'+str(threshold)+'_'+tag]=sum(error>threshold)
                row['sum_step_'+tag]=sum(shift)
            detailed.append(row)
    save(out/'sweep-pairs.csv',detailed)
    save(out/'sweep-changes.csv',changed)
    for section in ('full','late','dip'):
        print(section,{k:round(float(sum(r[k]for r in detailed if r['window']==section)),4)for k in list(detailed[0])[3:]})

if __name__=='__main__':check(*map(Path,sys.argv[1:]))
