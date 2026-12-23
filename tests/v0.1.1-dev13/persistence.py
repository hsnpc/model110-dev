"""Freeze arrival, vary the rule, group by source and audit all offset trials."""
from pathlib import Path
from collections import Counter
from audit import read,write,settle as p,ROOT,key
import sys,numpy as np
out,*panels=map(Path,sys.argv[1:])
vers=('11','12','13')
scores=read(out/'scores.csv')
by={v:{key(x):x for x in scores if x['v']==v and x['family']!='Generated'}for v in vers}
assert all(len(q)==1440 for q in by.values())
refs=np.load(ROOT/'validation/v018/motion/v017/controls.npz')
manifest={key(r):r for r in read(panels[-1]/'long/inputs.csv')}
def longest(mask):
    edges=np.flatnonzero(np.diff(np.r_[False,mask,False].astype(np.int8)))
    return int((edges[1::2]-edges[::2]).max(initial=0))
cases=[]
for name in sorted(set(t[0]for t in by['12'])):
    data=[]
    for arm in panels:
        with np.load(arm/'traces'/(name+'.npz'))as f:data.append(dict(f))
    for k,r in by['12'].items():
        if k[0]!=name or r['eligible_after']!='1':continue
        _,path,mode=k
        t,clock,move,gain,src=data[1][path]
        stop=p.CURVES[path][0][-1]
        start=float(r['arrival_ms'])
        after=((t-stop)*1000>start+.00001)&(t<=stop+.6)
        m=manifest[k];drift=float(m['drift']);tol=min(1,abs(float(m['amount']))/4)
        ref=p.c.near_at(t,refs[name+'_'+('fixed' if path=='through'else'dry')+'_'+mode],clock)
        z=dict(id=name,family=r['family'],mode=mode,path=path,start_ms=start,tolerance=tol)
        masks=[]
        for v,arm in zip(vers,data,strict=True):
            y=p.rec.as_cents(arm[path+'_'+mode],float(m['nominal']))
            valid=after&(abs(y-move-drift)<=50)&(abs(ref-drift)<=50)
            err=abs(y-ref-move)
            masks.append(valid)
            z['pairs'+v]=sum(valid)
            for title,limit in [('strict',tol),('half',.5),('one',1.),('two',2.),('five',5.)]:
                z[title+v]=longest(valid&(err>limit))
            assert int(z['strict'+v]>=3)==int(by[v][k]['fixed_loss'])
            z['after_abs'+v]=sum(err[valid])
            z['after_out'+v]=sum(valid&(err>tol))
        for mask in masks[1:]:np.testing.assert_array_equal(masks[0],mask)
        z['support']=longest(masks[0])
        cases.append(z)
assert len(cases)==811
write(out,'after.csv',cases)
rows=[]
for title in ['strict','half','one','two','five']:
    for n in [2,3,4,5]:
        good=[r for r in cases if r['support']>=n]
        old,base,new=[{key(r)for r in good if r[title+v]>=n}for v in vers]
        rows.append(dict(rule=title,consecutive=n,eligible=len(good),dev11=len(old),dev12=len(base),dev13=len(new),
                         avoided=len(base-new),added=len(new-base),sources12=len({k[0]for k in base}),sources13=len({k[0]for k in new})))
write(out,'sensitivity.csv',rows)
for v in vers:
    matched=[r for r in by[v].values()if r['departed']=='1']
    print(v,'departures',len(matched),len(set(r['id'] for r in matched)),'sources')
    print('errors',sum(r['after_abs'+v]for r in cases),sum(r['pairs'+v]for r in cases),'out',sum(r['after_out'+v]for r in cases))
remaining=[r for r in by['13'].values()if r['departed']=='1']
write(out,'remaining.csv',remaining)
counts=[]
for name in sorted(set(x[0]for x in by['12'])):
    line=dict(id=name)
    for v in vers:
        rr=[q for k,q in by[v].items()if k[0]==name]
        line['family']=rr[0]['family']
        for tag in ['eligible_after','departed','over1_run','unresolved','over5_run','terminal3','hold','wrong_way']:
            line[tag+v]=sum(int(q[tag]) for q in rr)
    counts.append(line)
write(out,'sources.csv',counts)
mats=[read(ROOT/('validation/v0.1.1-dev'+v+'/real/offsets.csv'))for v in vers[:2]]+[read(out/'offsets.csv')]
paired=[]
for group in zip(*mats,strict=True):
    assert len({(key(r),r['pad'],r['pcm']) for r in group})==1
    z=dict(zip(('id','path','mode'),key(group[0])))
    z.update(pad=group[0]['pad'],pcm=group[0]['pcm'])
    for v,r in zip(vers,group):
        for tag in ['arrived','eligible_after','departed','terminal3','over1_run','over5_run','hold']:
            z[tag+v]=int(r['paired_'+tag])
        z['unresolved'+v]=int(z['over1_run'+v] and not z['terminal3'+v])
    paired.append(z)
write(out,'nine-starts.csv',paired)
groups=[]
for tag in ['arrived','eligible_after','departed','terminal3','over1_run','unresolved','over5_run','hold']:
    a,b,c=[{i for i,r in enumerate(paired)if r[tag+v]}for v in vers]
    groups.append(dict(metric=tag,dev11=len(a),dev12=len(b),dev13=len(c),exited=len(b-c),entered=len(c-b)))
write(out,'nine-summary.csv',groups)
