"""Re-test changed real recordings across starts and signed turns.
The fixed control uses the same clock and padding in every comparison.
"""
import numpy as np
from pathlib import Path
import os, io, sys, subprocess, hashlib
from concurrent.futures import ThreadPoolExecutor
from audit import read, write, settle as p, rate, key, ROOT
bank,work,out=map(Path,sys.argv[1:])
work.mkdir(exist_ok=True,parents=True)
out.mkdir(exist_ok=True,parents=True)
arms=['10','11','12']
roster={z['id']:z for z in p.sources(bank)}
catalog={z['id']:z for z in read(bank/'catalog.csv')}
old=ROOT/'validation/v0.1.1-dev11/real'
base={key(r):r for r in read(old/'streams.csv')}
current=read(out/'streams.csv')
selected={r['id'] for r in current if base[key(r)]['dev11']!=r['dev12'] and r['family']!='Generated'}
# Add other horns and retain all three affected families/sources if present.
others={i for i,r in roster.items() if r['instrument']=='Horn'} - selected
assert len(selected)>0
dr={}
sha=lambda b:hashlib.sha256(b).hexdigest()
for a in arms:
    folder=work/a
    folder.mkdir(exist_ok=True)
    dr[a]=p.c.driver(Path(os.environ['APP'+a]),Path(os.environ['CORE'+a]),folder)
p.c.END=p.END

def run(task):
    name,pad,step=task
    row=dict(roster[name],pad_index=pad,amount=step)
    sr=row['rate']
    results=[]
    ref={}
    for path,pcm,nom,t,warp,target,gain,lead,rt,rc in p.prepare(bank,catalog[name],row):
        # Recompute the same control for each direction to keep jobs independent.
        if path not in ('dry','fixed','slow','pause','quick','through','reverse'):continue
        for mode in p.MODES:
            ident=dict(id=name,family=row['family'],instrument=row['instrument'],pad=pad,
                    amount=step,sign='original' if step==roster[name]['amount'] else 'opposite',
                    original_pad=int(pad==roster[name]['pad_index']),focus=int(name in selected),
                    path=path,mode=mode,pcm=sha(pcm.tobytes()))
            before=None
            ctrl='fixed' if path=='through' else 'dry'
            for a in arms:
                b=subprocess.check_output([dr[a],str(sr),str(row['ref']),mode,'mic'],input=pcm.tobytes())
                x=np.loadtxt(io.BytesIO(b),delimiter=',')
                if before is None:before=x
                np.testing.assert_array_equal(np.delete(before,2,axis=1),np.delete(x,2,axis=1))
                if ident['original_pad'] and ident['sign']=='original':
                    address=(name,path,mode)
                    expected=(base if a=='11' else baseline[a])[address]['dev'+a]
                    assert sha(b)==expected
                if path in ('dry','fixed'):
                    if a=='11':ref[path,mode]=p.rec.as_cents(x,nom)
                    continue
                ts=x[:,0]/sr-lead
                tm=np.interp(ts,t,warp)
                guide=p.c.near_at(ts,ref[ctrl,mode],tm)
                move=np.interp(ts,t,target)
                spec=p.rec.interpolate(rt,rc,tm)
                stop=p.CURVES[path][0][-1]
                y=p.rec.as_cents(x,nom)
                ident['stream'+a]=sha(b)
                for tag,c in [('paired',guide),('spec',spec)]:
                    q,_,_=rate(ts,stop,move,y,c,row['drift'],step)
                    for k in ('arrived','eligible_after','departed','terminal3','over1_run','over5_run','hold','valid','absolute_c'):
                        ident[tag+'_'+k+'_'+a]=q[k]
            if path not in ('dry','fixed'):results.append(ident)
    return results

baseline={'12':{key(r):r for r in current},'10':{key(r):r for r in read(ROOT/'validation/v0.1.1-dev10/real/streams.csv')}}
jobs=[(i,j,s*roster[i]['amount'])for i in sorted(selected|others) for j in range(9)for s in (1,-1)]
records=[]
with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
    for i,rs in enumerate(pool.map(run,jobs)):
        records.extend(rs)
        if (i+1)%9==0: print(i+1,len(jobs),rs[0]['id'],len(records),flush=True)
write(out,'alignment.csv',records)
summary=[]
for scope in ('all','focus','other_horns',*sorted(selected|others)):
    for sign in ('original','opposite','both'):
        group=[r for r in records if (scope in ('all',r['id']) or scope==('focus' if r['focus'] else 'other_horns')) and sign in ('both',r['sign'])]
        for tag in ('paired','spec'):
            for a in arms:
                row=dict(scope=scope,sign=sign,guide=tag,arm=a,n=len(group),
                    edited=sum(r['stream'+a]!=r['stream11'] for r in group))
                for k in ('arrived','eligible_after','departed','terminal3','over1_run','over5_run','hold','valid','absolute_c'):
                    k0=tag+'_'+k+'_'
                    row[k]=sum(r[k0+a] for r in group)
                    if k=='departed':
                        row['prevented']=sum(r[k0+a]<r[k0+'11'] and r[tag+'_eligible_after_'+a] for r in group)
                        row['new']=sum(r[k0+a]>r[k0+'11'] for r in group)
                summary.append(row)
write(out,'alignment-summary.csv',summary)
