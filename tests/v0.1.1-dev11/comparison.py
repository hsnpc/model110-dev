"""Three-way primary results, preserving common support and previous observations."""
from collections import Counter
from pathlib import Path
from statistics import median
import sys, csv, gzip
from audit import read, write, key, ROOT
old=ROOT/'validation/v0.1.1-dev10'
out=Path(sys.argv[1])
vlist=('dev9','dev10','dev11')
left=old/'real'
right=out/'real'
frames={}
streams={}
def take(p,v):
    return {key(r):r for r in read(p/'cases.csv') if r['version']==v and r['guide']=='fixed' and r['family']!='Generated'}
sets={v:take(left if v=='dev10' else right,v) for v in vlist}
assert sets['dev9']==take(left,'dev9')
comparisons=[]; summaries=[]; clocks=[]
for v,data in sets.items():
    assert len(data)==1440 and data.keys()==sets['dev9'].keys()
    for domain in ['all']+sorted({r['family']for r in data.values()}):
        rows=[r for r in data.values() if domain=='all' or domain==r['family']]
        stamp=[float(r['arrival_ms']) for r in rows if r['arrival_ms']]
        q=dict(version=v,family=domain,n=len(rows),recordings=len({r['id'] for r in rows}),median_ms=median(stamp))
        for k in 'arrived eligible_after departed over1_run over5_run terminal3 hold unavailable_after valid over5'.split():
            q[k]=sum(int(r[k])for r in rows)
        for k in 'outside_after_ms absolute_c'.split():q[k]=round(sum(float(r[k])for r in rows),5)
        summaries.append(q)
for k in sets['dev9']:
    three=[sets[v][k]for v in vlist]
    for a,b in ((0,1),(1,2),(0,2)):
        x,y=three[a],three[b]
        row={k:x[k] for k in ('id','family','path','mode','amount')}
        row.update(first=vlist[a],last=vlist[b])
        for metric in ('departed','arrived','eligible_after','over1_run','over5_run','hold','terminal3','valid','over5','outside_after_ms','absolute_c'):
            row[metric]=round(float(y[metric])-float(x[metric]),8)
        assert x['arrival_ms']==y['arrival_ms']
        if any(list(row.values())[7:]):comparisons.append(row)
for v,p in [('dev10',left),('dev11',right)]:
    frames[v]={(*key(r),r['ms']):r for r in read(p/'frames.csv')}
    streams[v]={key(r):r for r in read(p/'streams.csv')}
    assert len(streams[v])==2772
assert streams['dev10'].keys()==streams['dev11'].keys()
for k,x in streams['dev10'].items():
    y=streams['dev11'][k]
    assert x['dev9']==y['dev9']
    assert all(int(r[f])==0 for r in (x,y) for f in ('detection','target','phase'))
    if x['dev10']!=y['dev11']:
        clocks.append(dict(zip(('id','path','mode'),k),dev9=x['dev9'],dev10=x['dev10'],dev11=y['dev11']))
changes=[]
for k in sorted(set(frames['dev10'])|set(frames['dev11'])):
    x,y=(frames[v].get(k) for v in ('dev10','dev11'))
    rec={k:(x or y)[k]for k in ('id','family','path','mode','ms','fixed','spectrum','dev9')}
    if x and y: assert all(x[k]==y[k] for k in rec)
    rec.update(dev10=x['dev10'] if x else rec['dev9'],dev11=y['dev11'] if y else rec['dev9'])
    if rec['dev10']!=rec['dev11']:changes.append(rec)
assert {key(r)for r in changes}=={key(r)for r in clocks}
write(right,'changed-since-dev10.csv',changes)
write(right,'streams-since-dev10.csv',clocks)
write(right,'three-way.csv',summaries)
write(right,'differences.csv',comparisons)
for r in summaries:
    if r['family']=='all':print(*r.values())
print('Changed vs dev10',len(clocks),'streams',len(changes),'callbacks')
offsets=[read(p/'offsets.csv')for p in [out/'baseline',left,right]]
delta=[]
for x,y,z in zip(*offsets,strict=True):
    assert all(x[k]==y[k]==z[k]for k in ('id','mode','path','pcm','pad','orig'))
    if y['stream']==z['stream']:continue
    rec={k:x[k]for k in ('id','mode','path','pad','orig','pcm')}
    for v,r in zip(vlist,(x,y,z)):
        for f in ('paired_arrival_ms','paired_departed','paired_hold','paired_terminal3','spec_departed','stream'):
            rec[v+'_'+f]=r[f]
    delta.append(rec)
write(right,'offset-differences.csv',delta)
print('Start offsets with output changes vs dev10',len(delta))
for r in delta:
    a,b=r['dev10_paired_arrival_ms'],r['dev11_paired_arrival_ms']
    if a!=b:print(r['id'],r['path'],r['mode'],r['pad'],a,b)
