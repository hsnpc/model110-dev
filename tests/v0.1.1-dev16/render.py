"""Cache each unique PCM/mode/start once, retaining exact driver hashes."""
import os,sys,subprocess,hashlib,time,io
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from audit import settle as p, read
A=Path(os.environ['AUDIO']);W=Path(os.environ['SCRATCH'])
p.c.END=p.END
roster=p.sources(A)
catalog={r['id']:r for r in read(A/'catalog.csv')}
sha=lambda b:hashlib.sha256(b).hexdigest()
def cases(r,section):
    sr=r['rate']; origin=r['pad_index']
    for s in [1,-1]:
        for amp in ([.5,1,3,5,10,20] if section=='sizes' else [abs(r['amount'])]):
            if section=='sizes' and amp==abs(r['amount']):continue
            amount=s*amp
            if section=='controls' and s==-1:continue
            row=dict(r,pad_index=0,amount=amount)
            for path,pcm,nom,t,warp,target,gain,lead,rt,rc in p.prepare(A,catalog[r['id']],row):
                if (section=='controls')!=(path in ('dry','fixed')):continue
                for pad in ([origin] if section in ('hist','sizes') else [j for j in range(9) if section=='controls' or j!=origin]):
                    add=round(pad*{44100:1050,48000:1144}[sr]/9)
                    b=np.pad(pcm,(add,0)).tobytes()
                    key=f'{path}_{amount if section!="controls" else 0:g}_{pad}'
                    yield key,b,nom,t,warp,target,lead+add/sr,rt,rc
def dest(v,section,i):return W/('dev'+v)/section/f'{i}.npz'
def render(job):
    v,section,i=job
    d=dest(v,section,i)
    if d.exists():return 0
    r=roster[i];out={};n=0
    for k,b,nom,t,warp,target,lead,rt,rc in cases(r,section):
        out[k+'_pcm']=sha(b)
        for m in p.MODES:
            raw=subprocess.check_output([W/('dev'+v)/'probe',str(r['rate']),str(r['ref']),m,'mic'],input=b)
            a=np.loadtxt(io.BytesIO(raw),delimiter=',')
            out[k+'_'+m]=p.rec.as_cents(a,nom)
            out[k+'_'+m+'_hash']=sha(raw)
            out[k+'_'+m+'_aux']=sha(np.delete(a,2,axis=1).tobytes())
            n+=1
        ts=a[:,0]/r['rate']-lead
        clock=np.interp(ts,t,warp)
        out[k]=np.array([ts,clock,np.interp(ts,t,target),p.rec.interpolate(rt,rc,clock)])
    np.savez(d.with_suffix('.tmp.npz'),**out)
    d.with_suffix('.tmp.npz').replace(d)
    return n
if __name__=='__main__':
    jobs=[]
    for spec in sys.argv[1:]:
        v,section=spec.split(':')
        dest(v,section,0).parent.mkdir(parents=True,exist_ok=True)
        jobs.extend((v,section,r['index'])for r in roster)
    start=time.time();n=0
    with Pool(int(os.environ['JOBS']))as pool:
        for i,count in enumerate(pool.imap(render,jobs)):
            n+=count
            if i%12==11:print(jobs[i],n,round(time.time()-start,2),flush=True)
