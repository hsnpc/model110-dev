"""Mirror the second turn on each affected recording, with a common source clock.
Compare responses without using either engine's estimate of the first plateau as truth.
"""
import sys,os,subprocess as sp,io
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from audit import read,write,settle as s
from hashlib import sha256
a,w,out=map(Path,sys.argv[1:])
cat={r['id']:r for r in read(a/'catalog.csv')}
affected={z['id']:z['path'] for z in read(out/'real/departure-ledger.csv') if z['status']=='avoided'}
reference={(r['id'],r['event'],int(r['delay_ms']),r['mode']):r for r in read(out/'response/second.csv')}
drivers={}
for v in ['9','10']:
    p=w/v
    p.mkdir(exist_ok=True,parents=True)
    drivers['dev'+v]=s.c.driver(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),p)
s.c.END=s.END

def replay(task):
    row,lead=task
    name=row['id']
    sr=row['rate']
    nom,t,_,synth=s.c.render_source(a,cat[name],row['off'],440,sr)
    path=affected[name]
    times,levels=s.CURVES[path]
    step=row['amount']
    pad=round(lead*{44100:1050,48000:1144}[sr]/9)
    start=np.interp(t,times,levels)*step
    gain=np.ones_like(t)
    if path=='through':
        m=row['depth']
        gain=1-(2*m/(1+m))*np.cos(np.pi/2*np.clip((t-row['dip'])/.17,-1,1))**2
    entries=[];samples=[];streams=[]
    for delay in (.26,.38):
        event=times[-1]+delay
        for size in [2,abs(step)]:
            data={}
            for sign in [-1,1]:
                turn=start+sign*size*np.clip((t-event)/.075,0,1)
                pcm,clock=synth(turn,False)
                pcm=np.pad((pcm*gain).astype('<f4'),(pad,0))
                raw=pcm.tobytes()
                h=sha256(raw).hexdigest()
                for mode in s.MODES:
                    meta=dict(id=name,pad=lead,orig=int(row['pad_index']==lead),path=path,
                              mode=mode,delay=round(delay*1000),size=size)
                    rec=dict(**meta,sign=sign,pcm=h)
                    pair=[]
                    for build,exe in drivers.items():
                        b=sp.check_output([exe,str(sr),str(row['ref']),mode,'mic'],input=raw)
                        rec[build]=sha256(b).hexdigest()
                        x=np.loadtxt(io.BytesIO(b),delimiter=',')
                        pair.append(x)
                        ts=x[:,0]/sr-s.T0-pad/sr
                        move=np.interp(ts,t,turn-start)
                        base=np.interp(ts,t,start)
                        target=np.interp(ts,t,clock)
                        y=s.rec.as_cents(x,nom)
                        use=abs(y-move-base-row['drift'])<=50
                        data[mode,build,sign]=(target,np.where(use,y-move,np.nan))
                    np.testing.assert_array_equal(np.delete(pair[0],2,axis=1),np.delete(pair[1],2,axis=1))
                    if meta['orig'] and (size!=2 or sign==-np.sign(step)):
                        tag='small' if size==2 else 'continue' if sign==np.sign(step) else 'return'
                        old=reference[name,tag,meta['delay'],mode]
                        assert all(old[k]==rec[k] for k in ['dev9','dev10','pcm'])
                    streams.append(rec)
            for mode in s.MODES:
                lab=dict(meta,mode=mode)
                err={}
                query=np.interp(ts,t,synth(start,False)[1])
                for v in drivers:
                    arms=[np.interp(query,*data[mode,v,d],left=np.nan,right=np.nan) for d in [-1,1]]
                    err[v]=.5*(arms[1]-arms[0])
                ti=ts-event
                for interval,lo,hi in [('first',0,.1),('late',.1,.24)]:
                    axis=(ti>=lo)&(ti<hi)
                    z0,z1=err.values()
                    good=axis&np.isfinite(z0)&np.isfinite(z1)
                    q=dict(**lab,interval=interval,scheduled=sum(axis),shared=sum(good),
                           altered=sum(good&(abs(z0-z1)>1e-7)))
                    for v,z in err.items():
                        q[v+'_valid']=sum(axis&np.isfinite(z))
                        q[v+'_sum']=sum(abs(z[good]))
                        q[v+'_over1']=sum(abs(z[good])>1.)
                        q[v+'_over5']=sum(abs(z[good])>5.)
                    entries.append(q)
                    for i in np.flatnonzero(good&(abs(z0-z1)>1e-7)):
                        samples.append(dict(**lab,ms=1000*ti[i],dev9=z0[i],dev10=z1[i]))
    return entries,samples,streams
rows=[];edits=[];traces=[]
with ThreadPoolExecutor(int(os.environ.get('JOBS',1))) as pool:
    for r,e,t in pool.map(replay,[(row,i) for row in s.sources(a) if row['id'] in affected for i in range(9)]):
        rows+=r;edits+=e;traces+=t
        print(len(traces),'streams',len(edits),'edited frames',flush=True)
out=out/'response'
write(out,'paired-turns.csv',rows)
write(out,'paired-inputs.csv',traces)
write(out,'paired-edits.csv',edits)
totals=[]
for name,amount,part in sorted({(r['id'],r['size'],r['interval']) for r in rows}):
    g=[r for r in rows if r['id']==name and r['size']==amount and r['interval']==part]
    total=dict(id=name,size=amount,interval=part,n=len(g))
    for f in 'scheduled shared altered dev9_valid dev10_valid dev9_sum dev10_sum dev9_over1 dev10_over1 dev9_over5 dev10_over5'.split():
        total[f]=sum(r[f] for r in g)
    total['better']=sum(r['dev10_sum']<r['dev9_sum']-1e-6 for r in g)
    total['worse']=sum(r['dev10_sum']>r['dev9_sum']+1e-6 for r in g)
    totals.append(total)
write(out,'paired-summary.csv',totals)
