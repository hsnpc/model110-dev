"""Summarize gain/loss pairs without pooling unrelated guides, windows or settings."""
import collections
import csv
from pathlib import Path
import statistics
import sys
import math

ROOT=Path(__file__).resolve().parents[2]
PRIOR=ROOT/'validation/v0.1.1-dev5'

def read(f):
    with f.open() as stream:
        return list(csv.DictReader(stream))

def save(f,rows):
    assert rows
    with f.open('w') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def pairs(directory):
    data=read(directory/'cases.csv')
    def collect(name):
        return {(r['id'],r['path'],r['mode'],r['guide']):r for r in data if r['version']==name}
    left,right=collect('dev5'),collect('dev6')
    assert left.keys()==right.keys()
    allrows=[]
    for guide in ('fixed','own','spectrum'):
        tests=[(a,right[k]) for k,a in left.items() if a['family']!='Generated' and a['guide']==guide]
        assert len(tests)==1440
        labels={'All':tests}
        for k in ('family','mode','path'):
            for name in sorted({r[k]for r,t in tests}):
                labels[name]=[(r,t)for r,t in tests if r[k]==name]
        labels['eligible in both']=[(a,b)for a,b in tests if a['eligible_after']==b['eligible_after']=='1']
        labels['dev5 departures']=[(a,b)for a,b in tests if a['departed']=='1']
        for group,records in labels.items():
            base=dict(guide=guide,subset=group,n=len(records))
            for k in ('arrived','eligible_after','departed','over1_run','over5_run','terminal3','hold','hold1','hold5'):
                more=[a for a,b in records if int(a[k])<int(b[k])]
                less=[a for a,b in records if int(a[k])>int(b[k])]
                count=lambda x:len({a['id'] for a in x})
                allrows.append(dict(**base,measure=k,dev5=sum(int(a[k])for a,b in records),
                    dev6=sum(int(b[k])for a,b in records),increased=len(more),decreased=len(less),
                    more_clips=count(more),fewer_clips=count(less)))
    save(directory/'gains-losses.csv',allrows)
    for row in allrows:
        if row['guide']=='fixed' and row['subset']=='All':
            print(row['measure'],*[row[k]for k in ('dev5','dev6','increased','decreased','more_clips','fewer_clips')])
    fixed=[(a,right[k])for k,a in left.items() if a['family']!='Generated' and a['guide']=='fixed']
    clocks=[float(b['arrival_ms'])-float(a['arrival_ms'])for a,b in fixed if a['arrival_ms'] and b['arrival_ms']]
    print('arrival timing',len(clocks),sum(x<0 for x in clocks),sum(x>0 for x in clocks))
    residual=[dict(id=a['id'],path=a['path'],mode=a['mode'],family=a['family'],amount=a['amount'],
            prior=a['departed'],remaining=b['departed'],over1=b['over1_run'],over5=b['over5_run'],
            terminal=b['terminal3'],first_ms=b['departure_ms'],peak=b['peak_after'])
            for a,b in fixed if '1' in (a['departed'],b['departed'])]
    save(directory/'departure-ledger.csv',residual)
    print('remaining',collections.Counter(r['family']for r in residual if r['remaining']=='1'))
    print('avoided',collections.Counter((r['id'],r['path'])for r in residual if r['remaining']=='0'))
    print('over5',collections.Counter((r['id'],r['path'])for r in residual if r['over5']=='1'))

