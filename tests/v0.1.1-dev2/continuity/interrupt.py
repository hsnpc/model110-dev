"""Interrupt a known live correction instead of waiting for the normal end of a turn."""
import argparse
import csv
import io
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from probe import REF, compile_driver, signal, sha, save

EVENTS=('mute','same','down2','up2','octave','drop_octave')
OFFSETS=(.0015,.012,.021)

def inputs():
    with (REF/'changed.csv').open() as f:
        # Start at the first actual correction on clean and beating reversals.
        starts={}
        for z in csv.DictReader(f):
            if z['scene'] in ('beat_after','after_turn'):
                key=(z['scene'],int(z['seed']),z['mode'])
                starts.setdefault(key,float(z['seconds']))
    assert len(starts)==8
    for (scene,i,mode),start in starts.items():
        data,sr,root,ref,t,c=signal(i,scene)
        for offset in OFFSETS:
            k=int(round((start+offset)*sr))
            for evt,semitones in zip(EVENTS,(0,0,-2,2,12,-12),strict=True):
                y=np.frombuffer(data,dtype='<f4').copy()
                s=t[k:]-t[k]
                hz=root*np.exp2(c[k]/1200+semitones/12)
                angle=2*np.pi*hz*s+1.94
                tone=sum(weight*np.sin(order*angle+.07*i*order)
                         for order,weight in enumerate((1.,.5,.29,.18,.07),1) if hz*order<.44*sr)
                y[k:]=0 if evt=='mute' else .145*tone*np.minimum(1,s/.001)*np.exp(-1.3*s)
                assert np.max(abs(y))<1.
                yield dict(scene=scene,seed=i,mode=mode,start=start,delay_ms=round(offset*1000,2),
                           event=evt,sample=k,sr=sr,ref=ref,hz=hz,pcm=sha(y.tobytes())),y.tobytes()
def record(app,core):
    frames=[]
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        play=compile_driver(app,core,Path(tmp))
        for z,y in inputs():
            output=subprocess.check_output([play,str(z['sr']),str(z['ref']),z['mode'],'mic',str(z['hz'])],input=y)
            a=np.loadtxt(io.BytesIO(output),delimiter=',')
            assert np.isfinite(a).all()
            rows.append(z)
            frames.append(a)
    return rows,np.stack(frames)

def score(z,a,b):
    assert a.shape==b.shape and np.array_equal(a[:,np.r_[0:5,7:39]],b[:,np.r_[0:5,7:39]])
    dt=(a[:,0]-z['sample'])*1e3/z['sr']
    change=a[:,5]!=b[:,5]
    before=np.flatnonzero(dt<0)
    assert change[before[-1]]
    result=dict(z)
    result.update(post_changed=sum(change&(dt>=0)),late_changed=sum(change&(dt>=70)),
                  last_change_ms=round(dt[change][-1],3))
    for version,data in (('dev1',a),('dev2',b)):
        voiced=data[:,4]==1
        error=abs(1200*np.log2(np.maximum(data[:,5],1)/z['hz']))
        valid=(~voiced if z['event']=='mute' else (voiced & (error<=50))) & (dt>=0)
        first=np.flatnonzero(valid[:-2]&valid[1:-1]&valid[2:])
        result[version+'_ms']=round(dt[first[0]+2],3) if first.size else ''
        win=(dt>=120)&(dt<450)
        result[version+'_miss']=sum(win&~valid)
        result[version+'_outside5']=sum(win&voiced&(error>5)) if z['event']!='mute' else ''
        result[version+'_sha']=sha(data.astype('<f8').tobytes())
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('app','core','out'): p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--baseline',action='store_true')
    p.add_argument('--reference',type=Path,default=REF)
    opt=p.parse_args()
    opt.out.mkdir(parents=True,exist_ok=True)
    keys,candidate=record(opt.app,opt.core)
    if opt.baseline:
        save(opt.out/'interrupt-input.csv',keys)
        np.savez_compressed(opt.out/'interrupt-reference.npz',frames=candidate)
    else:
        base=np.load(opt.reference/'interrupt-reference.npz')['frames']
        with (opt.reference/'interrupt-input.csv').open() as f:
            assert list(csv.DictReader(f))==[{k:str(v) for k,v in row.items()} for row in keys]
        results=[score(z,a,b) for z,a,b in zip(keys,base,candidate,strict=True)]
        save(opt.out/'interrupt.csv',results)
        print('Verified',len(results),'active handoff interruptions.')
        for e in EVENTS:
            group=[v for v in results if v['event']==e]
            print(e, len(group),sum(row['post_changed'] for row in group),
                  sum(row['late_changed'] for row in group),
                  sum(row['dev1_ms']!=row['dev2_ms'] for row in group),
                  sum(row['dev1_miss'] for row in group),sum(row['dev2_miss'] for row in group))
