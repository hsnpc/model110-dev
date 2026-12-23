"""Join dev10–12 on the original trial key, including controls and failed arrivals."""
from pathlib import Path
from statistics import median
from audit import read,write,key,ROOT
import sys
vlist=('dev10','dev11','dev12')
out=Path(sys.argv[1])
paths={v:(ROOT/('validation/v0.1.1-'+v) if v!='dev12' else out)/'real' for v in vlist}
def table(name):
    return {v:read(p/(name+'.csv')) for v,p in paths.items()}
def aligned(data):
    for v,x in data.items():
        assert set(x)==set(data['dev11']),v
    return data
cases=aligned({v:{key(r):r for r in rows if r['guide']=='fixed' and r['version']==v and r['family']!='Generated'} for v,rows in table('cases').items()})
summary=[];changes=[]
for v,items in cases.items():
    assert len(items)==1440
    for f in ['all']+sorted({r['family']for r in items.values()}):
        data=[r for r in items.values() if f=='all'or f==r['family']]
        q=dict(version=v,family=f,n=len(data),recordings=len({r['id']for r in data}),
               median_ms=median(float(r['arrival_ms']) for r in data if r['arrival_ms']))
        for k in 'arrived eligible_after departed over1_run over5_run terminal3 hold unavailable_after valid over5'.split():
            q[k]=sum(int(r[k]) for r in data)
        for k in 'outside_after_ms absolute_c'.split():
            q[k]=round(sum(float(r[k]) for r in data),6)
        summary.append(q)
        if f=='all':print(*q.values())
for k in cases['dev11']:
    for old,new in [('dev10','dev11'),('dev11','dev12'),('dev10','dev12')]:
        x,y=cases[old][k],cases[new][k]
        diff={i:x[i] for i in ('id','family','path','mode','amount')}
        diff.update(first=old,last=new)
        for i in ('departed','arrived','eligible_after','over1_run','over5_run','hold','terminal3','valid','over5','outside_after_ms','absolute_c'):
            diff[i]=round(float(y[i])-float(x[i]),8)
        if x['arrival_ms']!=y['arrival_ms']:print('Changed arrival',k,x['arrival_ms'],y['arrival_ms'])
        changes.append(diff)
write(out/'real','three-way.csv',summary)
write(out/'real','differences.csv',changes)
streams=aligned({v:{key(r):r for r in rows}for v,rows in table('streams').items()})
frames={v:{(*key(r),r['ms']):r for r in rows} for v,rows in table('frames').items()}
for base in vlist[:-1]:
    clocks=[]
    for k in streams[base]:
        data=[streams[v][k] for v in vlist]
        assert len({r['dev9'] for r in data})==1
        assert all(r[f]=='0' for f in ['detection','target','phase'] for r in data)
        if streams[base][k][base]!=streams['dev12'][k]['dev12']:
            clocks.append(dict(zip(('id','path','mode'),k),**{v:r[v] for v,r in zip(vlist,data)}))
    edited=[]
    for k in sorted(set().union(*(v.keys()for v in frames.values()))):
        raws=[frames[v][k]for v in vlist if k in frames[v]]
        fields=('id','family','path','mode','ms','fixed','spectrum','dev9')
        rec={i:raws[0][i] for i in fields}
        assert all(all(r[f]==rec[f] for f in fields)for r in raws)
        for v in vlist:rec[v]=frames[v][k][v]if k in frames[v] else rec['dev9']
        if rec[base]!=rec['dev12']:
            for g in ('fixed','spectrum'):
                ref=rec[g]
                rec[g+'_abs_delta']=round(abs(float(rec['dev12'])-float(ref))-abs(float(rec[base])-float(ref)),8)if ref else ''
            edited.append(rec)
    assert {key(r)for r in edited}=={key(r)for r in clocks}
    write(out/'real','changed-since-'+base+'.csv',edited)
    write(out/'real','streams-since-'+base+'.csv',clocks)
    print('vs',base,len(clocks),'streams',len(edited),'frames')
offsets=table('offsets')
delta=[]
for rows in zip(*offsets.values(),strict=True):
    rec={k:rows[0][k]for k in ('id','mode','path','pad','orig','pcm')}
    assert all(all(r[f]==rec[f]for f in rec)for r in rows)
    if len({r['stream']for r in rows})==1:continue
    for v,r in zip(vlist,rows):
        for f in ('paired_arrival_ms','paired_departed','paired_hold','paired_terminal3','spec_departed','stream'):
            rec[v+'_'+f]=r[f]
    delta.append(rec)
write(out/'real','offset-differences.csv',delta)
more=[]
for v in vlist:
    for scope in ['fixed','own','spectrum']:
        r=next(r for r in read(paths[v]/'summary.csv') if r['version']==v and r['family']=='Recorded' and r['guide']==scope)
        more.append(r)
write(out/'real','guides.csv',more)
