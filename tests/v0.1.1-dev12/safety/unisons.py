"""Fixed, co-moving and single-voice turns on two- and three-component harmonic signals."""
import os,sys,subprocess,io,hashlib,csv,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
D=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(D/'tests/release16/motion'))
import composite as c
sha=lambda b:hashlib.sha256(b).hexdigest()

def schedule():
    for k,hz in enumerate([23.74,46.12,84.3,132.6,196.52,276.1,327.4,468.71,507.3,643.28,1274.9,3268.4]):
        for voices in (2,3):
            for i,ratio in enumerate((.2,.55,.92,1.)):
                j=8*k+4*(voices-2)+i
                sr=(44100,48000)[(k+i+voices)%2]
                yield dict(scene=j,hz=hz,voices=voices,ratio=ratio,rate=sr,
                           phase=float(np.random.default_rng(58391+j).uniform(-np.pi,np.pi)),
                           ref=[390.,415.,432.,442.,466.,490.][(k+2*i+voices)%6],
                           sep=min(.013*hz,[.74,1.83,3.38,5.27][(2*k+i+voices)%4]),
                           shift=[-45.,0.,45.][(k+i+voices)%3],
                           amount=[.25,.5,1.,2.,3.,5.,10.,20.][(3*k+i+voices*4)%8]*(-1 if (k+voices+i//2)%2 else 1),
                           start=round(sr*.33)+round([1050,1144][sr==48000]*(j%9)/9))

def sound(r,shape):
    sr=r['rate']
    j=r['scene']
    v=r['voices']
    t=np.arange(-r['start'],round(1.55*sr))/sr
    center=round((.725+.001*r['shift'])*sr)+r['start']
    f=r['hz']+r['sep']*(np.arange(v)-(v-1)*.5)
    ramp=np.clip((t-.65)/.15,0.,1.)*r['amount']
    guide=np.repeat(f[:,None],len(t),axis=1)
    if shape!='fixed':
        n=1 if shape=='one' else v
        guide[:n] *= np.exp2(ramp/1200)
    # Anchor the phases to the dry signal before any movement. Its root phasors
    # are equally spaced at the requested time. The first voice is the loudest.
    angle=2*np.pi*(f[:,None]*(t-t[center])+np.arange(v)[:,None]/v)+r['phase']
    angle+=2*np.pi/sr*np.cumsum(guide-f[:,None],axis=1)
    amp=np.linspace(1.,r['ratio'],v)[:,None]
    wav=np.zeros_like(t)
    for h in range(1,9):
        if h*np.max(f)*np.exp2(max(0,r["amount"])/1200)>.41*sr:break
        wav+=np.sum(amp*np.sin(h*angle+.021*h*h)/h**1.2,axis=0)
    wav*=.17/v*np.minimum(1,np.maximum(t,0)/.012)*np.exp(-.22*t)
    assert np.max(abs(wav))<.99
    env=abs(np.sum(amp*np.exp(1j*angle),axis=0))/sum(amp)
    dips=np.flatnonzero((env[:-2]>=env[1:-1])&(env[1:-1]<env[2:]))+1
    dips=dips[(t[dips]>.1)&(t[dips]<1.55)]
    return wav.astype('<f4'),t,1200*np.log2(guide/r['hz']),t[dips],env[center],ramp

def replay(r,exe):
    seq=[]
    baseline={}
    for shape in ('fixed','one','all'):
        wav,t,guide,mins,depth,ramp=sound(r,shape)
        if shape=='fixed':prefix=wav[t<.65]
        assert np.array_equal(prefix,wav[t<.65])
        for mode,pcm,digest,a in c.traces(exe,wav,r['rate'],r['ref']):
            ts=(a[:,0]-r['start'])/r['rate']
            z=1200*np.log2(np.maximum(a[:,2],1.)/r['hz'])
            valid=a[:,1]==1
            pairs=valid&np.roll(valid,1)
            pairs[0]=False
            if shape=='fixed':baseline[mode]=(valid,z,a)
            dry,stationary,control=baseline[mode]
            assert np.array_equal(a[ts<.65],control[ts<.65])
            lo,hi=[np.interp(ts,t,values) for values in (guide.min(0),guide.max(0))]
            outside=np.maximum(0,np.maximum(lo-z,z-hi))
            motion=np.interp(ts,t,ramp) if shape=='all' else np.zeros_like(ts)
            res=z-motion
            steps=abs(z-np.roll(z,1))
            d=abs(res-np.roll(res,1))
            q=dict(**r,shape=shape,mode=mode,pcm=pcm,stream=digest,frames=len(a),
                   labels=sha(a[:,[0,1,3]].tobytes()),harmonics=sha(a[:,6:].tobytes()),
                   depth=depth,dips=len(mins))
            near=np.min(abs(ts[:,None]-mins),axis=1)<=.048 if len(mins) else np.zeros(len(ts),bool)
            for group,window in [('full',ts>=.12),('dip',(ts>=.12)&near),('turn',(ts>=.65)&(ts<.9)),('late',ts>=1.1)]:
                p=pairs&window
                b=window&valid
                for k,v in dict(n=sum(window),lost=sum(window&~valid),outside1=sum(b&(outside>1)),
                    outside5=sum(b&(outside>5)),pairs=sum(p),step005=sum(p&(steps>.05)),
                    step01=sum(p&(steps>.1)),step025=sum(p&(steps>.25)),step1=sum(p&(steps>1)),
                    step5=sum(p&(steps>5)),adjusted5=sum(p&(d>5)),tv=sum(steps[p]),peak=max(steps[p],default=0.)).items():
                    q[group+'_'+k]=v
            m=(ts>=.9)&(ts<1.1)&valid&dry&(outside<50)&(abs(stationary)<50)
            q['support']=sum(m) if shape=='all' else 0
            q['error']=np.sum(abs((res-stationary)[m])) if shape=='all' else 0.
            q['min_c']=np.min(guide)
            q['max_c']=np.max(guide)
            seq.append(q)
    return seq

def run(out,app,core):
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp,ThreadPoolExecutor(int(os.environ.get('JOBS',2))) as pool, out.open('w') as fp:
        exe=c.driver(app,core,Path(temp))
        for i,rows in enumerate(pool.map(lambda r:replay(r,exe),schedule())):
            if i==0:
                w=csv.DictWriter(fp,list(rows[0])+['core'],lineterminator='\n')
                w.writeheader()
                digest=sha(core.read_bytes())
            w.writerows([dict(**q,core=digest)for q in rows])
            fp.flush()
            if (i+1)%12==0:print((i+1)*9,'of 864',flush=True)

if __name__=='__main__':run(*map(Path,sys.argv[1:]))
