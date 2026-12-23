"""Post-selection stress check on the recordings responsible for the headline reductions.

Render both signs and a stationary reference at the same gain. Keep dev14
dry controls and their clock fixed. No threshold selection uses these rows.
"""
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import os,sys,tempfile,io,subprocess,hashlib
import numpy as np
from audit import settle as p,read,write,rate
p.c.END=p.END
out=Path(sys.argv[1])
audio=Path(os.environ['AUDIO'])
roster={r['id']:r for r in p.sources(audio)}
cat={r['id']:r for r in read(audio/'catalog.csv')}
problems=defaultdict(set)
for r in read(out/'changed-trials.csv'):
    if r['unresolved14']=='1' and r['unresolved15']=='0':problems[r['id']].add(r['path'])
assert sum(len(q) for q in problems.values())==4
manifest={z['arm']+z['id']+z['path']+z['mode']:z for z in read(out/'streams.csv')if z['v']=='15'}
def one(arg):
    name,offset=arg
    cfg=roster[name]
    assert float(cat[name]['available_ms'])/1000>p.END*2**((cfg['off']+offset+abs(cfg['amount']))/1200)
    sr=cfg['rate']
    scenes=[]
    for sign in (1,-1):
        row=dict(cfg,off=cfg['off']+offset,amount=sign*abs(cfg['amount']))
        for path,pcm,nom,t,warp,target,gain,lead,_,_ in p.prepare(audio,cat[name],row):
            if path=='dry' and sign==1:scenes.append((path,0,pcm,nom,t,warp,target,lead))
            if path in problems[name]:scenes.append((path,row['amount'],pcm,nom,t,warp,target,lead))
    records=[]
    for amp in (1.,.8,.5):
        for mode in p.MODES:
            for path,shift,pcm,nom,t,warp,target,lead in scenes:
                raw=(pcm*amp).astype('<f4').tobytes()
                item=dict(id=name,path=path,mode=mode,shift=shift,offset=offset,gain=amp,rate=sr,ref=cfg['ref'],pcm=hashlib.sha256(raw).hexdigest())
                for v in ('14','15'):
                    rawout=subprocess.check_output([exe[v],str(sr),str(cfg['ref']),mode,'mic'],input=raw)
                    tr=np.loadtxt(io.BytesIO(rawout),delimiter=',')
                    item['stream'+v]=hashlib.sha256(rawout).hexdigest()
                    if v=='14':base=tr
                    else:
                        np.testing.assert_array_equal(np.delete(base,2,axis=1),np.delete(tr,2,axis=1))
                        if offset==0 and amp==1:
                            arm='primary'if not shift or shift==cfg['amount']else'mirror'
                            assert item['stream15']==manifest[arm+name+path+mode]['stream']
                    ts=tr[:,0]/sr-lead
                    y=p.rec.as_cents(tr,nom)
                    if path=='dry' and v=='14':guide=ts.copy(),y.copy()
                    movement=np.interp(ts,t,target)
                    ref=p.c.near_at(*guide,np.interp(ts,t,warp))
                    stop=p.CURVES[path][0][-1]if shift else .49
                    vals=rate(ts,stop,movement,y,ref,cfg['drift'],shift or 4.)[0]
                    for k in ('valid','arrived','eligible_after','departed','terminal3','over1_run','over5_run','absolute_c'):
                        item[k+v]=vals[k]
                    item['unresolved'+v]=int(vals['over1_run'] and not vals['terminal3'])
                idx=(tr[:,2]!=base[:,2])
                item['edits']=sum(idx)
                records.append(item)
    return records
with tempfile.TemporaryDirectory()as d:
    exe={}
    for v in ['14','15']:
        a=Path(d)/v
        a.mkdir()
        exe[v]=p.c.driver(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),a)
    rows=[]
    with ThreadPoolExecutor(int(os.getenv('JOBS','1')))as pool:
        for part in pool.map(one,[(k,s)for k in sorted(problems)for s in [0,-63,-23,19,31]]):
            rows+=part
            print(len(rows),flush=True)
write(out,'gain-pitch.csv',rows)
groups=defaultdict(list)
for r in rows:
    scope='dry' if r['shift']==0 else 'original' if r['offset']==0 and r['gain']==1 else 'shifted'
    for col,value in [('set','all'),('id',r['id']),('sign',np.sign(r['shift'])),('offset',r['offset']),('gain',r['gain'])]:
        groups[scope,col,value].append(r)
report=[]
for (scope,col,value),g in groups.items():
    line=dict(scope=scope,axis=col,label=value,n=len(g),changed=sum(r['edits']>0 for r in g),edits=sum(r['edits']for r in g))
    for k in ('valid','arrived','eligible_after','departed','over1_run','unresolved','over5_run','terminal3','absolute_c'):
        a,b=([r[k+v]for r in g]for v in ('14','15'))
        line[k+'14']=sum(a);line[k+'15']=sum(b)
        line[k+'_lower']=sum(x>y for x,y in zip(a,b))
        line[k+'_higher']=sum(x<y for x,y in zip(a,b))
    report.append(line)
write(out,'gain-pitch-summary.csv',report)
