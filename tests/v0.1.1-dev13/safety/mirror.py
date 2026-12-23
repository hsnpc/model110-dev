"""Mirror component placement, relative decay, and which partial stack moves."""
import io,os,sys,subprocess
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from legacy import ROOT,PREV,read,save,file_hash
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev6'))
from scenes import settle,inputs,render

def digest(x):
    return sha256(x).hexdigest()

def synth(r,t,d,mask,mirror):
    """Continue scene 14 with one or both lines moving after the common prefix."""
    sr=r['rate']
    roots=r['hz']+r['sep']*(np.arange(2)-.5)
    f=roots[:,None]*np.exp2(d/1200)
    if mask=='one':f[1]=roots[1]
    if mask=='upper':f[0]=roots[0]
    phi=np.cumsum(f,axis=1)*2*np.pi/sr
    anchor=round(r['stop']*sr)+r['lead']
    phi+=r['phase']+np.arange(2)[:,None]*2*np.pi/2-phi[:,anchor,None]
    level=np.linspace(1.,r['strength'],2)[:,None]*np.exp(-np.linspace(.23,.93,2)[:,None]*t)
    if mirror:level=level[::-1]
    wave=np.zeros_like(t)
    for k in range(1,9):
        amp=level*np.exp(-.051*k*t)/k**1.18
        wave+=np.sum(amp*np.sin(phi*k+.037*k*k),axis=0)
    wave*=.15/2*(1-np.exp(-np.maximum(0,t)/.008))
    return wave.astype('<f4'),1200*np.log2(f/r['hz'])

def batch(exe,arm,core,j,q,mirror,base,held=False):
    sr=int(q['sr'])
    n=round(int(q['pad'])*{44100:1050,48000:1144}[sr]/9)
    r=dict(base,rate=sr,hz=base['hz']*np.exp2(float(q['cents'])/1200),strength=float(q['strength']),
           lead=round(base['lead']*sr/base['rate']))
    pcm,t,guide,mins=render(r)
    onset=mins[np.argmin(abs(mins-1.656))]-.040
    if held:onset+=(-.045,0.,.045)[j%3]
    guide=np.interp(t,[onset,onset+.075],[0.,1.])
    summary=[]
    frames=[]
    sizes=(1.,5.)if held else (.25,1.,2.,5.)
    for shape,amt in [('fixed',0.)]+[(m,a*s) for m in ('one','upper','all') for a in sizes for s in (-1.,1.)]:
        wave,f=synth(r,t,guide*amt,shape,mirror)
        if shape=='fixed' and mirror:pcm=wave
        np.testing.assert_array_equal(wave[t<=onset],pcm[t<=onset])
        raw=np.pad(wave,(n,0)).tobytes()
        x=subprocess.check_output([exe,str(sr),str(r['ref']),'standard','mic'],input=raw)
        a=np.loadtxt(io.BytesIO(x),delimiter=',')
        ti=(a[:,0]-n-r['lead'])/sr
        valid=a[:,1]==1
        d=1200*np.log2(np.maximum(1.,a[:,2])/r['hz'])
        if shape=='fixed':
            if not mirror and not held:
                assert digest(raw)==q['pcm']
                if arm=='dev11':assert digest(x)==q[arm]
            control=a[ti<=onset]
        np.testing.assert_array_equal(control,a[ti<=onset])
        lo,hi=(np.interp(ti,t,g) for g in [f.min(0),f.max(0)])
        outside=np.maximum(0,np.maximum(lo-d,d-hi))
        step=abs(d-np.roll(d,1))
        late=(ti>=1.813)&valid&np.roll(valid,1)
        k=dict(index=j,mirror=int(mirror),shape=shape,amount=amt)
        use=ti>=onset
        summary.append(dict(**k,core=core,start=onset,pcm=digest(raw),sha=digest(x),
            prefix=digest(control.tobytes()),labels=digest(np.delete(a,2,axis=1).tobytes()),
            n=sum(use),missing=sum(use&~valid),outside1=sum(use&valid&(outside>1.)),outside5=sum(use&valid&(outside>5.)),
            late_pairs=sum(late),late_step01=sum(late&(step>.1)),late_step1=sum(late&(step>1.)),late_step5=sum(late&(step>5.))))
        for i in np.flatnonzero(use):
            frames.append(dict(**k,time=ti[i]-onset,pitch=d[i] if valid[i] else '',lo=lo[i],hi=hi[i]))
    return summary,frames

if __name__=='__main__':
    folder,arm,app,core=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4])
    records=read(PREV.parent/'controls/neighbors.csv')
    chosen=[(i,r) for i,r in enumerate(records) if int(r['late_step01_11'])]
    assert len(chosen)==8
    chosen=[(i,r,m)for m in (False,True)for i,r in chosen]
    base=next(r for r in inputs() if r['shape']=='fixed'and r['index']==14)
    with TemporaryDirectory() as tmp,ThreadPoolExecutor(int(os.environ.get('JOBS',1))) as pool:
        exe=settle.c.driver(app,core,Path(tmp))
        h=file_hash(core)
        rows=list(pool.map(lambda q:batch(exe,arm,h,*q,base),chosen))
    save(folder/(arm+'.csv'),[r for summary,frames in rows for r in summary])
    save(folder/(arm+'-frames.csv'),[r for summary,frames in rows for r in frames])
