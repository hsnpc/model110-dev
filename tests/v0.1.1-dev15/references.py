"""Separate control-relative settling from live controls and independent source estimates."""
from pathlib import Path
from collections import defaultdict
import numpy as np
import sys,os
from audit import settle as p, key, rate, read, write, ROOT
out=Path(sys.argv[1])
versions=('13','14','15')
refdata=dict(np.load(ROOT/'validation/v018/motion/v017/controls.npz'))
pairs=read(out/'paired.csv')
groups=defaultdict(list)
for z in pairs:groups[z['arm'],z['id']].append(z)
rows=[]
for arm in ('primary','mirror'):
    bases=[Path(os.environ[arm.upper()+v])for v in versions]
    paths=[r/'traces'if arm=='primary'else r for r in bases]
    meta={key(z):z for z in read((bases[0]/'long'if arm=='primary'else bases[0])/'inputs.csv')}
    for (a,name),blocks in groups.items():
        if a!=arm:continue
        bank=[]
        for path in paths:
            with np.load(path/(name+'.npz')) as f:bank.append(dict(f))
        for r in blocks:
            _,path,mode=key(r)
            m=meta[key(r)]
            nom=float(m['nominal'])
            offset=float(m['drift'])
            delta=float(r['amount'])
            t,clock,move,_,estimate=bank[1][path]
            stop=p.CURVES[path][0][-1]
            window=(t>=stop+.1)&(t<=stop+.6)
            final=np.flatnonzero(window)[-3:]
            note=('fixed' if path=='through' else 'dry')+'_'+mode
            historical=p.c.near_at(t,refdata[name+'_'+note],clock)
            shared=p.c.near_at(t,p.rec.as_cents(bank[1][note],nom),clock)
            outputs=[p.rec.as_cents(pack[path+'_'+mode],nom) for pack in bank]
            cohort=('unresolved' if int(r['unresolved14']) else 'other_loss' if int(r['departed14']) else 'other')
            for tag,guide in [('historical',historical),('untreated14',shared),('spectral',estimate)]:
                support=window&(abs(guide-offset)<=50)
                common=support.copy()
                for y in outputs:common&=abs(y-move-offset)<=50
                row=dict(arm=a,id=name,path=path,mode=mode,amount=delta,family=r['family'],split=r['split'],reference=tag,
                         cohort=cohort,eligible14=r['eligible_after14'],scheduled=window.sum(),guide=support.sum(),
                         common=common.sum(),guide_final=int(support[final].all()),common_final=int(common[final].all()))
                for v,y in zip(versions,outputs):
                    z,_,_=rate(t,stop,move,y,guide,offset,delta)
                    if tag=='historical':
                        for k in ('departed','arrived','terminal3','eligible_after','over1_run','over5_run'):
                            assert int(r[k+v])==z[k]
                    for k in ('arrived','eligible_after','departed','over1_run','terminal3','valid'):
                        row[k+v]=z[k]
                    err=np.abs(y-guide-move)
                    e=err[common]
                    row['threshold_return'+v]=int(common[final].all()and (err[final]<=1).all())
                    row['absolute'+v]=e.sum()
                    row['above1'+v]=sum(e>1)
                    row['unresolved'+v]=int(z['over1_run'] and not z['terminal3'])
                    if v=='14':before=e
                    if v=='15':
                        row['worse']=sum(e-before>1e-6)
                        row['better']=sum(e-before< -1e-6)
                rows.append(row)
assert len(rows)==8640
write(out,'control-check.csv',rows)
summary=[]
original={(z["arm"],key(z)):z for z in pairs}
for tag in ('historical','untreated14','spectral'):
    for scope in ('all','primary','mirror','unresolved','avoided','recovered','reserved'):
        items=[]
        for r in rows:
            if r['reference']!=tag:continue
            if scope not in ('all',r['arm'],r['cohort'],r['split']):
                if scope not in ('avoided','recovered'):continue
                k='departed' if scope=='avoided' else 'unresolved'
                if not (original[(r['arm'],key(r))][k+'14']=='1' and original[(r['arm'],key(r))][k+'15']=='0'):continue
            items.append(r)
        for v in versions:
            line=dict(reference=tag,scope=scope,version=v,n=len(items))
            for k in ('scheduled','guide','common','guide_final','common_final','better','worse'):line[k]=sum(int(r[k])for r in items)
            for k in ('arrived','eligible_after','departed','over1_run','unresolved','terminal3','valid','above1','threshold_return'):line[k]=sum(int(r[k+v])for r in items)
            line['common_mae']=sum(r['absolute'+v]for r in items)/line['common'] if line['common'] else ''
            summary.append(line)
write(out,'control-summary.csv',summary)
