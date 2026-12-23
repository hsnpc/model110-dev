"""Controlled, phase-continuous pitch turns under independent changes of partial amplitude."""
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from pathlib import Path
import sys, io, os, subprocess
import numpy as np
from mirror import inputs, settle, digest, save, file_hash

def schedule():
    base=next(r for r in inputs()if r['index']==14 and r['shape']=='fixed')
    for i,hz in enumerate([base['hz']*np.exp2(c/1200)for c in (-30,-15,0,15,30,0,15,-15)]+[32.52,87.96,164.3,238.4,318.58,616.64,1032.37,2147.3]):
        sr=(44100,48000)[i%2]
        sep=base['sep'] if i<8 else min(.016*hz,[1.78,2.81,4.26,5.18][i%4])
        lead=round((base['lead']/base['rate']+(i%5)*.004)*sr)
        for kind in ('crossfade','trough','vibrato'):
            yield dict(index=i,kind=kind,hz=hz,sr=sr,lead=lead,sep=sep,
                       count=2 if i<8 else 2+i%2,ref=base['ref'] if i<8 else (390.,428.12,440.,490.)[i%4],
                       phase=base['phase'] if i<8 else .574*i,mode=('standard','prostrong')[int(i>=8 and i%3==0)],
                       duration=(.060,.110,.165,.090)[i%4],start=1.61+(.017*(i%3-1)))

def render(q,amount):
    sr,start,duration=q['sr'],q['start'],q['duration']
    t=np.arange(-q['lead'],round(2.31*sr))/sr
    target=amount*np.clip((t-start)/duration,0,1)
    delta=target.copy()
    center=start+.5*duration
    if q['kind']=='vibrato':
        delta+=np.sin(2*np.pi*4.95*(t-center))*np.interp(t,[start-.31,start-.20,center+.08,center+.17],[0,4,4,0])
    n=q['count']
    roots=q['hz']+q['sep']*(np.arange(n)-(n-1)*.5)
    f=roots[:,None]*np.exp2(delta/1200)
    phi=np.cumsum(f,axis=1)*2*np.pi/sr
    anchor=round(.813*sr)+q['lead']
    phi+=q['phase']+np.arange(n)[:,None]*2*np.pi/n-phi[:,anchor,None]
    level=np.linspace(1.,(.71,.92,1.)[q['index']%3],n)[:,None]*np.exp(-np.linspace(.23,.93,n)[:,None]*t)
    if q['index']>=8 and q['index']%2:level=level[::-1]
    z=np.clip((t-start)/duration,0.,1.)
    x=np.zeros_like(t)
    for k in range(1,9):
        amp=level*np.exp(-.051*k*t)/k**1.18
        if q['kind']=='crossfade':amp*=1.+(.7 if k%2==0 else -.7)*np.sin(np.pi*z)**2
        x+=np.sum(amp*np.sin(phi*k+.037*k*k),axis=0)
    if q['kind']=='trough':x*=1.-.97*np.exp(-.5*((t-center)/.023)**2)
    x*=.15/n*(1-np.exp(-np.maximum(0,t)/.008))
    return x.astype('<f4'),t,target,delta

def measure(exe,core,q):
    results=[]
    for amount in (0,-2,2,-5,5):
        wave,t,target,delta=render(q,amount)
        raw=wave.tobytes()
        stdout=subprocess.check_output([exe,str(q['sr']),str(q['ref']),q['mode'],'mic'],input=raw)
        a=np.loadtxt(io.BytesIO(stdout),delimiter=',')
        assert np.isfinite(a).all()
        time=(a[:,0]-q['lead'])/q['sr']
        x=time-q['start']
        early=x<0
        valid=a[:,1]==1
        y=1200*np.log2(np.maximum(a[:,2],1.)/q['hz'])
        if amount==0:dry,base,control,head=y,valid,a[early],wave[t<=q['start']]
        np.testing.assert_array_equal(control,a[early])
        np.testing.assert_array_equal(head,wave[t<=q['start']])
        known=np.interp(time,t,target)
        trajectory=np.interp(time,t,delta)
        sign=np.sign(amount)
        disp=sign*(y-dry)
        error=disp-abs(known)
        for window,mask in [('move',(x>=0)&(x<q['duration'])),('brake',(x>=q['duration'])&(x<q['duration']+.16)),
                            ('tail',(x>=q['duration']+.16)&(x<=q['duration']+.43))]:
            used=mask&valid
            pairs=used[1:]&used[:-1]
            step=np.diff(y)[pairs]
            jitter=abs(step-np.diff(trajectory)[pairs])
            support=used&base
            r=dict(**q,amount=amount,window=window,core=core,pcm=digest(raw),stream=digest(stdout),
                   labels=digest(np.delete(a,2,axis=1).tobytes()),n=sum(mask),miss=sum(mask&~valid),
                   support=sum(support),abs_error=sum(abs(error[support])),negative01=sum(disp[support]<-.1),
                   ahead1=sum(error[support]>1),behind1=sum(error[support]<-1),pairs=len(step),
                   back01=sum(sign*step<-.1),step01=sum(jitter>.1),step1=sum(jitter>1),step5=sum(jitter>5),
                   variation=sum(jitter))
            results.append(r)
    return results

if __name__=='__main__':
    out,tag,app,core=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4])
    with TemporaryDirectory()as tmp,ThreadPoolExecutor(int(os.environ.get('JOBS',2)))as pool:
        exe=settle.c.driver(app,core,Path(tmp))
        h=file_hash(core)
        save(out/(tag+'.csv'),[r for rows in pool.map(lambda q:measure(exe,h,q),schedule())for r in rows])
