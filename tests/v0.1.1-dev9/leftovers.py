"""Classify surviving departures without discarding unresolved guide conflicts."""
import sys
from pathlib import Path
from audit import key,read,write
out=Path(sys.argv[1])
rows={key(r): r for r in read(out/'real/cases.csv') if r['version']=='dev9' and r['family']!='Generated' and r['guide']=='fixed'}
prior={key(r):r for r in read(out/'baseline/paths.csv')}
def residual(r,k):
    return float(r['dev9_change'])-float(r[k]) if r[k]!='' else None
cases=[]
for p in read(out/'real/peaks.csv'):
    q=rows[key(p)]
    if not int(q['departed']):continue
    assert key(q)==key(p) and q['peak_after']==p['peak']
    quality='over5' if int(q['over5_run']) else 'over1' if int(q['over1_run']) else 'strict_only'
    tier='persistent' if not int(q['terminal3']) else 'recovered'
    tolerance=min(1,abs(float(p['amount']))*.25)
    errors=[residual(p,k) for k in ('guide','guide_lag1','guide_lag2','guide_lag3')]
    finite=[x for x in errors if x is not None]
    profile='unavailable' if len(finite)<3 else 'inside' if max(map(abs,finite))<=1 else 'outside' if min(finite)>1 or max(finite)<-1 else 'mixed'
    obs=prior[key(p)]
    cases.append(dict(id=p['id'],family=p['family'],path=p['path'],mode=p['mode'],step=p['amount'],
                      tolerance=tolerance,severity=quality,ending=tier,arrival_ms=p['first_ms'],
                      departure_ms=q['departure_ms'],peak_ms=p['max_ms'],peak_abs_c=p['peak'],terminal3=q['terminal3'],
                      fixed_change=p['control'],local_change=p['guide'],spectral_change=p['spectrum'],
                      measured_change=p['dev9_change'],adjudication=p['classification'],supported=len(finite),
                      timing=profile,min_signed=min(finite,default=''),max_signed=max(finite,default=''),
                      edited_near_dev8=obs['around'],onset_flag_near_dev8=obs['onset']))
write(out/'real','remaining.csv',cases)
summary=[]
for group in ['all','recovered','persistent','priority','severe']:
    block=[r for r in cases if group=='all' or group==r['ending'] or
           (group=='priority' and r['ending']=='persistent' and r['severity']!='strict_only') or
           (group=='severe' and r['severity']=='over5')]
    summary.append(dict(group=group,n=len(block),sources=len({r['id'] for r in block}),
                   movements=len({(r['id'],r['path']) for r in block}),
                   **{tag:sum(r['timing']==tag for r in block) for tag in ('inside','outside','mixed','unavailable')}))
write(out/'real','remaining-summary.csv',summary)
