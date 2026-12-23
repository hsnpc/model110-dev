"""Collect the two component controls on the mirrored horn and targeted moving pairs."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import csv,hashlib,sys,os,subprocess,importlib.util
import numpy as np
from audit import settle as p,read,write,ROOT
src=Path(__file__).resolve().parent/'safety'
sys.path.insert(0,str(src))
module=importlib.util.spec_from_file_location('safety_turns',src/'turns.py')
t=importlib.util.module_from_spec(module)
module.loader.exec_module(t)
a,work,out=map(Path,sys.argv[1:])
drivers={k:work/k/'probe'for k in ['consensus_only','split_only']}
arms=read(out/'build/isolation.csv')
sha=lambda b:hashlib.sha256(b).hexdigest()
for r in arms:
    assert sha((work/r['arm']/'core.a').read_bytes())==r['archive']
def pair(arm):
    controls=read(ROOT/'validation/v0.1.1-dev11/controls/neighbors.csv')
    q=[(i,r) for i,r in enumerate(controls) if int(r['late_step01_11'])]
    base=next(x for x in t.inputs()if x['shape']=='fixed'and x['index']==14)
    with ThreadPoolExecutor(2)as pool:
        records=list(pool.map(lambda job:t.batch(drivers[arm],arm,'',*job,base),q))
    return [r for block,frames in records for r in block]
group=['dev11','dev12',*drivers]
cases=[read(out/'safety/turns'/(k+'.csv'))for k in group[:2]]+[pair(arm)for arm in drivers]
res=[]
for a0,b,c,d in zip(*cases,strict=True):
    v=[a0,b,c,d]
    assert len({r['pcm']for r in v})==1
    res.append(dict(index=a0['index'],shape=a0['shape'],amount=a0['amount'],pcm=a0['pcm'],**{k:x['sha']for k,x in zip(group,v)}))
write(out/'controls','isolation-turns.csv',res)
name='orch_fhornmute_051_v1_399809'
row=next(x for x in p.sources(a)if x['id']==name)
cat=next(x for x in read(a/'catalog.csv')if x['id']==name)
held={(int(r['pad']),float(r['amount']),r['path'],r['mode']):r for r in read(out/'real/alignment.csv')if r['id']==name}
p.c.END=p.END
def compare(job):
    pad,turn=job
    y=[]
    for path,pcm,*_ in p.prepare(a,cat,dict(row,amount=turn,pad_index=pad)):
        if path in ('dry','fixed'):continue
        for mode in p.MODES:
            ref=held[pad,turn,path,mode]
            data=pcm.tobytes()
            assert ref['pcm']==sha(data)
            r=dict(pad=pad,turn=turn,mode=mode,path=path,pcm=ref['pcm'],dev11=ref['stream11'],dev12=ref['stream12'])
            for arm,exe in drivers.items():r[arm]=sha(subprocess.check_output([exe,str(row['rate']),str(row['ref']),mode,'mic'],input=data))
            y.append(r)
    return y
with ThreadPoolExecutor(2)as pool:
    rr=[r for z in pool.map(compare,[(j,s)for j in range(9)for s in (1,-1)])for r in z]
write(out/'real','isolation-horn.csv',rr)
for q in (res,rr):
    print(len(q),[(base,arm,sum(r[base]!=r[arm] for r in q))for base in group[:2]for arm in drivers])
