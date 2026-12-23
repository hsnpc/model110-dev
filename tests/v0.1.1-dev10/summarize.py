"""Reconcile per-input shifts, non-arrivals and paired offsets without dropping failures."""
from pathlib import Path
from collections import defaultdict
from statistics import median
import csv,sys

def read(p):
    with p.open() as f:return list(csv.DictReader(f))
def write(p,items):
    with p.open('w') as f:
        w=csv.DictWriter(f,list(items[0]),lineterminator='\n')
        w.writeheader();w.writerows(items)

def summarize(out):
    root=out/'real'
    a,b=(read(out/q/'offsets.csv') for q in ('baseline','real'))
    groups=defaultdict(list)
    for x,y in zip(a,b,strict=True):
        assert all(x[k]==y[k]for k in ('id','mode','path','pcm','pad','orig'))
        for scope,val in [('all','all'),('roster','original' if x['orig']=='1' else 'additional'),
                          ('mode',x['mode']),('recording',x['id']),('pad',x['pad'])]:
            groups[scope,val].append((x,y))
    report=[]
    for (axis,val),g in groups.items():
        for guide in ['paired','spec']:
            rec=dict(axis=axis,value=val,guide=guide,n=len(g),changed=sum(x['stream']!=y['stream'] for x,y in g))
            for f in 'arrived eligible_after departed over1_run over5_run terminal3 hold valid'.split():
                key=guide+'_'+f
                rec['dev9_'+f]=sum(int(x[key])for x,y in g)
                rec['dev10_'+f]=sum(int(y[key])for x,y in g)
                rec[f+'_down']=sum(int(x[key])>int(y[key])for x,y in g)
                rec[f+'_up']=sum(int(x[key])<int(y[key])for x,y in g)
            times=[float(y[guide+'_arrival_ms'])-float(x[guide+'_arrival_ms'])for x,y in g if x[guide+'_arrival_ms'] and y[guide+'_arrival_ms']]
            rec.update(shared=len(times),earlier=sum(t<0 for t in times),later=sum(t>0 for t in times),median_ms=median(times)if times else '')
            report.append(rec)
    write(root/'offset-summary.csv',report)
    traces=read(root/'frames.csv')
    report=[]
    for name in ['all']+sorted({r['id']for r in traces}):
        subset=[r for r in traces if name=='all' or name==r['id']]
        for guide in ['fixed','spectrum']:
            avail=[z for z in subset if z[guide]]
            errors=[[abs(float(r[v])-float(r[guide])) for r in avail] for v in ('dev9','dev10')]
            x,y=errors
            report.append(dict(id=name,guide=guide,changed=len(subset),available=len(avail),better=sum(i>j for i,j in zip(x,y)),
                               worse=sum(i<j for i,j in zip(x,y)),dev9_mae=sum(x)/len(x),dev10_mae=sum(y)/len(y)))
    write(root/'frame-summary.csv',report)
    rows=read(root/'remaining.csv')
    counts=[]
    for label in ['all']+sorted({r['family']for r in rows}):
        data=[r for r in rows if label=='all' or r['family']==label]
        rec=dict(family=label,trials=len(data),recordings=len({r['id']for r in data}),movements=len({(r['id'],r['path'])for r in data}))
        for severity in ['strict_only','over1','over5']:
            for ending in ['recovered','persistent']:
                rec[severity+'_'+ending]=sum(r['severity']==severity and r['ending']==ending for r in data)
        counts.append(rec)
    write(root/'residual-families.csv',counts)
if __name__=='__main__':summarize(Path(sys.argv[1]))
