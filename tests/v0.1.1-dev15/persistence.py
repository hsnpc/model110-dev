"""Compare historical and fixed-clock losses, arrivals, source groups, and nine alignments."""
import sys,os,itertools
from collections import defaultdict
from pathlib import Path
import numpy as np
from audit import read,write,settle as p,ROOT,key
out=Path(sys.argv[1])
vers=('13','14','15')
scores=read(out/'scores.csv')
refs=dict(np.load(ROOT/'validation/v018/motion/v017/controls.npz'))
def longest(mask):
    edges=np.flatnonzero(np.diff(np.r_[False,mask,False].astype(np.int8)))
    return int((edges[1::2]-edges[::2]).max(initial=0))
byarm={}
after=[];changes=[];impact=[];groups=[];sens=[];sources=[]
for arm in ('primary','mirror'):
    by={v:{key(x):x for x in scores if x['arm']==arm and x['v']==v and x['family']!='Generated'}for v in vers}
    byarm[arm]=by
    assert all(len(q)==1440 for q in by.values())
    panels=[Path(os.environ[arm.upper()+v])for v in vers]
    manifest={key(r):r for r in read((panels[-1]/'long' if arm=='primary'else panels[-1])/'inputs.csv')}
    cases=[]
    for name in sorted(set(t[0]for t in by['14'])):
        data=[]
        for base in panels:
            with np.load((base/'traces' if arm=='primary'else base)/(name+'.npz'))as f:data.append(dict(f))
        for k,r in by['14'].items():
            if k[0]!=name:continue
            _,path,mode=k
            m=manifest[k]
            line=dict(arm=arm,id=name,family=r['family'],split=r['split'],amount=r['amount'],mode=mode,path=path,band=m['band'],rate=m['rate'])
            for field in 'arrived arrival_ms eligible_after departed over1_run unresolved over5_run terminal3 end hold valid last_over1 fixed_loss absolute_c peak_after t1 t2 t3'.split():
                for v in vers:line[field+v]=by[v][k][field]
            changes.append(line)
            if r['eligible_after']!='1':continue
            t,clock,move,gain,src=data[1][path]
            stop=p.CURVES[path][0][-1]
            start=float(r['arrival_ms'])
            window=((t-stop)*1000>start+.00001)&(t<=stop+.6)
            drift=float(m['drift']);tol=min(1,abs(float(m['amount']))/4)
            ref=p.c.near_at(t,refs[name+'_'+('fixed' if path=='through'else'dry')+'_'+mode],clock)
            z=dict(arm=arm,id=name,family=r['family'],mode=mode,path=path,start_ms=start,tolerance=tol)
            masks=[]
            for v,pack in zip(vers,data,strict=True):
                y=p.rec.as_cents(pack[path+'_'+mode],float(m['nominal']))
                valid=window&(abs(y-move-drift)<=50)&(abs(ref-drift)<=50)
                err=abs(y-ref-move)
                masks.append(valid)
                z['pairs'+v]=sum(valid)
                for title,limit in [('strict',tol),('half',.5),('one',1.),('two',2.),('five',5.)]:
                    z[title+v]=longest(valid&(err>limit))
                assert int(z['strict'+v]>=3)==int(by[v][k]['fixed_loss'])
                z['after_abs'+v]=sum(err[valid])
                z['after_out'+v]=sum(valid&(err>tol))
                z['outside_ms'+v]=z['after_out'+v]*1000*np.median(np.diff(t))
                z['peak'+v]=max(err[valid])
            for mask in masks[1:]:np.testing.assert_array_equal(masks[0],mask)
            z['support']=longest(masks[0])
            cases.append(z)
    after.extend(cases)
    for title,n in itertools.product(['strict','half','one','two','five'],[2,3,4,5]):
        good=[r for r in cases if r['support']>=n]
        old,base,new=[{key(r)for r in good if r[title+v]>=n}for v in vers]
        sens.append(dict(arm=arm,rule=title,consecutive=n,eligible=len(good),dev13=len(old),dev14=len(base),dev15=len(new),
                        avoided=len(base-new),added=len(new-base),sources14=len({k[0]for k in base}),sources15=len({k[0]for k in new})))
    for f in 'arrived eligible_after departed fixed_loss over1_run over5_run unresolved terminal3 hold hold1'.split():
        a,b,c=[{k for k,r in by[v].items()if int(r[f])}for v in vers]
        impact.append(dict(arm=arm,metric=f,dev13=len(a),dev14=len(b),dev15=len(c),exited=len(b-c),entered=len(c-b),exited_sources=len({k[0]for k in b-c}),entered_sources=len({k[0]for k in c-b})))
    for axis in ('all','id','family','split','mode','path','band','rate','direction','amount'):
        buckets=defaultdict(list)
        for row in changes:
            if row['arm']!=arm:continue
            x='all'if axis=='all'else ('up' if float(row['amount'])>0 else 'down')if axis=='direction'else row[axis]
            buckets[x].append(row)
        for group,bucket in buckets.items():
            for v in vers:
                d=dict(arm=arm,axis=axis,group=group,v=v,n=len(bucket),sources=len(set(x['id'] for x in bucket)))
                for col in 'arrived eligible_after departed over1_run over5_run unresolved terminal3 hold fixed_loss valid absolute_c last_over1'.split():d[col]=sum(float(x[col+v])for x in bucket)
                times=[float(x['arrival_ms'+v])for x in bucket if all(x['arrived'+i]=='1'for i in vers)]
                d.update(matched=len(times),median=np.median(times)if times else '',p90=np.percentile(times,90)if times else '')
                groups.append(d)
    print(arm,len(cases),flush=True)
both=[]
for v in vers:
    arms=[byarm[a][v] for a in ('primary','mirror')]
    keys=set.intersection(*[{k for k,r in data.items() if int(r['eligible_after'])}for data in arms])
    orig=set.intersection(*[{k for k,r in data['14'].items() if int(r['eligible_after'])}for data in byarm.values()])
    for clock,eligible in [('own',keys),('dev14',orig)]:
        for f in ('departed','fixed_loss','unresolved','over1_run','terminal3','hold'):
            aa,bb=[{k for k in eligible if int(x[k][f])}for x in arms]
            both.append(dict(v=v,clock=clock,metric=f,eligible=len(eligible),either=len(aa|bb),both=len(aa&bb),primary_only=len(aa-bb),mirror_only=len(bb-aa)))
for tag,rows in [('after',after),('paired',changes),('sensitivity',sens),('transitions',impact),('groups',groups),('overlap',both)]:
    write(out,tag+'.csv',rows)
