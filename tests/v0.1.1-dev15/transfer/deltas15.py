"""Pair reversal latencies and steps by source, mode and side without rounding."""
from verify import rows
from compare15 import save
from collections import defaultdict
from pathlib import Path
import sys,statistics,math

def quantile(x,p):
    if not x:return ''
    y=sorted(x)
    k=(len(y)-1)*p
    lo=math.floor(k)
    hi=math.ceil(k)
    return y[lo]+(y[hi]-y[lo])*(k-lo)

def timing(folder):
    raw=rows(folder/'hold/timing.csv.gz')
    panel={(r['build'],r['id'],r['mode'],r['arm']):r for r in raw}
    report=[];changes=[]
    for ref,new in (('dev13','dev14'),('dev14','dev15'),('dev13','dev15')):
        groups=defaultdict(list)
        for (ver,name,mode,arm),b in panel.items():
            if ver!=new:continue
            a=panel[ref,name,mode,arm]
            for field in ('correct','net_correct','halfway'):
                old=float(a[field]) if a[field] else None
                current=float(b[field]) if b[field] else None
                if old!=current:
                    changes.append(dict(previous=ref,build=new,id=name,mode=mode,arm=arm,metric=field,
                             before=old if old is not None else '',after=current if current is not None else '',
                             delta_ms=current-old if None not in (old,current)else ''))
                for col in ('all','family','mode','id'):
                    groups[col,b.get(col,'all'),arm,field].append((old,current))
        for (axis,point,arm,field),batch in groups.items():
            matched=[(a,b)for a,b in batch if None not in (a,b)]
            a=[k[0]for k in matched];b=[k[1]for k in matched]
            report.append(dict(previous=ref,build=new,axis=axis,point=point,arm=arm,metric=field,n=len(batch),
                paired=len(matched),lost=sum(x is not None and y is None for x,y in batch),
                gained=sum(x is None and y is not None for x,y in batch),faster=sum(x>y for x,y in matched),
                slower=sum(x<y for x,y in matched),before_median=quantile(a,.5),after_median=quantile(b,.5),
                before_p90=quantile(a,.9),after_p90=quantile(b,.9)))
    return report,changes

def slides(folder):
    fields=('supported','common','against1','against5','opposed','net','variation','backslide','slide1','slide3')
    raw=rows(folder/'mirror/native-steps.csv.gz')
    panel={(r['build'],r['id'],r['mode'],r['side']):r for r in raw if r['window']=='100-480'}
    changes=[]
    for ref,new in (('dev13','dev14'),('dev14','dev15'),('dev13','dev15')):
        for (ver,name,mode,side),b in panel.items():
            if ver!=new:continue
            a=panel[ref,name,mode,side]
            if all(abs(float(a[k])-float(b[k]))<1e-8 for k in fields):continue
            z=dict(previous=ref,build=new,id=name,mode=mode,side=side,direction=a['direction'])
            for k in fields:
                z[k+'_before']=a[k]
                z[k+'_after']=b[k]
            changes.append(z)
    return changes

if __name__=='__main__':
    root=Path(sys.argv[1])
    data=timing(root)+(slides(root),)
    for file,batch in zip(('hold/paired-time','hold/time-changes','mirror/slide-changes'),data,strict=True):
        p=root/(file+'.csv')
        if 'write'in sys.argv:save(p,batch)
        assert rows(p)==[{k:str(v)for k,v in r.items()}for r in batch]
