"""Repeat signed one-cent movements from nine origins and compare opposite shifts and common drift."""
from pathlib import Path
from audit import settle as p,read,rate,write,ROOT
import numpy as np, io, os, sys, subprocess, hashlib
from concurrent.futures import ThreadPoolExecutor
a,app,lib,d,o=map(Path,sys.argv[1:])
o.mkdir(exist_ok=True,parents=True)
d.mkdir(exist_ok=True,parents=True)
probe=p.c.driver(app,lib,d)
p.c.END=p.END
prior=ROOT/'validation/v0.1.1-dev12/real'
r=next(r for r in p.sources(a)if r['id']=='orch_fhornmute_051_v1_399809')
c=next(x for x in read(a/'catalog.csv')if x['id']==r['id'])
inputs={(int(x['pad']),x['mode'],x['path'],float(x['amount'])):x for x in read(prior/'alignment.csv')if x['id']==r['id']}
pairs={(int(x['pad']),x['mode'],x['path'],round(float(x['ms']),4)):x for x in read(ROOT/'validation/v0.1.1-dev13/real/horn.csv')}
def replay(pad):
    series={};rows=[]
    for turn in (1,-1):
        for path,pcm,nom,t,warp,target,gain,lead,rt,rc in p.prepare(a,c,dict(r,pad_index=pad,amount=turn)):
            if path in ('dry','fixed'):continue
            for mode in p.MODES:
                check=inputs[pad,mode,path,turn]
                assert hashlib.sha256(pcm.tobytes()).hexdigest()==check['pcm']
                raw=subprocess.check_output([probe,str(r['rate']),str(r['ref']),mode,'mic'],input=pcm.tobytes())
                tr=np.loadtxt(io.BytesIO(raw),delimiter=',')
                times=tr[:,0]/r['rate']-lead-p.CURVES[path][0][-1]
                y=p.rec.as_cents(tr,nom)
                if turn==1:
                    series[path,mode]=y
                    continue
                for j in np.flatnonzero((times>=.1)&(times<=.6)):
                    src=pairs[pad,mode,path,round(1000*times[j],4)]
                    rows.append(dict(**src,dev14=(series[path,mode][j]-y[j])*.5))
    return rows
with ThreadPoolExecutor(int(os.getenv('JOBS',2)))as pool:rows=[r for z in pool.map(replay,range(9))for r in z]
assert len(rows)==len(pairs)==2835
summary=[]
for axis in ['all',*range(9)]:
    b=[r for r in rows if axis=='all' or int(r['pad'])==axis]
    for v in ['dev12','dev13','dev14']:
        arr=np.array([float(x[v])for x in b]);assert np.isfinite(arr).all()
        summary.append(dict(pad=axis,version=v,n=len(arr),opposite=sum(arr<0),mae=np.mean(abs(arr-1))))
write(o,'horn.csv',rows)
write(o,'horn-summary.csv',summary)
print(summary[:3])
