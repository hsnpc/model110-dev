"""Matched turns, exits and return steps. All axes and windows are independent of the candidate."""
import os, sys, csv, io, subprocess, hashlib, json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from audit import settle as s, read, write
root=Path(__file__).resolve().parents[2]
old=root/'validation/v0.1.1-dev10/response'
a,work,out=map(Path,sys.argv[1:4])
out.mkdir(parents=True,exist_ok=True)
inputs={(x['pcm'],x['mode']):x for x in read(old/'paired-inputs.csv')}
extensions={(x['pcm'],x['mode']):x for x in read(old/'extensions.csv')}
builds=sys.argv[4:]
catalog={r['id']:r for r in read(a/'catalog.csv')}
sha=lambda b:hashlib.sha256(b).hexdigest()
cache=work/'audio'
cache.mkdir(parents=True,exist_ok=True)
def record(row,path,start,pcm,meta,**axes):
    f=cache/(sha(pcm)+'-'+meta['mode']+'.npz')
    np.savez(f,pcm=np.frombuffer(pcm,'<f4'),meta=json.dumps(dict(row=row,path=path,start=start,**meta)),**axes)
def prepare():
    for row in s.sources(a):
        name=row['id']
        if name not in {r['id'] for r in inputs.values()}:continue
        sr=row['rate']
        s.c.END=s.END
        path=next(x['path'] for x in inputs.values() if x['id']==name)
        nom,t,_,synth=s.c.render_source(a,catalog[name],row['off'],440,sr)
        times,levels=s.CURVES[path]
        step=row['amount']
        start=np.interp(t,times,levels)*step
        gain=np.ones_like(t)
        if path=='through':
            m=row['depth']
            gain=1-(2*m/(1+m))*np.cos(np.pi/2*np.clip((t-row['dip'])/.17,-1,1))**2
        for delay in (.26,.38):
            event=times[-1]+delay
            for size in [-abs(step),-2,2,abs(step)]:
                turn=start+size*np.clip((t-event)/.075,0,1)
                pcm,clock=synth(turn,False)
                for lead in range(9):
                    pad=round(lead*{44100:1050,48000:1144}[sr]/9)
                    raw=np.pad((pcm*gain).astype('<f4'),(pad,0)).tobytes()
                    for mode in s.MODES:
                        assert (sha(raw),mode) in inputs
                        record(row,path,s.T0+pad/sr,raw,dict(mode=mode,pad=lead,delay=round(delay*1000),turn=float(size),kind='turn',nom=nom),t=t,base=start,clock=clock,dry=synth(start,False)[1])
        s.c.END=1.184 if row['off']<0 else 1.155
        for path,pcm,nom,t,warp,target,gain,lead,rt,rc in s.prepare(a,catalog[name],row):
            if not any(x['id']==name and x['path']==path for x in extensions.values()):continue
            tail=np.arange(int(.5*sr))/sr
            fade=np.minimum(1,(len(pcm)-1-np.arange(len(pcm)))/(.015*sr)).astype('f')
            for route in ['silence','new_note','fade']:
                wave=np.zeros_like(tail)
                x=pcm
                if route=='fade':x=pcm*fade
                if route=='new_note':wave=.12*np.sin(2*np.pi*nom*2**(5/12)*tail)*np.clip(tail/.01,0,1)
                raw=np.concatenate([x,wave]).astype('<f4').tobytes()
                for mode in s.MODES:
                    if (sha(raw),mode) in extensions:
                        record(row,path,len(pcm)/sr,raw,dict(mode=mode,pad=row['pad_index'],delay=0,turn=0,kind=route,nom=nom))
def run(v):
    folder=work/v
    folder.mkdir(exist_ok=True,parents=True)
    exe=s.c.driver(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),folder)
    def replay(f):
        z=np.load(f)
        r=json.loads(str(z['meta']))
        raw=z['pcm'].tobytes()
        b=subprocess.check_output([exe,str(r['row']['rate']),str(r['row']['ref']),r['mode'],'mic'],input=raw)
        if v in ('9','10') and r['kind']=='turn':
            assert sha(b)==inputs[sha(raw),r['mode']]['dev'+v]
        (folder/(f.stem+'.csv')).write_bytes(b)
    with ThreadPoolExecutor(int(os.getenv('JOBS',3))) as pool:list(pool.map(replay,files))
    print('Replayed',v,len(files),flush=True)
if 'prepare' in builds:
    prepare()
    builds.remove('prepare')
