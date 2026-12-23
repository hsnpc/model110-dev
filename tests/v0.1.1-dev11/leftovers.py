"""Classify surviving departures without discarding unresolved guide conflicts."""
import sys,os
import numpy as np
from audit import rate, settle, ROOT, orders, value, s
from pathlib import Path
from audit import key,read,write
out=Path(sys.argv[1])
rows={key(r): r for r in read(out/'real/cases.csv') if r['version']=='dev11' and r['family']!='Generated' and r['guide']=='fixed'}
prior={key(r):r for r in read(ROOT/'validation/v0.1.1-dev10/baseline/traces.csv')}
def residual(r,k):
    return float(r['dev11_change'])-float(r[k]) if r[k]!='' else None
cases=[]
panel,bank=map(Path,sys.argv[2:])
meta={key(r):r for r in read(panel/'long/inputs.csv')}
roster={r['id']:r for r in settle.sources(bank)}
cat={r['id']:r for r in read(bank/'catalog.csv')}
controls=np.load(ROOT/'validation/v018/motion/v017/controls.npz')
settle.c.END=settle.END
def current(z,q):
    # A reduced excursion can move the largest residual to another callback.
    name,path,mode=key(z)
    row=roster[name]
    cap=np.load(panel/'traces'/(name+'.npz'))
    t,clock,move,_,src=cap[path]
    stop=settle.CURVES[path][0][-1]
    pcm,nom,_,_,_,_,lead,_,_=next(x[1:] for x in settle.prepare(bank,cat[name],row) if x[0]==path)
    assert s.sha(pcm.tobytes())==meta[key(z)]['pcm_sha256']
    ctrl=('fixed' if path=='through' else 'dry')+'_'+mode
    ref=settle.c.near_at(t,controls[name+'_'+ctrl],clock)
    y=settle.rec.as_cents(cap[path+'_'+mode],nom)
    score,a,j=rate(t,stop,move,y,ref,row['drift'],row['amount'])
    assert score['departed'] and float(q['peak_after'])==score['peak_after']
    est=[orders(pcm,row,nom,lead,t,a-d,j-d)[-1] for d in range(4)]
    change=y[j]-y[a]
    err=abs(change-est[0])
    return dict(z,first_ms=q['arrival_ms'],max_ms=value((t[j]-stop)*1000),peak=q['peak_after'],
        control=value(ref[j]-ref[a]),spectrum=value(src[j]-src[a]),dev11_change=value(change),
        classification='insufficient' if not np.isfinite(err) else 'within_1c' if err<=1 else 'over_5c' if err>5 else 'between_1_and_5c',
        guide=value(est[0]),**{f'guide_lag{i}':value(est[i]) for i in range(1,4)})
for p in read(out/'real/peaks.csv'):
    q=rows[key(p)]
    if not int(q['departed']):continue
    if q['peak_after']!=p['peak'] or q['arrival_ms']!=p['first_ms']:
        p=current(p,q)
    assert key(q)==key(p) and q['peak_after']==p['peak']
    quality='over5' if int(q['over5_run']) else 'over1' if int(q['over1_run']) else 'strict_only'
    tier='persistent' if not int(q['terminal3']) else 'recovered'
    tolerance=min(1,abs(float(p['amount']))*.25)
    errors=[residual(p,k) for k in ('guide','guide_lag1','guide_lag2','guide_lag3')]
    finite=[x for x in errors if x is not None]
    profile='unavailable' if len(finite)<3 else 'inside' if max(map(abs,finite))<=1 else 'outside' if min(finite)>1 or max(finite)<-1 else 'mixed'
    obs=prior.get(key(p),{})
    cases.append(dict(id=p['id'],family=p['family'],path=p['path'],mode=p['mode'],step=p['amount'],
                      tolerance=tolerance,severity=quality,ending=tier,arrival_ms=p['first_ms'],
                      departure_ms=q['departure_ms'],peak_ms=p['max_ms'],peak_abs_c=p['peak'],terminal3=q['terminal3'],
                      fixed_change=p['control'],local_change=p['guide'],spectral_change=p['spectrum'],
                      measured_change=p['dev11_change'],adjudication=p['classification'],supported=len(finite),
                      timing=profile,min_signed=min(finite,default=''),max_signed=max(finite,default=''),
                      base_filtered_loss=obs.get('filtered_lost',''),base_final_adjustment=obs.get('base_touched','')))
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
