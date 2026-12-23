"""Count changes by commanded sign, recording, mode and family. Use identical membership for timing."""
from pathlib import Path
from collections import defaultdict, Counter
import csv,sys,math
p=Path(sys.argv[1])
def load(name):
    with (p/name).open()as f:return list(csv.DictReader(f))
def save(name,rows):
    with (p/name).open('w',newline='')as f:
        w=csv.DictWriter(f,rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def q(arr,f):
    z=sorted(arr)
    if not z:return ''
    x=(len(z)-1)*f
    return round(z[int(x)]+(x-int(x))*(z[math.ceil(x)]-z[int(x)]),6)
arms=load('paired.csv')
cot=defaultdict(list)
lines=[]
key=lambda r:(r['arm'],r['id'],r['mode'],r['path'])
baseline={key(r):r for r in load('scores.csv') if r['v']=='14'}
for a in arms:
    sign='up' if float(a['amount'])>0 else 'down'
    for tag,label in [('all','all'),('sign',sign),('arm',a['arm']),('family',a['family']),('instrument_id',a['id']),('split',a['split']),('mode',a['mode']),('motion',a['path']),('amount',abs(float(a['amount']))),('arm-sign',a['arm']+'-'+sign)]:
        cot[tag,label].append(a)
    diff=[k for k in ('departed','arrived','eligible_after','terminal3','hold','over1_run','unresolved','over5_run','arrival_ms','last_over1') if a[k+'14']!=a[k+'15']]
    if diff:
        lines.append(dict(arm=a['arm'],id=a['id'],mode=a['mode'],path=a['path'],amount=a['amount'],changes=' '.join(diff),
                 **{k+v:a[k+v]for k in ('arrived','arrival_ms','eligible_after','departed','terminal3','over1_run','unresolved','hold','last_over1') for v in ('14','15')}))
save('changed-trials.csv',lines)
rows=[]
for (axis,label),items in cot.items():
    for v in ('13','14','15'):
        values={k:sum(int(x[k+v])for x in items) for k in ('arrived','eligible_after','departed','fixed_loss','over1_run','over5_run','unresolved','terminal3','hold','valid','last_over1')}
        matched=[x for x in items if all(x['arrived'+i]=='1' for i in ('13','14','15'))]
        timing=[float(x['arrival_ms'+v])for x in matched]
        delta=[float(x['arrival_ms'+v])-float(x['arrival_ms14'])for x in matched]
        source=lambda k:len({x['id'] for x in items if x[k+v]=='1'})
        rows.append(dict(axis=axis,label=label,build='dev'+v,n=len(items),sources=len({x['id'] for x in items}),**values,
                   departed_sources=source('departed'),unresolved_sources=source('unresolved'),
                   matched=len(matched),matched_median=q(timing,.5),matched_p90=q(timing,.9),
                   faster_than_14=sum(z<0 for z in delta),later_than_14=sum(z>0 for z in delta),
                   terminal_abs_sum=sum(abs(float(x['t3'+v]))for x in items if x['end'+v]!='unsupported'),
                   supported_terminal=sum(x['end'+v]!='unsupported'for x in items)))
save('outcomes.csv',rows)
for r in rows:
    if r['axis'] in ('all','sign'):
        print(r['build'],r['label'],*[r[k] for k in ('arrived','eligible_after','departed','fixed_loss','unresolved','last_over1','terminal3','departed_sources','unresolved_sources','matched_median','matched_p90','faster_than_14','later_than_14')])
