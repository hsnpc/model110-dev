"""Score later callbacks only while original or explicitly retimed audio exists."""
from hashlib import sha256
from pathlib import Path
import io,os,sys,subprocess,tempfile
import numpy as np
from audit import settle as p,rate,read,write
from freeze import BANK,HOP

out=Path(sys.argv[1])
out.mkdir(exist_ok=True,parents=True)
meta={z['id']:z for z in read(BANK/'catalog.csv')}
rows=[]
drivers={}
digest=lambda b:sha256(b).hexdigest()
prev={(r['id'],float(r['shift'])):r for r in read(p.DEV/'validation/v0.1.1-dev15/real/horizon.csv') if r['version']=='15'}
roster=p.sources(BANK)
assert len(roster)==96
assert max(float(z['available_ms']) for z in meta.values())==1200.

def measure(row,slowed):
    sr=row['rate']
    pad=round(row['pad_index']*HOP[sr]/9)
    lead=.4+pad/sr
    source=meta[row['id']]
    mode=p.MODES[row['index']%3]
    if slowed:
        off=row['off']-800.
        p.c.END=1.75
        path=('reverse','pause','through','slow','quick')[row['index']%5]
        times,levels=p.CURVES[path]
        cohort='retimed'
        ends=(600,900,1200)
    else:
        off=0.
        p.c.END=1.172
        path='early'
        times,levels=[.135,.235],[0,1]
        cohort='original-speed'
        ends=(600,900)
    stop=times[-1]
    nominal,t,_,render=p.c.render_source(BANK,source,off,440,sr)
    for mult in [0,1,-1]:
        shift=mult*row['amount']
        target=np.interp(t,times,levels)*shift
        y,mapped=render(target,False)
        assert mapped[-1]*np.exp2(off/1200)<float(source['available_ms'])/1000
        if path=='through':
            y=y*(1-.93*np.cos(np.pi/2*np.clip((t-row['dip'])/.17,-1,1))**2)
        data=np.pad(y.astype('<f4'),(pad,0)).tobytes()
        for ver in (['15'] if mult==0 else ['15','16']):
            raw=subprocess.check_output([drivers[ver],str(sr),str(row['ref']),mode,'mic'],input=data)
            tr=np.loadtxt(io.BytesIO(raw),delimiter=',')
            ts=tr[:,0]/sr-lead
            z=p.rec.as_cents(tr,nominal)
            if not mult:
                guide=z.copy()
                ref_hash=digest(raw)
                continue
            if ver=='15':a=tr.copy()
            np.testing.assert_array_equal(a[:,0],tr[:,0])
            g=p.c.near_at(ts,guide,np.interp(ts,t,mapped))
            move=np.interp(ts,t,target)
            valid=(abs(z-move-row['drift'])<=50)&(abs(g-row['drift'])<=50)
            err=abs(z-(g+move))
            tol=min(1,abs(shift)/4)
            q,arr,_=rate(ts,stop,move,z,g,row['drift'],shift)
            result=dict(id=row['id'],family=row['family'],mode=mode,path=path,cohort=cohort,
                shift=shift,version=ver,off=off,rate=sr,pcm=digest(data),trace=digest(raw),guide=ref_hash,
                changed=sum(a[:,2]!=tr[:,2]),other=sum(np.any(np.delete(a,2,axis=1)!=np.delete(tr,2,axis=1),axis=1)),
                arrived=q['arrived'],eligible=q['eligible_after'],departed=q['departed'],
                unresolved=int(q['over1_run'] and not q['terminal3']),same_pcm='',same_stream='')
            if slowed and ver=='15':
                old=prev[row['id'],shift]
                result.update(same_pcm=int(old['pcm']==digest(data)),same_stream=int(old['trace']==digest(raw)))
            for end in ends:
                idx=np.flatnonzero((ts>=stop+.1)&(ts<=stop+end/1000))
                tri=idx[-3:]
                assert len(tri)==3 and ts[tri[-1]]>stop+end/1000-.025
                ok=bool(valid[tri].all())
                post=(np.arange(len(ts))>arr)&(ts<=stop+end/1000)&valid&(arr>=0)
                later=p.rec.first3(post&(err>1))
                line=dict(**result,end_ms=end,last_ms=round(1000*(ts[tri[-1]]-stop),5),
                    supported=int(ok),returned=int(ok and np.max(err[tri])<=tol),
                    beyond1=int(ok and err[tri[-1]]>1),
                    over1_no_return=int(later is not None and not (ok and np.max(err[tri])<=tol)))
                rows.append(line)

with tempfile.TemporaryDirectory() as temp:
    for v in ('15','16'):
        folder=Path(temp)/v
        folder.mkdir()
        drivers[v]=p.c.driver(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),folder)
    for slower in (False,True):
        for j,r in enumerate(roster):
            measure(r,slower)
            if (j+1)%24==0:print('retimed' if slower else 'original-speed',j+1,flush=True)
        write(out,'horizons.csv',rows)
summary=[]
for label in ('original-speed','retimed'):
    for end in (600,900,1200):
        for v in ('15','16'):
            part=[r for r in rows if r['version']==v and r['cohort']==label and r['end_ms']==end]
            if not part: continue
            assert len(part)==192
            summary.append(dict(cohort=label,version=v,end_ms=end,n=len(part),
                **{k:sum(r[k] for r in part) for k in 'arrived eligible departed unresolved supported returned beyond1 over1_no_return changed other'.split()}))
assert len(summary)==10
write(out,'horizon_summary.csv',summary)
