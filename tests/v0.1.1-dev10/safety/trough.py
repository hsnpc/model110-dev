"""Matched carrier cancellations with known detuning and a separately moving upper partial."""
import csv
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import numpy as np
from boundary import save, sha, MODES

TROUGH=.78
SHAPES=('reed','strings','tricord','weak_root')
RATIOS=(.45,.85,1.)
TIMES=(-.18,0.,.18)
PITCHES=[(390.,31, 49.7,.25),(490.,42,-36.2,-1.),(432.,52,18.1,3.),
         (415.,64,-55.6,-5.),(437.6,70,22.3,10.),(465.,86,-43.7,-20.)]


def plans():
    for seed,(ref,midi,off,amount) in enumerate(PITCHES):
        sr=[48000,44100][seed%2]
        center=ref*np.exp2((midi-69)/12+off/1200)
        lead=round(sr*(.27+.02381*seed/6))
        t=np.arange(-lead,round(sr*1.76))/sr
        # Offsets stay constant in Hz. Phases between voices are the same
        # on the moving and stationary arms, even for a large common turn.
        gap=min(center*(.004+.0005*(seed%3)),2.65)
        for scene in SHAPES:
            if scene=='tricord':
                offsets=np.array([-gap,0.,gap])
                phase0=np.array([-np.pi,0.,np.pi])
            else:
                offsets=np.array([-.5*gap,.5*gap])
                phase0=np.array([0.,np.pi])
            for ratio in RATIOS:
                weights=np.array([1.,ratio]) if len(offsets)==2 else np.array([.5*ratio,1.,.5*ratio])
                phase=phase0[:,None]+2*np.pi*offsets[:,None]*(t-TROUGH)
                env=np.abs(np.sum(weights[:,None]*np.exp(1j*phase),axis=0))/sum(weights)
                floor=env[lead+round(sr*TROUGH)]
                assert np.min(env)>=floor-1e-10
                assert abs(floor-(1-ratio)/sum(weights))<1e-10
                program=[('still',0.,False),('false_upper',0.,True)]
                for dt in TIMES:
                    program.extend([('turn',dt,False),('turn_upper',dt,True)])
                for action,dt,upper in program:
                    midpoint=TROUGH+dt
                    begin=midpoint-.085
                    stop=midpoint+.085
                    move=(amount if action.startswith('turn') else 0.)*np.clip((t-begin)/(stop-begin),0.,1.)
                    base=center*np.exp2(move/1200.)
                    y=np.zeros_like(t)
                    harmonic=2 if seed%2==0 else 3
                    for k in range(1,9):
                        if k*center>=.43*sr: break
                        stretch=1.+(k*k-1)*(.00006 if scene in ('strings','tricord') else 0.)
                        amp=k**(-.89 if scene=='reed' else -1.18)
                        if scene=='weak_root' and k==1: amp*=.025
                        if scene=='reed' and k%2==0: amp*=.35
                        decay=.04 if scene=='reed' else .42+.075*k
                        freq=k*stretch*base
                        if upper and k==harmonic:
                            spur=-np.sign(amount)*18*np.interp(t,[TROUGH-.20,TROUGH-.02,TROUGH+.08,TROUGH+.26],[0,1,1,0])
                            freq=freq*np.exp2(spur/1200.)
                        carrier=np.cumsum(freq)*(2*np.pi/sr)+.57*k*seed
                        for w,p in zip(weights,phase,strict=True):
                            y+=w*amp*np.exp(-decay*t)*np.sin(carrier+k*stretch*p)
                    y*=.22*(1.-np.exp(-np.maximum(t,0.)/.008))/sum(weights)
                    assert np.max(abs(y))<1.
                    pcm=y.astype('<f4').tobytes()
                    meta=dict(seed=seed,scene=scene,ratio=ratio,rate=sr,ref=ref,nominal=center,off=off,
                              lead=lead,gap_hz=gap,root_floor=floor,action=action,
                              delta=amount if action.startswith('turn') else 0.,
                              offset_ms=round(1000*dt),upper=harmonic if upper else 0,pcm=sha(pcm))
                    yield meta,pcm


def capture(exe,path,generate=plans,expected=1728):
    def render(task):
        p,pcm=task
        for_mode=[]
        for m in MODES:
            raw=subprocess.check_output([exe,str(p['rate']),str(p['ref']),m,'direct','0'],input=pcm)
            a=np.loadtxt(io.BytesIO(raw),delimiter=',')
            assert np.isfinite(a).all() and a.shape[1]==39
            labels=a[:,[0,1,2,3,4,7,8,9,10]]
            ti=(a[:,0]-p['lead'])/p['rate']
            c=np.where(a[:,4]==1,1200*np.log2(np.maximum(a[:,5],1.)/p['nominal']),np.nan)
            meta=dict(p,mode=m,stream=sha(raw),labels=sha(labels.tobytes()),rings=sha(a[:,11:].tobytes()))
            for_mode.append((meta,ti,c))
        return for_mode
    path.parent.mkdir(exist_ok=True,parents=True)
    with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
        data=[]
        for i,group in enumerate(pool.map(render,generate())):
            data+=group
            if i%48==47:print('cancellation probes completed',len(data),flush=True)
    assert len(data)==expected
    save(path.with_suffix('.csv'),[m for m,t,y in data])
    np.savez_compressed(path.with_suffix('.npz'),*[np.stack([t,y]) for m,t,y in data])


if __name__=='__main__':
    capture(Path(sys.argv[1]),Path(sys.argv[2]))
