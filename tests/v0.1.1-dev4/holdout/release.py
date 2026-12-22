"""Inspect signed response immediately around each recorded turn."""
import numpy as np


def inspect(t,y,ref,move,start,stop,amp):
    # Preserve the original signed trajectory and do not bridge a gap.
    delta = (y-ref)*np.sign(amp)
    error = y-ref-move
    early = (t >= stop-.120) & (t < stop+.125)
    observation = (t >= start) & (t <= stop+.5)
    valid = np.isfinite(delta) & (abs(error)<=50)
    paired = early & valid
    half = (t >= .5*(start+stop)) & observation & valid & (delta>=abs(amp)*.5)
    hits = np.flatnonzero(half[:-2] & half[1:-1] & half[2:])+2
    adjacent = observation[1:] & observation[:-1] & valid[1:] & valid[:-1]
    steps = np.diff(delta)
    return dict(early=int(early.sum()),pairs=int(paired.sum()),abs_sum=sum(abs(error[paired])),
                finite=int((early & np.isfinite(delta)).sum()),absolute_all=np.nansum(abs(error[early])),
                half=int(bool(len(hits))),half_ms=1000*(t[hits[0]]-.5*(start+stop)) if len(hits) else '',
                adjacent=int(adjacent.sum()),opposing5=int((adjacent & (steps < -5)).sum()),
                step5=int((adjacent & (abs(np.diff(error))>5)).sum()))


def compare(tag,x,y,fixed,own,start,stop,amp):
    rows=[]
    for name,reference in [('fixed',fixed),('own',own)]:
        a=inspect(x[0],x[1],fixed,x[5],start,stop,amp)
        b=inspect(y[0],y[1],reference,y[5],start,stop,amp)
        early=(x[0]>=stop-.120)&(x[0]<stop+.125)
        old=x[1]-fixed-x[5]
        cur=y[1]-reference-y[5]
        valid=early & (abs(old)<=50)&(abs(cur)<=50)
        row=dict(**tag,guide=name,shared=int(valid.sum()),mae_sum_dev3=sum(abs(old[valid])),
                 mae_sum_dev4=sum(abs(cur[valid])),gain_half=int(a['half']<b['half']),
                 lose_half=int(a['half']>b['half']),earlier=int(a['half'] and b['half'] and b['half_ms']<a['half_ms']),
                 later=int(a['half'] and b['half'] and b['half_ms']>a['half_ms']))
        row.update({key+'_dev3':v for key,v in a.items()})
        row.update({key+'_dev4':v for key,v in b.items()})
        rows.append(row)
    return rows


def aggregate(rows):
    result=[]
    for g in ('fixed','own'):
        for p in ('turn','cycle','dip'):
            sub=[r for r in rows if r['guide']==g and r['path']==p]
            q=dict(path=p,guide=g,trials=len(sub))
            for key in ('gain_half','lose_half','earlier','later','shared'):
                q[key]=sum(x[key] for x in sub)
            for v in ('dev3','dev4'):
                for k in ('early','pairs','half','adjacent','opposing5','step5'):
                    key=k+'_'+v
                    q[key]=sum(x[key] for x in sub)
                n=q['shared']
                q['shared_mae_'+v]=sum(x['mae_sum_'+v] for x in sub)/n if n else ''
            result.append(q)
    return result