files=sorted(cache.glob('*.npz'))
assert len(files)==447
for v in builds:run(v)
versions=['9','10']+(['11'] if (work/'11').exists() else [])
rows=[];paired={};events=[];series=[]
for f in files:
    z=np.load(f)
    r=json.loads(str(z['meta']))
    row=r.pop('row')
    start=r.pop('start')
    nom=r.pop('nom')
    m=dict(id=row['id'],**r,pcm=f.name.split('-')[0])
    turn=r['kind']=='turn'
    tr={}
    for v in versions:
        b=(work/v/(f.stem+'.csv')).read_bytes()
        m['dev'+v]=sha(b)
        x=np.loadtxt(io.BytesIO(b),delimiter=',')
        tr[v]=x
        np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(tr['9'],2,axis=1))
    ts=x[:,0]/row['rate']-start
    event=(s.CURVES[r['path']][0][-1]+r['delay']/1000) if turn else 0.
    ti=ts-event
    valid=(x[:,1]>0)&(x[:,3]==x[np.searchsorted(ti,0)-1,3])
    edges=valid & np.roll(valid,1) & (ti>=(-.07 if not turn else 0)) & (ti<(.5 if not turn else .24))
    sign=np.sign(r['turn'])
    if turn:
        move=r['turn']*np.clip(ti/.075,0,1)
        base=np.interp(ts,z['t'],z['base'])
        query=np.interp(ts,z['t'],z['dry'])
        clock=np.interp(ts,z['t'],z['clock'])
        key=(row['id'],r['mode'],r['pad'],r['delay'],abs(r['turn']))
    flag={v:tr[v][:,2]!=tr['9'][:,2] for v in versions}
    jumps={}
    for v,x in tr.items():
        y=s.rec.as_cents(x,nom)
        delta=y-np.roll(y,1)
        jumps[v]=delta
        if turn:
            use=abs(y-move-base-row['drift'])<=50
            adj=np.interp(query,clock,np.where(use,y-move,np.nan),left=np.nan,right=np.nan)
            paired.setdefault(key,dict(ti=ti))[v,sign]=adj
        kk='v'+v+'_'
        leave=edges&np.roll(flag[v],1)&~flag[v]
        edge10=edges&np.roll(flag['10'],1)&~flag['10']
        m.update({kk+'active':int(sum(flag[v])),kk+'exits':int(sum(leave)),kk+'exit_max':max(abs(delta[leave]),default=0.),
                  kk+'max_step':max(abs(delta[edges]),default=0.),kk+'wrong':int(sum(edges&(sign*delta < -1))),
                  kk+'wrong_at_old':int(sum(edge10&(sign*delta < -1))),kk+'at_old':max(abs(delta[edge10]),default=0.),
                  kk+'over5':int(sum(edges&(abs(delta)>5))),kk+'edge5':int(sum(leave&(abs(delta)>5))),
                  kk+'tv':sum(abs(delta[edges])),kk+'valid':int(sum(edges))})
    if not turn:
        oldrow=extensions[m['pcm'],r['mode']]
        assert m['v10_exits']==int(oldrow['edge_count']) and abs(m['v10_exit_max']-float(oldrow['dev10_max_exit'] or 0))<1e-6
    rows.append(m)
    if any(np.any(q) for q in flag.values()):
        for i in np.flatnonzero((ti>=-.10)&(ti<=.5)):
            obs=dict(pcm=m['pcm'],mode=m['mode'],ms=ti[i]*1e3,tracked=int(valid[i]))
            for v in versions:
                obs['hz'+v]=tr[v][i,2]
                obs['step'+v]=jumps[v][i] if edges[i] else ''
            series.append(obs)
write(out,'matched.csv',rows)
write(out,'samples.csv',series)
for key,p in sorted(paired.items()):
    name,mode,pad,delay,size=key
    t=p['ti']
    errs={v:.5*(p[v,1]-p[v,-1]) for v in versions}
    for window,lo,hi in [('early',0,.1),('late',.1,.24)]:
        ok=(t>=lo)&(t<hi)
        good=ok&np.logical_and.reduce([np.isfinite(e) for e in errs.values()])
        q=dict(id=name,mode=mode,pad=pad,delay=delay,size=size,window=window,n=sum(good))
        for v,e in errs.items():
            q['valid'+v]=sum(ok&np.isfinite(e))
            q['sum'+v]=sum(abs(e[good]))
            q['over5_'+v]=sum(abs(e[good])>5)
        events.append(q)
write(out,'pairs.csv',events)
summary=[]
for name,size,interval in sorted({(r['id'],r['size'],r['window']) for r in events}):
    q=[r for r in events if (r['id'],r['size'],r['window'])==(name,size,interval)]
    tot=lambda k:sum(r[k] for r in q)
    t=dict(id=name,size=size,window=interval,n=tot('n'))
    for v in versions:
        t['mae'+v]=tot('sum'+v)/t['n']
        t['valid'+v]=tot('valid'+v)
        t['over5_'+v]=tot('over5_'+v)
        t['worse9_'+v]=sum(x['sum'+v]>x['sum9']+1e-6 for x in q)
    h=next(x for x in read(old/'paired-summary.csv') if x['id']==name and float(x['size'])==size and x['interval']==('first' if interval=='early' else interval))
    for v in ('9','10'):assert abs(tot('sum'+v)-float(h['dev'+v+'_sum']))<1e-5
    print(name[:8],size,interval,*[round(t['mae'+v],4) for v in versions],flush=True)
    summary.append(t)
write(out,'summary.csv',summary)
for desc,group in [('down',[r for r in rows if r['turn']<0 and r['id'].startswith('plk')]),('up',[r for r in rows if r['turn']>0 and r['id'].startswith('plk')]),('tails',[r for r in rows if r['kind']!='turn' and r['id'].startswith('plk')])]:
    for v in versions:
        print(desc,v,*[sum(r['v'+v+'_'+k] for r in group) for k in ['wrong_at_old','wrong','over5','edge5']],round(max(r['v'+v+'_max_step'] for r in group),4))
