"""Exercise stopped and moving notes while changing one overtone independently."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.signal import butter, sosfiltfilt, hilbert

D = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(D/'tests/motion9/recorded'))
import run as short

MODES=('standard','prostrong','basic')
SOURCES=('1d8652cf','198e6c53','705f8bf4')
SHIFTS=(.5,.9,.99,1.,1.01,1.1,1.5,2.5)
SHAPE=[(0.,0.),(.25,0.),(.44,-20.),(.58,-20.),(.80,12.),(1.1,12.)]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def save(p,rows):
    if not rows:
        return
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def envelope(t):
    u=np.clip((t-.33)/.05,0,1)
    v=np.clip((.72-t)/.06,0,1)
    return np.sin(.5*np.pi*u*v)**2


def recorded(audio):
    bank={r['id']:r for r in short.read(audio/'catalog.csv')}
    for name in SOURCES:
        z=bank['ext_chromaticharmonica_084_'+name]
        x,up,rate=short.load(z,audio)
        assert rate==44100
        hz=440.*np.exp2((int(z['midi'])-69)/12)
        dry=short.render(up,rate,[(0.,0.),(1.1,0.)])[0]
        y,t,m,clock=short.render(up,rate,SHAPE)
        gt,g=short.source_reference(x,rate,z)
        guide=short.interpolate(gt,g,clock)+m
        analytic={}
        for k in (2,3):
            sos=butter(6,[hz*(k-.24),hz*(k+.24)],fs=rate,btype='bandpass',output='sos')
            analytic[k]=hilbert(sosfiltfilt(sos,y))
        for align in (0,13):
            pad=round(1050*align/27)
            fixed=dict(source=name,scene='recorded',align=align,sr=rate,ref=440.,hz=hz,lead=short.LEAD+pad/rate)
            for k,d in [(0,0.)]+[(k,sign*mag) for k in (2,3) for mag in SHIFTS for sign in (-1,1)]:
                signal=y
                if k:
                    # Integrate a small offset only on the isolated upper band.
                    # Its phase is continuous after the offset returns to zero.
                    hz_diff=hz*k*np.exp2(m/1200)*np.expm1(np.log(2)*d*envelope(t)/1200)
                    radians=np.cumsum(hz_diff)*(2*np.pi/rate)
                    signal=y+np.real(analytic[k]*np.expm1(1j*radians))
                assert abs(signal).max()<1
                yield dict(fixed,order=k,shift=d),np.pad(signal.astype('<f4'),(pad,0)),t,guide,guide,m,clock,np.pad(dry,(pad,0))


def generated():
    # A paired stationary control has the same two frequencies, phases and
    # strength ratio as its moving counterpart. Their first near-null is
    # aligned explicitly near the first or the second turn.
    for i in range(6):
        sr=(44100,48000)[i%2]
        ref=(390.,442.,490.,437.7,415.,462.3)[i]
        hz=ref*np.exp2(((69,82,88,75,86,78)[i]-69)/12+(9.3,-10.7,6.3,-8.4,13.2,-12.5)[i]/1200)
        pad=round(sr*(.35+.0238*i/6))
        t=np.arange(-pad,round(1.1*sr))/sr
        for scene in ('fixed_pair','moving_pair','vibrato','solo','opposed'):
            two=scene.endswith('pair')
            gap=(1.93,3.51,4.6)[i%3]
            amp=np.array([1.,(.7,.94,1.)[i%3]]) if two else np.ones(1)
            carrier=np.array([hz-gap*.5,hz+gap*.5]) if two else np.array([hz])
            mod=(-1 if i%2==0 else 1)*np.interp(t,*zip(*SHAPE))
            if scene=='fixed_pair':mod=np.zeros_like(t)
            if scene=='vibrato':mod=14.*np.sin(2*np.pi*(3.2+i*.61)*t+.7*i)
            f=carrier[:,None]*np.exp2(mod/1200.)
            phase=np.cumsum(f,axis=1)*(2*np.pi/sr)
            if two:
                idx=pad+round(sr*(.44,.58,.80)[i%3])
                phase[1]+=phase[0,idx]+np.pi-phase[1,idx]
            bound=1200*np.log2(carrier/hz)
            for delta in (0.,-2.5,-1.,1.,2.5):
                order=2+i%2
                y=0.
                for k,weight in enumerate([1.,.086,.064,.015],1):
                    p=k*phase+.33*i*k
                    if order==k:
                        discrepancy=delta*envelope(t)
                        if scene=='opposed':discrepancy-=2*mod
                        p=p+k*np.cumsum(f*np.expm1(np.log(2)*discrepancy/1200),axis=1)*(2*np.pi/sr)
                    y+=weight*np.sum(amp[:,None]*np.sin(p),axis=0)
                y*=.22/len(f)*np.exp(-.3*t)*(1-np.exp(-np.maximum(t,0)/.007))
                plan=dict(source=f'seed{i}',scene=scene,align=i,sr=sr,ref=ref,hz=hz,lead=pad/sr,order=order,shift=delta)
                yield plan,y.astype('<f4'),t,mod+bound.min(),mod+bound.max(),mod,t,None


def run(exe,p,pcm,mode):
    raw=subprocess.check_output([exe,str(p['sr']),str(p['ref']),mode,'direct','0'],input=pcm.tobytes())
    a=np.loadtxt(io.BytesIO(raw),delimiter=',')
    assert np.isfinite(a).all() and a.shape[1]==39
    ti=a[:,0]/p['sr']-p['lead']
    y=np.where(a[:,4]==1,1200*np.log2(np.maximum(a[:,5],1.)/p['hz']),np.nan)
    return ti,y,sha(raw),sha(a[:,np.r_[0:5,7:11]].tobytes()),sha(a[:,11:].tobytes())


def record(args):
    args.work.mkdir(parents=True,exist_ok=True)
    roster=list(recorded(args.audio))+list(generated())
    assert len(roster)==348
    cache={}
    for p,_,t,lo,hi,m,clock,dry in roster:
        if dry is None or p['order']:continue
        for mode in MODES:
            k=p['source'],p['align'],mode
            cache[k]=run(args.baseline,p,dry,mode)
    def task(pack):
        p,pcm,t,lo,hi,m,clock,dry=pack
        results=[]
        for mode in MODES:
            ti,y,s,h,r=run(args.player,p,pcm,mode)
            a,b,move=[np.interp(ti,t,x) for x in (lo,hi,m)]
            base=np.zeros_like(ti)
            raw=''
            if dry is not None:
                u,x,raw,*_=cache[p['source'],p['align'],mode]
                base=short.interpolate(u,x,np.interp(ti,t,clock))
            meta=dict(**p,mode=mode,pcm=sha(pcm.tobytes()),dry=raw,stream=s,labels=h,rings=r)
            results.append((meta,np.stack((ti,y,a,b,move,base))))
        return results
    data=[]
    with ThreadPoolExecutor(args.jobs) as pool:
        for j,res in enumerate(pool.map(task,roster)):
            data.extend(res)
            if j%50==0:print('completed',3*(j+1),flush=True)
    rows,frames=zip(*data)
    save(args.work/(args.build+'.csv'),rows)
    np.savez_compressed(args.work/(args.build+'.npz'),*frames)
    print('recorded',len(rows),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('audio','player','baseline','work'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--build',choices=('dev9','dev10'),required=True)
    p.add_argument('--jobs',type=int,default=int(os.getenv('JOBS','2')))
    record(p.parse_args())
