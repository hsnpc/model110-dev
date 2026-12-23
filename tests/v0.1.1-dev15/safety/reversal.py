"""Paired faults and genuine second turns around an amplitude minimum or vibrato extremum."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import sys, os, subprocess, io
import numpy as np
from legacy import save,file_hash
from mirror import settle,digest

KINDS=('clean','shallow','deep','tremolo','swap','crest','trough')
PATHS=('steady','hold','return','continue')

def schedule():
    for i,hz in enumerate((46.12,60.649,89.88,132.6,163.518,165.783,196.52,253.18,
                           361.733,493.196,708.143,1082.43)):
        rate=(44100,48000)[i%2]
        ref=(390.,437.6,490.,415.,442.,471.3)[i%6]
        start=.691+.008*(i%4)
        voices=3 if i in (3,5,6,10) else 2
        for dominant in ('lower','upper'):
            for kind in KINDS:
                yield dict(source=i,dominant=dominant,kind=kind,hz=hz,rate=rate,ref=ref,
                           voices=voices,mode=('standard','prostrong','basic')[i%3],
                           route='pickup' if i in (2,7,10) else 'mic',
                           lead=round((.315+(i%9)*.00263)*rate),phase=.181+.369*i,
                           gap=min(.013*hz,(.8176,1.72,2.555,4.71)[i%4]),
                           turn=start,duration=(.075,.105,.14)[i%3],
                           first=(-1 if i%2 else 1)*(3,10,20,5,12)[i%5],
                           depth=(7.,14.,19.)[i%3],vibrato=(3.71,4.92,6.32,5.27)[i%4])


def render(r,path):
    hz,rate,n,t0,d=r['hz'],r['rate'],r['voices'],r['turn'],r['duration']
    t=np.arange(-r['lead'],round((t0+d+.54)*rate))/rate
    first=np.clip((t-(t0-.265))/.135,0.,1.)*r['first']
    leg=np.clip((t-t0)/d,0.,1.)*r['first']
    command={'steady':np.zeros_like(t),'hold':first,'return':first-2*leg,'continue':first+leg}[path]
    kind=r['kind']
    center=t0+d*.74
    sign={'crest':1.,'trough':-1.}.get(kind,0.)
    omega=2*np.pi*r['vibrato']
    vibrato=r['depth']*sign*np.cos(omega*(t-center))*np.clip((t-.12)/.1,0,1)
    shape=np.exp(-.5*((t-center)/.037)**2)
    detune=np.exp2((command+vibrato)/1200)
    spacing=(np.arange(n)-(n-1)/2)*r['gap']
    phase=2*np.pi*(np.cumsum(hz*detune)/rate+spacing[:,None]*(t-center)+np.arange(n)[:,None]/n)+r['phase']
    balance=np.linspace(1.,(.32,.62,.91)[r['source']%3],n)
    if r['dominant']=='upper':balance=balance[::-1]
    x=np.zeros_like(t)
    for k in range(1,9):
        if k*(hz+r['gap'])*1.06>.4*rate:break
        gain=(1.+(.83 if k%2 else -.83)*shape) if kind=='swap' else 1.
        x+=np.sum(balance[:,None]*np.sin(k*phase+.037*k*k),axis=0)*gain/k**1.18
    if kind in ('shallow','deep'):
        x*=1.-(.43 if kind=='shallow' else .965)*shape
    if kind=='tremolo':x*=1.-.72*(.5+.5*np.cos(2*np.pi*6.3*(t-center)))
    x*=.16/n*np.exp(-.24*t)*np.clip(t/.012,0.,1.)
    assert np.max(abs(x))<1.
    return x.astype('<f4'),t,command,vibrato


def capture(q,exe,core):
    rows,frames=[],[]
    for path in PATHS:
        pcm,t,command,vibrato=render(q,path)
        payload=pcm.tobytes()
        cmd=[exe,str(q['rate']),str(q['ref']),q['mode'],q['route']]
        raw=subprocess.check_output(cmd,input=payload)
        a=np.loadtxt(io.BytesIO(raw),delimiter=',')
        assert a.shape[1]==30 and np.isfinite(a).all()
        time=(a[:,0]-q['lead'])/q['rate']
        x=time-q['turn']
        y=1200*np.log2(np.maximum(a[:,2],1.)/q['hz'])
        if path=='hold':
            prefix=pcm[t<=q['turn']]
            prior=a[x<=0]
        if path in ('return','continue'):
            np.testing.assert_array_equal(prefix,pcm[t<=q['turn']])
            np.testing.assert_array_equal(prior,a[x<=0])
        rows.append(dict(**q,path=path,core=core,pcm=digest(payload),stream=digest(raw),
                         labels=digest(np.delete(a,2,axis=1).tobytes()),n=len(a)))
        for i in range(len(a)):
            if -.395<=x[i]<=q['duration']+.5:
                frames.append(dict(source=q['source'],dominant=q['dominant'],kind=q['kind'],path=path,
                                   hop=i+1,x=x[i],target=a[i,3],tracked=int(a[i,1]),observed=y[i],
                                   command=np.interp(time[i],t,command),vibrato=np.interp(time[i],t,vibrato)))
    return rows,frames


def run(folder,arm,app,archive):
    core=file_hash(archive)
    with TemporaryDirectory() as temp,ThreadPoolExecutor(int(os.environ.get('JOBS',2)))as pool:
        exe=settle.c.driver(app,archive,Path(temp))
        rows,frames=[],[]
        for z,f in pool.map(lambda q:capture(q,exe,core),schedule()):
            rows.extend(z)
            frames.extend(f)
            if len(rows)%112==0:print(arm,len(rows),'of 672',flush=True)
    assert len(rows)==672 and len({r['pcm']for r in rows})==672
    save(folder/(arm+'.csv'),rows)
    save(folder/(arm+'-frames.csv'),frames)

if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2],*map(Path,sys.argv[3:]))
