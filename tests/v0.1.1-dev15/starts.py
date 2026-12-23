"""Reproduce nine sample alignments of both arms with fixed dev13 dry controls."""
import io,os,sys,subprocess,tempfile,hashlib
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from audit import read,write,settle as p,rate
p.c.END=p.END
base,out=map(Path,sys.argv[1:])
audio=Path(os.environ['AUDIO'])
records={r['id']:r for r in read(audio/'catalog.csv')}
roster={r['id']:r for r in p.sources(audio)}
tasks=defaultdict(dict)
for r in read(base/'origins.csv'):
    tasks[r['arm'],r['id']][r['path'],r['mode'],int(r['pad'])]=r
sha=lambda b:hashlib.sha256(b).hexdigest()
def render(key):
    arm,name=key
    job=tasks[key]
    row=dict(roster[name],pad_index=0)
    if arm=='mirror':row['amount']*=-1
    sr=row['rate']
    cmds={(k,m)for k,m,_ in job}
    controls={('fixed' if path=='through'else 'dry',m) for path,m in cmds}
    pack={y[0]:y[1:] for y in p.prepare(audio,records[name],row)}
    rows=[]
    for pad in range(9):
        add=round(pad*{44100:1050,48000:1144}[sr]/9)
        guide={}
        for path,mode in sorted(controls)+sorted(cmds):
            pcm,nom,t,warp,target,gain,lead,_,_=pack[path]
            payload=np.pad(pcm,(add,0)).tobytes()
            def run(v):
                raw=subprocess.check_output([drivers[v],str(sr),str(row['ref']),mode,'mic'],input=payload)
                return np.loadtxt(io.BytesIO(raw),delimiter=','),sha(raw)
            if (path,mode) in controls:
                z,stamp=run('13')
                guide[path,mode]=p.rec.as_cents(z,nom),stamp
                continue
            h=job[path,mode,pad]
            assert sha(payload)==h['pcm']
            anchor,stamp=guide['fixed'if path=='through'else'dry',mode]
            x,stream=run('15')
            result=dict(arm=arm,id=name,path=path,mode=mode,pad=pad,pcm=h['pcm'],guide15=stamp,stream15=stream)
            ts=x[:,0]/sr-(lead+add/sr)
            ref=p.c.near_at(ts,anchor,np.interp(ts,t,warp))
            move=np.interp(ts,t,target)
            stop=p.CURVES[path][0][-1]
            def score(x):
                y=p.rec.as_cents(x,nom)
                return rate(ts,stop,move,y,ref,row['drift'],row['amount'])[0]
            q=score(x)
            if stream!=h['stream14']:
                old,s=run('14')
                assert s==h['stream14']
                np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(old,2,axis=1))
                oldq=score(old)
            else:oldq=q
            for col in 'arrived eligible_after departed over1_run over5_run terminal3 hold valid arrival_ms'.split():
                if col!='arrival_ms':assert int(h[col+'14'])==int(oldq[col]),(key,path,mode,pad,col,h[col+'14'],oldq[col])
                result[col+'15']=q[col]
            result['unresolved15']=int(q['over1_run'] and not q['terminal3'])
            rows.append(result)
    return rows
with tempfile.TemporaryDirectory() as tmp:
    drivers={}
    for v in ('13','14','15'):
        sub=Path(tmp)/v;sub.mkdir()
        drivers[v]=p.c.driver(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),sub)
    rows=[]
    with ThreadPoolExecutor(int(os.environ.get('JOBS','1')))as pool:
        for i,block in enumerate(pool.map(render,sorted(tasks))):
            rows+=block
            print(i+1,len(tasks),len(rows),flush=True)
    assert len(rows)==2268
    write(out,'start-replay.csv',rows)
