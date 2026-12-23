"""Counterfactual display estimates on the dev10 observers. No future data or guide enters a proposal."""
import sys, csv, gzip
from collections import defaultdict
from pathlib import Path
import numpy as np
from audit import key, read, write, rate
base,out=map(Path,sys.argv[1:])
frames=defaultdict(list)
with gzip.open(base/'real/observer.csv.gz','rt') as f:
    for r in csv.DictReader(f):frames[key(r)].append(r)
assert len(frames)==120
meta={key(r):r for r in csv.DictReader(gzip.open(base/'build/panel-inputs.csv.gz','rt'))}
orig={key(r):r for r in read(base/'real/cases.csv') if r['guide']=='fixed' and r['version']=='dev10'}
records=[]
for k,seq in frames.items():
    ref=orig[k]
    step=float(ref['amount'])
    drift=float(meta[k]['drift'])
    col=lambda f:np.array([float(r[f] or 'nan') for r in seq])
    t=col('ms')*.001
    # The programmed step is complete throughout the scoring interval.
    guide=col('guide')-step
    y0=col('public')
    motion=t*0+step
    safe=(col('null')==0)&(col('onset')==0)&(col('chase')==0)&(col('landing')==0)&(col('hard')==0)&(col('support')==1)
    candidates={'original':y0}
    def variants(label,est):
        ok=safe&np.isfinite(est)&(abs(est-y0)<=8)
        for w in (.25,.5):
            candidates[label+str(int(w*100))]=y0+np.where(ok,w*(est-y0),0)
    variants('pll',col('pll'))
    variants('preFilter',col('fused'))
    for width in ('1','2','3'):
        def orders(f):return np.array([col(f+'_'+str(i))for i in range(1,9)]).T
        meas=orders('x'+width)+col('prev')[:,None]-orders('stretch')
        good=(orders('d'+width)<2.5)&(orders('m'+width)>2)&np.isfinite(meas)
        estimate=t*np.nan
        for i in np.flatnonzero(good.sum(1)>=3):
            vals=meas[i][good[i]]
            center=np.median(vals)
            if sum(abs(vals-center)<=1.2)>=3:estimate[i]=center
        variants('slope'+width+'_',estimate)
    for tag,y in candidates.items():
        q,a,j=rate(t,0,motion,y,guide,drift,step)
        if tag=='original':
            for f in ('arrived','departed','terminal3','hold','over1_run','over5_run','valid'):
                assert int(ref[f])==q[f],(k,f,ref[f],q[f])
        rec=dict(id=k[0],path=k[1],mode=k[2],variant=tag,edits=sum((abs(y-y0)>1e-6)&(t>=.1)&(t<=.6)),
                 arrivals_lost=int(ref['arrived'])-q['arrived'],avoided=int(int(ref['departed']) and q['eligible_after'] and not q['departed']),
                 introduced=int(not int(ref['departed']) and q['departed']),terminal_lost=int(int(ref['terminal3']) and not q['terminal3']))
        for f in ('arrived','eligible_after','departed','terminal3','hold','over1_run','over5_run','absolute_c'):rec[f]=q[f]
        records.append(rec)
summary=[]
for name in candidates:
    group=[r for r in records if r['variant']==name]
    row=dict(variant=name,n=len(group))
    for f in list(group[0])[4:]:row[f]=round(sum(r[f] for r in group),5)
    summary.append(row)
    print(*row.values())
write(out,'alternatives.csv',summary)
write(out,'alternative-cases.csv',records)