def beats(report):
    out=report/'beats'
    prior=read(PRIOR/'safety/beats/streams.csv')
    new=read(report/'safety/beats/streams.csv')
    assert len(prior)==len(new)==2640
    paired=[]
    for a,b in zip(prior,new,strict=True):
        assert all(a[k]==b[k]for k in a if k!='dev4')
        paired.append(dict(index=a['index'],mode=a['mode'],path=a['path'],dev4=a['dev4'],dev5=a['dev5'],
                      dev6=b['dev6'],restored=int(a['dev4']==b['dev6'] and a['dev4']!=a['dev5']),
                      different_from_dev4=int(a['dev4']!=b['dev6'])))
    save(out/'three-way.csv',paired)
    print('Identical to dev4',sum(r['different_from_dev4']==0 for r in paired),'restored',sum(r['restored'] for r in paired))
    a,b=(read(out/f'expanded{i}.csv') for i in (5,6))
    groups=collections.defaultdict(list)
    changed=[]
    for x,y in zip(a,b,strict=True):
        for f in list(x)[:17]+['frames','positions','missing','pairs','labels','rings']:assert x[f]==y[f],f
        for kind in ('All',x['shape']):groups[x['window'],kind].append((x,y))
        if x['sha']!=y['sha']:
            changed.append({**{k:x[k] for k in list(x)[:17]},**{k+'_'+v:r[k]for r,v in ((x,'dev5'),(y,'dev6')) for k in list(x)[17:-2]}})
    summaries=[]
    for (window,kind),data in groups.items():
        row=dict(window=window,shape=kind,n=len(data),changed=sum(x['sha']!=y['sha']for x,y in data))
        for k in ('positions','missing','over1','over5','over50','pairs','step1','step5','held1','loss','variation'):
            xs,ys=zip(*[(float(x[k]),float(y[k])) for x,y in data])
            for label,values in (('dev5',xs),('dev6',ys)):
                row[k+'_'+label]=round(sum(values),8)
            row[k+'_up']=sum(i<j for i,j in zip(xs,ys))
            row[k+'_down']=sum(i>j for i,j in zip(xs,ys))
        summaries.append(row)
        if kind=='All':print('Expanded',window,len(data),row['changed'],*[row[k+'_'+z]for k in ('over1','over5','step1','step5','held1')for z in ('dev5','dev6')])
    assert len(groups['full','All'])==1152
    save(out/'expanded-summary.csv',summaries)
    if changed:save(out/'expanded-diffs.csv',changed)

def extended(d):
    tails=read(d/'tail-checks.csv')
    data=read(d/'continuations.csv')
    traces=read(d/'continuation-traces.csv')
    old={(r['id'],r['path'],r['mode']):r['pcm'] for r in tails}
    result=[]
    for r in data:
        key=('id','path','mode')
        assert old[tuple(r[k]for k in key)]==r['prefix']
        f=[q for q in traces if all(r[k]==q[k] for k in (*key,'profile'))]
        assert float(f[0]['ms'])<0<=float(f[1]['ms'])
        cols={k:r[k] for k in (*key,'profile')}
        for v in ('dev5','dev6'):
            step=float(f[1][v])-float(f[0][v])
            cols[v+'_step']=round(step,8)
            cols[v+'_away']=int(abs(float(f[1][v]))>abs(float(f[0][v])))
            cols[v+'_last']=r[v+'_last']
            cols[v+'_over1']=r[v+'_over1']
            cols[v+'_peak']=r[v+'_peak_step']
        result.append(cols)
    save(d/'join.csv',result)
    for v in ('dev5','dev6'):
        steps=[r[v+'_step']for r in result]
        print(v,'join',len(steps),min(steps),max(steps),sum(abs(k)>1 for k in steps),
              'over1',sum(int(r[v+'_over1'])for r in result),'peak',max(float(r[v+'_peak'])for r in result))

def originals(d):
    names=['earlier-baseline','earlier-confirm','previous-baseline','previous-confirm','fresh-baseline','fresh-confirm']
    recent=set()
    summaries=[]
    for name in names:
        inputs=read(d/name/'plan.csv')
        rows=read(d/name/'streams.csv')
        ids={r['original'] for r in inputs}
        assert len(ids)==32 and len(rows)==384
        if name.startswith('fresh'):assert not ids&recent
        recent |= ids
        summaries.append(dict(panel=name,n=len(rows),sources=len(ids),families=len({r['family']for r in inputs}),
            prior=sum(int(r['prior'])for r in inputs),changed=sum(r['raw5']!=r['raw6'] for r in rows),
            frames=sum(int(r['frames'])for r in rows),pitch=sum(int(r['pitch'])for r in rows),
            other=sum(int(r[k])for k in ('tracked_changed','target','clarity','rms')for r in rows)))
    save(d/'groups.csv',summaries)

if __name__=='__main__':
    report=Path(sys.argv[1])
    for part in (sys.argv[2:] or ('pairs','beats','extended','originals')):
        target=dict(pairs='real',beats='',extended='real',originals='holdout')[part]
        globals()[part](report/target)
