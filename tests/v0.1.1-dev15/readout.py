"""Summarize paired changes without combining independent protocols or settings."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,sys,statistics,math
q=Path(sys.argv[1])
def read(name):
    with (q/name).open() as stream:return list(csv.DictReader(stream))
def group(data,k):
    sets=defaultdict(list)
    for r in data:sets[r[k]].append(r)
    return sets
def store(name,rows):
    with (q/name).open('w')as file:
        w=csv.DictWriter(file,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def acc(z,k):
    return sum(float(r[k])for r in z)
def count(z,k):
    return int(acc(z,k))
versions=('13','14','15')
panels=[r for r in read('real/scores.csv') if r['family']!='Generated']
out=[]
for v in versions:
    cases=[r for r in panels if r['v']==v]
    for name,s in [('all',cases)]+list(group(cases,'family').items())+list(group(cases,'split').items()):
        failed=[r for r in s if int(r['unresolved'])]
        late=sum(int(float(r['departure_ms'])>=500) for r in failed if r['departure_ms'])
        endpoints=Counter(r['end'] for r in failed)
        assert sum(endpoints.values())==len(failed)
        item=dict(version=v,group=name,trials=len(s),sources=len(set(z['id']for z in s)),
                  **{f:count(s,f) for f in 'arrived eligible_after departed fixed_loss over1_run over5_run unresolved terminal3 hold valid'.split()},
                  last_beyond_1=endpoints['outside'],late_reentry=endpoints['reentered'],inside_1_only=endpoints['all_in'],
                  unsupported=endpoints['unsupported'],late_departure=late,
                  mae=acc(s,'absolute_c')/count(s,'valid'),after450_mae=acc(s,'late_abs_sum')/count(s,'late_n'))
        out.append(item)
store('real/endpoints.csv',out)
x=read('real/after.csv')
out=[]
for v in versions:
    metrics=['one','two','five','strict']
    out.append(dict(version=v,eligible=len(x),samples=count(x,'pairs'+v),
                    **{m:sum(int(r[m+v])>=3 for r in x)for m in metrics},
                    outside_samples=count(x,'after_out'+v),outside_ms=acc(x,'outside_ms'+v),
                    mae=acc(x,'after_abs'+v)/count(x,'pairs'+v)))
store('real/shared-window.csv',out)
traces=read('real/isolation.csv')
out=[]
for tag,data in group(traces,'variant').items():
    out.append(dict(variant=tag,streams=len(data),different=sum(int(r['edits'])>0 for r in data),
         **{f:count(data,f)for f in 'edits valid arrived eligible_after departed over1_run over5_run unresolved terminal3 hold'.split()},
         mae=acc(data,'absolute_c')/acc(data,'valid')))
store('real/isolation-summary.csv',out)
long=read('baseline/horizon.csv')+read('real/horizon.csv')
out=[]
for kind in ('real','oscillator'):
    blocks=group([q for q in long if (q['family']=='Generated')==(kind=='oscillator')],'version')
    ids={r['pcm']for r in blocks['14']}
    for v,a in blocks.items():
        assert set(r['pcm']for r in a)==ids
        out.append(dict(kind=kind,version=v,n=len(a),sources=len(set(r['id']for r in a)),
                        changed=sum(r['trace']!=s['trace']for r,s in zip(a,blocks['14'],strict=True)),
                        **{k:count(a,k)for k in list(a[0])[8:]}))
store('real/horizons.csv',out)
starts=[r for r in read('real/origins.csv') if r['retained14']=='1']
add=read('real/origin-edits.csv')
pairs={(r['arm'],r['id'],r['path'],r['mode'],r['pad']):r for r in add}
out=[]
for key in ('all','common','new','original','alternate'):
    t=[r for r in starts if {'all':True,'common':r['eligible_after14']==r['eligible_after15']=='1',
       'new':r['eligible_after14']=='0' and r['eligible_after15']=='1',
       'original':r['orig']=='1','alternate':r['orig']=='0'}[key]]
    for v in ('14','15'):
        block=dict(scope=key,version=v,n=len(t),sources=len(set(r['id']for r in t)),
                   **{f:count(t,f+v)for f in 'arrived eligible_after departed over1_run over5_run unresolved terminal3 hold valid'.split()})
        for metric,same in [('fixed_loss','departed'),('fixed_unresolved','unresolved')]:
            total=0
            for r in t:
                uid=tuple(r[k]for k in ('arm','id','path','mode','pad'))
                total+=int(pairs[uid][metric+v]) if uid in pairs else int(r[same+v])
            block[metric]=total
            if v=='14':assert total==block[same]
        out.append(block)
store('real/start-cohorts.csv',out)
print('Verified',len(starts),'start positions and',len(long),'duration rows.')
