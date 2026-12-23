"""Stress the end of verified runs with a modeled continuation beyond the recording."""
import argparse
from pathlib import Path
import numpy as np
from audit import settle,read,write,value,s
from scipy.optimize import minimize_scalar

def synth(pcm,sr,nominal,profile):
    # Estimate a harmonic line solely from the final audio, without using the tuner.
    n=round(sr*.036)
    t=np.arange(-n,0)/sr
    data=pcm[-n:].astype(float)
    orders=np.arange(1,min(27,int(sr*.4/nominal))+1)
    def fit(hz):
        a=np.exp(2j*np.pi*hz*t[:,None]*orders)
        x=np.column_stack((a.real,a.imag))
        b=np.linalg.lstsq(x,data,rcond=None)[0]
        return np.sum((data-x@b)**2),b
    hz=minimize_scalar(lambda hz:fit(hz)[0],bounds=(nominal*.975,nominal*1.025),method='bounded').x
    loss,b=fit(hz)
    r2=1-loss/np.sum(data**2)
    age=np.arange(round(sr*1.06))/sr
    cents=np.zeros_like(age)
    if profile in ('up','down'):
        cents=(1 if profile=='up' else -1)*6*np.clip((age-.13)/.2,0,1)
    amp=np.exp((-3.0 if profile=='decay' else -.15)*age)
    if profile=='mute':amp*=np.clip(1-(age-.1)/.03,0,1)
    phase=np.r_[0,np.cumsum(np.exp2(cents[:-1]/1200))]*hz/sr
    a=np.exp(2j*np.pi*phase[:,None]*orders)
    y=(np.column_stack((a.real,a.imag))@b)*amp
    out=np.r_[pcm,y.astype('<f4')]
    assert np.max(abs(out))<1.0 and np.array_equal(out[:len(pcm)],pcm)
    return out,hz,age,cents,r2

def compare(audio,app,core,app0,core0,work,out):
    work.mkdir(exist_ok=True,parents=True)
    exes=[]
    for tag,a,b in [('dev7',app0,core0),('dev8',app,core)]:
        d=work/tag
        d.mkdir(exist_ok=True)
        exes.append(settle.c.driver(a,b,d))
    catalog={r['id']:r for r in read(audio/'catalog.csv')}
    streams,frames=[],[]
    for row in settle.sources(audio):
        if not row["id"].startswith(("orch_trumpetstraightmutesus_067_v1_", "ext_bassrecorder_067_")):continue
        sr=row['rate']
        z=catalog[row['id']]
        settle.c.END=float(z['available_ms'])*.001*2**(-row['off']/1200)-.0003
        for path,pcm,nominal,*_ in settle.prepare(audio,z,row):
            if path in ('dry','fixed'):continue
            for profile in ('hold','up','down','decay','mute'):
                wave,hz,t,shift,r2=synth(pcm,sr,nominal,profile)
                for u,v in zip(*(settle.c.traces(e,wave,sr,row['ref']) for e in exes),strict=True):
                    mode,h,sha,x=u
                    y=v[3]
                    assert (mode,h)==v[:2]
                    np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(y,2,axis=1))
                    c=(x[:,0]-len(pcm))/sr
                    p,q=[settle.rec.as_cents(a,hz) for a in (x,y)]
                    fields=dict(id=row['id'],path=path,profile=profile,mode=mode)
                    first=np.searchsorted(c,0.)
                    assert np.array_equal(x[:first,0],y[:first,0])
                    delta=np.interp(c,t,shift)
                    obs=(c>=0)&(c<(.1 if profile=='mute' else .6))
                    scores={}
                    for tag,r in [('dev7',p),('dev8',q)]:
                        rel=r-delta
                        a=abs(np.diff(rel))[obs[1:]]
                        b=abs(rel[obs])
                        scores[tag+'_valid']=np.isfinite(b).sum()
                        scores[tag+'_mae']=value(np.nanmean(b))
                        scores[tag+'_peak_step']=value(np.nanmax(a))
                        scores[tag+'_over1']=int(sum(a>1))
                        scores[tag+'_over5']=int(sum(a>5))
                        scores[tag+'_last']=value(b[-1])
                    streams.append(dict(**fields,hz=hz,fit=r2,prefix=s.sha(pcm.tobytes()),pcm=h,dev7=sha,dev8=v[2],**scores))
                    for j in range(first-1,len(c)):
                        frames.append(dict(**fields,ms=value(c[j]*1000),guide=value(delta[j]),dev7=value(p[j]),dev8=value(q[j])))
                write(out,'continuations.csv',streams)
                write(out,'continuation-traces.csv',frames)
                print(path,profile,len(streams),flush=True)
    assert len(streams)==150
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in 'audio app core app0 core0 work out'.split():p.add_argument('--'+k,required=True,type=Path)
    compare(**vars(p.parse_args()))
