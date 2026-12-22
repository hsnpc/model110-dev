"""Compare like-for-like results. Endpoints for the old and new dry traces can differ."""
from pathlib import Path
from collections import defaultdict
import argparse, csv
import numpy as np
from sweep import read,save
BASE=Path(__file__).resolve().parents[3]/'validation/v0.1.1-dev1/travel'
def keyed(rows):
    lookup={(r['id'],r['route'],r['path']):r for r in rows}
    assert len(lookup)==len(rows)
    return lookup
def report(trials,dest,previous=None):
    old=keyed(read((previous or trials)/'trials.csv'))
    new=keyed(read(trials/'trials.csv'))
    assert old.keys()==new.keys()
    if previous:
        prev=keyed(read(previous/'hashes.csv'))
        curr=keyed(read(trials/'hashes.csv'))
        assert prev.keys()==curr.keys()
        assert all(prev[k]['pcm']==curr[k]['pcm'] for k in prev)
        assert read(previous/'plan.csv')==read(trials/'plan.csv')
    groups=defaultdict(list)
    for k,z in new.items():
        if previous:
            x=old[k]
        else:
            if z['route']=='auto': continue
            x=old[z['id'],'auto',z['path']]
        for axis in ('total','route','path','family','split','mode'):
            name=z[axis] if axis!='total' else 'all'
            groups['late' if k[2]=='late' else 'regular',axis,name].append((x,z))
    rows=[]
    for (window,axis,value),g in groups.items():
        valid=[(a,b) for a,b in g if a['supported']==b['supported']=='1']
        d=dict(window=window,axis=axis,value=value,trials=len(g),both_supported=len(valid))
        for field in ('supported','strict','hold1','hold5','missed','wrong'):
            d[field+'_a']=sum(int(a[field])for a,b in g)
            d[field+'_b']=sum(int(b[field])for a,b in g)
        for field in ('strict','hold1','hold5'):
            d[field+'_lost']=sum(a[field]>b[field]for a,b in valid)
            d[field+'_gained']=sum(a[field]<b[field]for a,b in valid)
        dt=[float(b['hit3_ms'])-float(a['hit3_ms'])for a,b in valid if a['hit3_ms'] and b['hit3_ms']]
        d.update(both_hit=len(dt),slower=sum(t>.01 for t in dt),faster=sum(t<-.01 for t in dt),
                 delta_ms_p50=round(float(np.median(dt)),3) if dt else '',
                 delta_ms_p90=round(float(np.percentile(dt,90)),3) if dt else '')
        rows.append(d)
    save(dest,rows)
    for d in rows:
        if d['axis']=='route' and d['window']=='regular':print(d)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trials',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--paired-build',action='store_true')
    a=p.parse_args()
    report(a.trials,a.output,BASE if a.paired_build else None)
