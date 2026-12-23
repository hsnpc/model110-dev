"""Evaluate long errors, terminal recovery and the dev7 priority cohort."""
from audit import read,write,key
from pathlib import Path
import sys
from collections import Counter
out=Path(sys.argv[1])
data=read(out/'cases.csv')
versions=sorted(set(r['version'] for r in data))
cohorts={}
for v in versions:
    cohort={key(r):r for r in data if r['family']!='Generated' and r['version']==v and r['guide']=='fixed'}
    assert len(cohort)==1440
    cohorts[v]=cohort
def measures(r):
    dep=int(r['departed'])
    priority=int(r['over1_run'])*(1-int(r['terminal3']))
    return dict(departures=dep,priority=priority,early_only=dep*int(r['terminal3']),
        behind=int(r['departed_behind']),ahead=int(r['departed_ahead']),both=int(r['departed_behind'])*int(r['departed_ahead']),
        final=int(r['terminal3']),hold=int(r['hold']),lost_ms=float(r['outside_after_ms']),missing=int(r['unavailable_after']),
        over1=int(r['over1_run']),over5=int(r['over5_run']),arrived=int(r['arrived']),eligible=int(r['eligible_after']))
groups={'all':list(cohorts['dev7'])}
for metric in ['departures','priority']:
    groups[metric]=[k for k,r in cohorts['dev7'].items() if measures(r)[metric]]
assert len(groups['departures'])==94 and len(groups['priority'])==26
summary=[]
for name,group in groups.items():
    for v in versions:
        stats=[measures(cohorts[v][k]) for k in group]
        summary.append(dict(cohort=name,version=v,n=len(group),sources=len(set(k[0]for k in group)),movements=len(set(k[:2]for k in group)),
                            **{f:round(sum(s[f] for s in stats),4) for f in stats[0]}))
write(out,'persistence.csv',summary)
records=[]
for k,row in cohorts['dev7'].items():
    if not any(int(c[k]['departed']) for c in cohorts.values()):continue
    z={x:row[x]for x in ['id','mode','family','path','amount']}
    for v,c in cohorts.items():
        z.update({v+'_'+i:t for i,t in measures(c[k]).items()})
    records.append(z)
write(out,'ledger.csv',records)
