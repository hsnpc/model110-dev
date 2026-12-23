"""Repeat every reflected dev13 departure at nine starts with common dev13 dry/fixed controls."""
from pathlib import Path
import os,sys,io,hashlib,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from audit import settle as p, key, rate, read, write
from collections import defaultdict
out=Path(sys.argv[1])
base=Path(sys.argv[2])
audio=Path(os.environ['AUDIO'])
versions=['12','13','14']
p.c.END=p.END
records={r['id']:r for r in read(audio/'catalog.csv')}
roster={r['id']:r for r in p.sources(audio)}
runs=defaultdict(set)
for r in read(base/'remaining.csv'):
    if r['family']!='Generated' and r['arm']=='mirror':runs[r['id']].add((r['path'],r['mode']))
assert len(runs)==38 and sum(map(len,runs.values()))==178
manifests={v:{key(r):r for r in read(Path(os.environ['MIRROR'+v])/'inputs.csv')} for v in versions}
def render(name):
    results=[]
    controls={('fixed' if k=='through' else 'dry',m) for k,m in runs[name]}
    for pad in range(9):
        row=dict(roster[name],pad_index=pad,amount=-roster[name]['amount'])
        guides={}
        for path,pcm,nom,t,warp,target,gain,lead,rt,rc in p.prepare(audio,records[name],row):
            for mode in p.MODES:
                test=(path,mode)
                if test not in controls and test not in runs[name]:continue
                payload=pcm.tobytes()
                digest=hashlib.sha256(payload).hexdigest()
                main=int(pad==roster[name]['pad_index'])
                result=dict(id=name,path=path,mode=mode,amount=row['amount'],pad=pad,orig=main,pcm=digest)
                for v in (['13'] if test in controls else ['13','12','14']):
                    blob=subprocess.check_output([exe[v],str(row['rate']),str(row['ref']),mode,'mic'],input=payload)
                    stream=hashlib.sha256(blob).hexdigest()
                    if main:
                        m=manifests[v][name,path,mode]
                        assert m['pcm_sha256']==digest and m['stream_sha256']==stream
                    x=np.loadtxt(io.BytesIO(blob),delimiter=',')
                    y=p.rec.as_cents(x,nom)
                    if test in controls:
                        guides[test]=y,stream
                        continue
                    if v=='13':ref=x
                    else:np.testing.assert_array_equal(np.delete(ref,2,axis=1),np.delete(x,2,axis=1))
                    ts=x[:,0]/row['rate']-lead
                    tm=np.interp(ts,t,warp)
                    anchor,result['guide']=guides['fixed' if path=='through' else 'dry',mode]
                    guide=p.c.near_at(ts,anchor,tm)
                    movement=np.interp(ts,t,target)
                    stop=p.CURVES[path][0][-1]
                    q,a,j=rate(ts,stop,movement,y,guide,row['drift'],row['amount'])
                    result['stream'+v]=stream
                    for k in ('arrived','eligible_after','departed','over1_run','over5_run','terminal3','hold','valid','arrival_ms'):
                        result[k+v]=q[k]
                    result['unresolved'+v]=int(q['over1_run'] and not q['terminal3'])
                    if v=='13':a13=a
                    mask=(np.arange(len(ts))>a13)&(a13>=0)&(ts>=stop+.1)&(ts<=stop+.6)
                    good=mask&(abs(y-movement-row['drift'])<=50)&(abs(guide-row['drift'])<=50)
                    result['fixed_loss'+v]=int(p.rec.first3(good&(abs(y-(guide+movement))>min(1.,abs(row['amount'])/4)))is not None)
                    result['fixed_support'+v]=int(good.sum())
                if test in runs[name]:results.append(result)
    return results
with tempfile.TemporaryDirectory() as tmp:
    exe={}
    for v in versions:
        sub=Path(tmp)/v
        sub.mkdir()
        exe[v]=p.c.driver(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),sub)
    rows=[]
    with ThreadPoolExecutor(int(os.environ.get('JOBS','2'))) as pool:
        for j,block in enumerate(pool.map(render,sorted(runs)),1):
            rows+=block
            print(j,len(rows),flush=True)
    assert len(rows)==1602 and sum(r['orig']for r in rows)==178
    write(out,'reflected-starts.csv',rows)
    summary=[]
    for k in ('arrived','eligible_after','departed','over1_run','over5_run','terminal3','hold','unresolved','fixed_loss'):
        a,b,c=[{i for i,z in enumerate(rows)if z[k+v]}for v in versions]
        summary.append(dict(metric=k,n=len(rows),dev12=len(a),dev13=len(b),dev14=len(c),exited=len(b-c),entered=len(c-b)))
        print(summary[-1])
    write(out,'reflected-summary.csv',summary)
