"""Paired per-trial and per-reading errors at the partial-disagreement boundary."""
from collections import defaultdict
from pathlib import Path
import statistics
import sys
import numpy as np
from boundary import save, short

def first(t,mask,zero):
    j=np.flatnonzero(mask)
    return round(1000*(t[j[0]]-zero),6) if len(j) else ''

def estimate(meta,mat,label):
    t,y,lo,hi,m,base=mat
    active=(t>=.25)&(t<1.1)
    if label=='dry':
        lo=hi=base+m
    interval=np.maximum(0.,np.maximum(lo-y,y-hi))
    keep=active&np.isfinite(interval)
    e=interval[keep]
    steps=abs(np.diff(y-m))[keep[1:]&keep[:-1]]
    stop=(t>=.44)&(t<.58)&keep
    after=(t>=.90)&keep
    q=dict(n=active.sum(),missing=(active&~np.isfinite(y)).sum(),used=len(e),over5=(e>5).sum(),
           over1=(e>1).sum(),total=e.sum(),pairs=len(steps),step1=(steps>1).sum(),step5=(steps>5).sum(),
           pause_n=stop.sum(),pause_over5=sum(interval[stop]>5),late_n=after.sum(),late_over1=sum(interval[after]>1))
    if meta['scene']=='recorded':
        delta=y-(lo-m)
        down=keep&(delta<=-10)&(t<=.80)
        first_ms=first(t,down,.345)
        up=keep&(delta>=-4)&(t>=.58)&(np.cumsum(down)>0)
        q.update(missed_pause=int(not np.any(down&(t<.58))),down_ms=first_ms,up_ms=first(t,up,.69))
    else:
        q.update(missed_pause='',down_ms='',up_ms='')
    return q,np.where(keep,interval,np.nan)

def summaries(rows,versions):
    groups=defaultdict(list)
    for row in rows:
        key='scene',row['scene'],row['guide']
        groups[key].append(row)
        if row['scene']=='recorded':
            for name in ('source','order','shift','mode'):
                groups[name,row[name],row['guide']].append(row)
    out=[]
    for (name,val,guide),g in groups.items():
        rec=dict(group=name,value=val,guide=guide,n_trials=len(g))
        for v in versions:
            for k in (x for x in g[0] if x.endswith('_'+v)):
                values=[r[k] for r in g if r[k]!='']
                if not values:continue
                if '_ms_' in k:
                    rec[k]=statistics.median(values)
                    rec[k+'_count']=len(values)
                else:rec[k]=sum(values)
            rec['mae_'+v]=rec['total_'+v]/max(1,rec['used_'+v])
        if len(versions)==2:
            for k in ['changed','further','closer','new5','avoided5','new1','avoided1','more_loss','less_loss','earlier_down','later_down','earlier_up','later_up']:
                rec[k]=sum(r[k] for r in g)
        out.append(rec)
    return out

def evaluate(source,dest,versions):
    dest.mkdir(exist_ok=True,parents=True)
    lists=[short.read(source/(v+'.csv')) for v in versions]
    arrays=[np.load(source/(v+'.npz')) for v in versions]
    assert len(lists[0])==1044
    rows=[];changes=[];ids=[]
    for j,meta in enumerate(zip(*lists,strict=True)):
        conditions={k:v for k,v in meta[0].items() if k!='stream'}
        mats=[a['arr_'+str(j)] for a in arrays]
        for r,mat in zip(meta,mats,strict=True):
            assert all(r[k]==u for k,u in conditions.items())
            np.testing.assert_array_equal(np.delete(mat,1,axis=0),np.delete(mats[0],1,axis=0))
            np.testing.assert_array_equal(np.isfinite(mat[1]),np.isfinite(mats[0][1]))
        ids.append(dict(id=j,**conditions,**{v:r['stream'] for r,v in zip(meta,versions)}))
        for ref in (('dry','spectrum') if meta[0]['scene']=='recorded' else ('component',)):
            stats,errors=zip(*(estimate(r,mat,ref) for r,mat in zip(meta,mats)))
            row=dict(id=j,**{k:conditions[k] for k in ('source','scene','align','order','shift','mode')},guide=ref)
            for k in stats[0]:
                for q,v in zip(stats,versions):row[k+'_'+v]=q[k]
            if len(versions)==2:
                a,b=errors
                diff=np.isfinite(a)&(a!=b)
                row.update(changed=int(meta[0]['stream']!=meta[1]['stream']),further=sum(a<b),closer=sum(a>b),
                           new5=sum((a<=5)&(b>5)),avoided5=sum((b<=5)&(a>5)),new1=sum((a<=1)&(b>1)),avoided1=sum((b<=1)&(a>1)),
                           more_loss=int(stats[1]['total']>stats[0]['total']),less_loss=int(stats[1]['total']<stats[0]['total']))
                for leg in ('down','up'):
                    u,w=[q[leg+'_ms'] for q in stats]
                    row['earlier_'+leg]=int(u!='' and w!='' and w<u)
                    row['later_'+leg]=int(u!='' and w!='' and w>u)
                for k in np.flatnonzero(diff):
                    changes.append(dict(id=j,source=row['source'],mode=row['mode'],align=row['align'],order=row['order'],shift=row['shift'],guide=ref,
                        ms=mats[0][0,k]*1000,err9=a[k],err10=b[k],delta=b[k]-a[k],worse=int(b[k]>a[k])))
            rows.append(row)
    stats=summaries(rows,versions)
    columns=list(dict.fromkeys(k for r in stats for k in r))
    save(dest/'summary.csv',[{k:r.get(k,'') for k in columns} for r in stats])
    save(dest/'events.csv',changes)
    save(dest/'pairs.csv',rows)
    save(dest/'streams.csv',ids)
    for r in stats:
        if r['group'] in ['source','scene']:print(r)
    for d in arrays:d.close()

if __name__=='__main__':
    evaluate(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
