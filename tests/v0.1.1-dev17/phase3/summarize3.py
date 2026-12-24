"""Summarize the four predeclared groups, without reclassifying historical scores."""
from pathlib import Path
import csv
import os
import statistics
from collections import Counter

root = Path(os.environ['REPORT3'])


def load(name):
    with (root/(name+'.csv')).open() as file:
        return list(csv.DictReader(file))


def group(row):
    name = row['id']
    if 'piccolo' in name: return 'Piccolo'
    if 'altorecorder' in name: return 'Alto recorder'
    if 'orch_tubasus_' in name: return 'Tuba F1'
    return row['family'] if row['family'] in ('Bowed','Piano') else 'Other'


def total(data,field):
    return sum(int(r[field]) for r in data)


def series(data,field):
    return [float(r[field]) for r in data if r[field]!='']


def med(data,field):
    s=series(data,field)
    return round(statistics.median(s),4) if s else ''


def save(name, data):
    if not data: return
    with (root/(name+'.csv')).open('w') as file:
        w=csv.DictWriter(file, data[0],lineterminator='\n')
        w.writeheader()
        w.writerows(data)


hist=load('historical')
timeline=load('timeline')
neighbors=load('neighbors')
bow=load('bowed')
assert len(hist)==67 and len(timeline)==201 and len(neighbors)==1176
assert sum(int(r['common']) for r in hist if r['endpoint'] in ('lag','overshoot'))==34
assert sum(int(r['consistent']) for r in hist if r['endpoint'] in ('lag','overshoot'))==5
summary=[]
delay=[]
for name in ('Piccolo','Alto recorder','Tuba F1','Piano','Bowed','Other','All'):
    h=[r for r in hist if group(r)==name or name=='All']
    t=[r for r in timeline if r['id'] in {m['id'] for m in h}]
    summary.append(dict(group=name,n=len(h),ref_unresolved=total(h,'a_unresolved'),
        neighbor_unresolved=total(h,'b_unresolved'),neighbor_eligible=total(h,'b_eligible_after'),
        neighbor_arrived=total(h,'b_arrived'),neighbor_terminal=total(h,'b_terminal3'),
        neighbor_unsupported=len(h)-total(h,'b_end_support'),
        remained_unresolved=sum(r['a_unresolved']==r['b_unresolved']=='1' for r in h),
        first_state_before_stop=sum(float(x)<0 for x in series(h,'first_state_ms')),
        pitch_gt1_before_stop=sum(float(x)<0 for x in series(h,'first_gt1_ms')),
        historic_clip_cases=sum(v>0 for v in series(h,'clip_n')),
        historical_lag=sum(r['endpoint']=='lag' for r in h),
        endpoint_consistent=total(h,'consistent'),
        raw_hit_cases=sum(x>0 for x in series(h,'raw_hits')),
        fused_hit_cases=sum(x>0 for x in series(h,'fused_hits')),
        plateau_cases=sum(x>0 for x in series(h,'plateau_n')),
        partial_cases=sum(x>0 for x in series(h,'partial_n')),
        h1_gate_before=med(t,'h1_gate_four_hops_before'),h1_gate_at=med(t,'a_h1_level'),
        phase_agreement=total(h,'phase_n'),
        third_order_min_nyquist_hz=round(min(series(t,'a_h3_nyquist_hz')),2)))
    for field in ('raw','fused'):
        supported=[r for r in h if all(r[f'{field}_mae_{ms}'] for ms in (0,24,48,72,96))]
        for lag in (0,24,48,72,96):
            delay.append(dict(group=name,stage=field,lag_ms=lag,n=len(supported),
                              median_triple_mae=med(supported,f'{field}_mae_{lag}')))
save('groups',summary)
save('timing',delay)

tube=[r for r in timeline if 'orch_tubasus_' in r['id']]
supported=[r for r in tube if r['limited'] and r['raw'] and r['mirror_clip']]
assert len(tube)==21
print('Tuba matched frames',len(supported),'of',len(tube))
print('Tuba clips, down / up',
      sum(abs(float(r['limited'])-float(r['raw']))>1e-7 for r in supported),
      sum(abs(float(r['mirror_clip']))>1e-7 for r in supported))
print('Tuba opposite controls above five cents',
      sum(int(r['mirror_5']) for r in hist if 'orch_tubasus_' in r['id']))
print('Tuba maximum source time gap in ms',max(abs(x) for x in series(tube,'mirror_source_gap_ms')))
print('Tuba signed change in error from limiter, better / same / worse')
changes=[]
for r in supported:
    delta=abs(float(r['limited'])-float(r['history_expected']))-abs(float(r['raw'])-float(r['history_expected']))
    changes.append(1 if delta>1e-7 else -1 if delta< -1e-7 else 0)
print([changes.count(i) for i in (-1,0,1)])
for field in ('raw','limited','median','lock','fused','filtered'):
    print(field,'supported',len(series(tube,field)),'median absolute error',
          round(statistics.median(abs(float(r[field])-float(r['history_expected'])) for r in tube if r[field]),4)
          if series(tube,field) else 'n/a')
piano=[r for r in timeline if r['id'] in ('meta_028_1','meta_093_4') and r['h1_gate_four_hops_before'] and r['a_h1_level']]
print('Piano H1 gate ratio fell',sum(float(r['a_h1_level'])<float(r['h1_gate_four_hops_before']) for r in piano),'of',len(piano))
bt=[r for r in neighbors if r['tail']=='1']
assert len(bt)==576 and len(bow)==72
print('Bowed before turn, differing flags',sum(n<0 for n in series(bt,'first_state_ms')),
      'visible pitch gap over one cent',sum(n<0 for n in series(bt,'first_gt1_ms')),'of',len(bt))
print('Bowed state and pitch gap both observed, state first, same, pitch first')
order=[float(r['first_state_ms'])-float(r['first_gt1_ms']) for r in bt if r['first_state_ms'] and r['first_gt1_ms']]
print(len(order),sum(n<0 for n in order),sum(n==0 for n in order),sum(n>0 for n in order))
print('Bowed first differing states',Counter(tag for r in bt for tag in r['first_state'].split('|') if tag))
print('Bowed H1/H2 first difference support')
for f in ('delta_h1','delta_h2','delta_h3'):
    levels=series(bt,f)
    print(f,'supported',len(levels),'at most one cent',sum(abs(n)<=1 for n in levels))
print('Bowed median output / guide / residual start RMS, cents',*[med(bow,f) for f in ('output16','guide','difference16')])
print('Bowed median peak adjacent gap',med(bow,'max_adjacent'))
print('Bowed maximum peak adjacent gap',max(series(bow,'max_adjacent')))
print('Bowed residual exceeded one cent at the largest adjacent output gap',
      sum(n>1 for n in series(bow,'residual_delta')),'of',len(bow))
print('D-flat 2 retained departures / unresolved',len(load('db2')),total(load('db2'),'unresolved16'))
