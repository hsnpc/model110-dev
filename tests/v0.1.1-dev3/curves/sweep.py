"""Fixed, asynchronous trajectory tests for MONO. No sample data in the archive."""
import sys, os, argparse, csv, io, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'v0.1.1-dev2/continuity'))
from probe import compile_driver, sha, save, MODES

scenes=('wavering','uneven','damping','bend','double','drift','pair','three','single','moving','attack','mute')
def render(seed,scene,reference=None):
    idx=scenes.index(scene)
    r=np.random.default_rng(1100000+seed+idx*100)
    sr=int(r.choice([44100,48000]))
    ref=float(r.choice([390,398.67,434.3,440,442,458.71,490]))
    key=(12,21,33,46,48,51,56,58,62,64,66,69,70,73,76,78,80,83,85,88,91,96,102,108)[seed%24]
    off=float(r.uniform(-48,48)) if key not in (12,108) else 0.
    f=ref*2**((key-69)/12+off/1200)
    t=np.arange(round(sr*2.45))/sr
    start=r.uniform(.08,.165)
    u=t-start
    level=np.clip(u/.008,0,1)*np.exp(-.17*u)
    rate=float(r.uniform(.5,8.) if seed%3==0 else r.uniform(1.3,3.8))
    depth=r.uniform(3.,34.)
    phi=r.uniform(-np.pi,np.pi)+2*np.pi*u*rate
    amp=(.5,1,3,5,10,20,40,49.7,50.3,56,78,116)[seed%12]*(1 if (seed//12+seed)%2==0 else -1)
    stop=r.uniform(1.22,1.54)
    center=np.interp(t,[stop-r.uniform(.19,.66),stop],[0,amp])
    wave=depth*np.sin(phi)
    if scene in ('wavering','uneven','damping','pair','three'): center*=0
    if scene=='uneven':wave=depth*np.sin(phi+.46*np.sin(.5*phi+.75))
    if scene=='damping':wave*=np.exp(-np.maximum(0,u-.6)*1.68)
    if scene=='double':center=np.interp(t,[.55,.88,.93,stop],[0,-.8*amp,-.8*amp,amp])
    if scene not in ('wavering','uneven','damping','drift'):wave*=0.
    truth=center+wave
    if scene in ('attack','mute'):
        at=stop+.075
        level[t>=at]=0
        if scene=='attack':
            level[t>=at]=1.3*np.clip((t[t>=at]-at)/.002,0,1)
            truth[t>=at]+=200
    multi=scene in ('pair','three','single','moving')
    gap=r.uniform(.55,4.3) if multi else 0.
    dip=r.uniform(1.18,1.78)
    y=np.zeros_like(t)
    span=[]
    for j in range(3 if scene in ('three','single') else 2 if multi else 1):
        z=(truth*0 if scene=='single' and j>0 else truth)
        shift=(0,gap,-gap*.68)[j]
        freq=f*np.exp2(z/1200)+shift
        theta=np.cumsum(freq)*(2*np.pi/sr)+j*np.pi-2*np.pi*shift*dip
        span.append(1200*np.log2(freq/f))
        a=(1.0,.94,.59)[j]*np.exp(-u*r.uniform(.0,.3))
        for k,w in enumerate((1.,.45,.27,.17,.08),1):
            if k*(f+gap)<.43*sr:y+=w*a*np.sin(k*theta+k*.3)
    pcm=(y*.088*level).astype('<f4')
    assert np.max(abs(pcm))<1.
    return pcm.tobytes(),sr,f,ref if reference is None else reference,t,truth,center,np.min(span,0),np.max(span,0),stop,amp,rate,depth,key

def capture(exe,key):
    i,s,m,ref=key
    pcm,sr,f,ref,t,truth,center,low,high,stop,amp,rate,depth,note=render(i,s,ref)
    response=subprocess.check_output([exe,str(sr),str(ref),m,'mic',str(f)],input=pcm)
    a=np.loadtxt(io.BytesIO(response),delimiter=',')
    assert np.isfinite(a).all()
    x=a[:,0]/sr
    tt,tc,lo,hi=[np.interp(x,t,q) for q in (truth,center,low,high)]
    z=1200*np.log2(np.maximum(.01,a[:,5])/f)
    watch=(x>=.5)&(x<2.4)
    if s=='mute': watch &= x<stop+.075
    valid=(a[:,4]==1)&watch
    adj=valid[1:]&valid[:-1]
    dz=np.diff(z)[adj]
    dt=np.diff(tt)[adj]
    outside=np.maximum(lo-z,z-hi)
    post=valid&(x>=stop+.25)
    control=np.ascontiguousarray(a[:,np.r_[0:5,7:39]]).tobytes()
    r=dict(scene=s,seed=i,mode=m,reference=ref,hz=f,key=note,sr=sr,amount=amp,rate=rate,depth=depth,stop=stop,
           pcm=sha(pcm),control=sha(control),stream=sha(response),frames=len(z),n=valid.sum(),missing=(watch&~valid).sum(),
           abs_c=sum(abs(z[valid]-tt[valid])),center_c=sum(abs(z[valid]-tc[valid])),step5=sum(abs(dz)>5),
           conflict=sum((abs(dz)>5)&(dt*dz<0)),conflict1=sum((abs(dz)>5)&(dt*dz<0)&(abs(dt)>1)),step_error=sum(abs(dz-dt)>5),
           outside5=sum(valid&(outside>5)),outside50=sum(valid&(outside>50)),post=post.sum(),post_outside=sum(post&(outside>5)),
           muted_late=sum((x>=stop+.4)&(a[:,4]==1)) if s=='mute' else 0)
    return r,a[:,[0,4,5,7]]

def run(opts):
    keys=[(i,s,m,None) for i in range(36) for s in scenes for m in MODES]
    # Repeat identical PCM under independent user references.
    keys.extend((i,'bend',m,ref) for i in range(4,22,2) for m in MODES for ref in (390.,441.13,490.))
    opts.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        exe=compile_driver(opts.app,opts.core,Path(d))
        with ThreadPoolExecutor(opts.jobs) as pool:
            data=list(pool.map(lambda k:capture(exe,k),keys))
    rows,frames=zip(*data)
    save(opts.out/(opts.label+'.csv'),rows)
    np.savez_compressed(opts.out/(opts.label+'.npz'),native=np.concatenate(frames))
    print(opts.label,len(rows),sum(q['frames'] for q in rows))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('app','core','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--label',default='dev2')
    p.add_argument('--jobs',type=int,default=2)
    run(p.parse_args())
