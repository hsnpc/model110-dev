"""Independent stress checks for stationary motion, re-strikes and route isolation."""
import argparse
import csv
import hashlib
import io
import os
from pathlib import Path
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np

HERE = Path(__file__).resolve().parent
REF = HERE.parents[2]/'validation/v0.1.1-dev2/continuity'
MODES=('standard','prostrong','basic')
SCENES=('sustain','after_turn','same_again','up_octave','new_step','fall_silent',
        'beat_only','beat_after','vibrato','waver','phase_reset','false_attack')
START=.56
STOP=1.12
IMPACT=1.32

def signal(i,scene):
    sr=(44100,48000)[i%2]
    ref=(390,415,442,490,433.7,456.3)[i%6]
    midi=(53,60,69,75,82,88,96,85,74,69,62,57)[i]
    root=ref*2**((midi-69)/12)
    off=(-11.3,8.1,1.8,-7.5)[i%4]
    t=np.arange(round(sr*1.82))/sr
    sign=1 if i%4<2 else -1
    turn=sign*np.interp(t,[START,.76,.9,STOP],[0,-20,-20,12])
    c=turn.copy()
    if scene in ('sustain','beat_only','vibrato','waver','phase_reset','false_attack'): c[:]=0
    if scene in ('vibrato','waver'):
        rate=(4.2,6.1,5.3,7.0)[i%4] if scene=='vibrato' else (1.9,2.2,2.7,3.1)[i%4]
        c+=sign*17*np.sin(2*np.pi*rate*np.maximum(t-.39,0))
    start=np.maximum(t-.18,0)
    amp=np.minimum(1,start/.008)*np.exp(-.35*start)
    if scene=='fall_silent': amp[t>=IMPACT]=0
    reset=scene in ('same_again','new_step','up_octave','phase_reset','false_attack')
    if reset:
        second=np.maximum(t-IMPACT,0)
        if scene!='phase_reset':
            amp=np.where(t>=IMPACT,1.65*np.minimum(second/.001,1)*np.exp(-2*second),amp)
        if scene=='up_octave': c[t>=IMPACT]+=1200
        if scene=='new_step': c[t>=IMPACT]+=sign*200
    f=root*np.exp2((off+c)/1200)
    phase=np.cumsum(f)*2*np.pi/sr
    if reset: phase[t>=IMPACT]+=2.5
    sep=(1.3,2.1,3.7,5.1)[i%4]
    beat=scene in ('beat_only','beat_after')
    tracks=((-1,1.),(1,(1.,.86,.94)[i%3])) if beat else ((0,1.),)
    y=np.zeros_like(t)
    for branch,level in tracks:
        angle=phase+branch*(np.pi*sep*(t-IMPACT)+np.pi/2)
        for k,weight in enumerate((1.,.44,.24,.17,.08),1):
            if root*k<sr*.435:
                y+=level*weight*np.sin(k*angle+.13*i*k)
    y*=.088*amp
    if scene=='false_attack':
        y+=.035*np.random.default_rng(i).normal(size=len(y))*np.exp(-140*abs(t-IMPACT))
    data=y.astype('<f4').tobytes()
    assert max(abs(y))<1.
    return data,sr,root,ref,t,c+off

def sha(x):
    return hashlib.sha256(x).hexdigest()

def compile_driver(app,core,out):
    exe=out/'continuity'
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-Wall','-Wextra','-Werror',
                    '-I'+str(app/'app/src/main/cpp'),HERE/'driver.cpp',core,'-pthread','-o',exe],check=True)
    return exe

def capture(exe,key):
    i,scene,mode,route=key
    data,sr,f,ref,t,c=signal(i,scene)
    result=subprocess.check_output([exe,str(sr),str(ref),mode,route,str(f)],input=data)
    rec=np.loadtxt(io.BytesIO(result),delimiter=',')
    assert np.isfinite(rec).all() and rec.shape[1]==39
    u=rec[:,0]/sr
    valid=rec[:,4]==1
    y=1200*np.log2(np.maximum(rec[:,5],1)/f)
    assert np.max(abs((y-1200*np.log2(np.maximum(rec[:,7],1)/f)-rec[:,6])[valid]),initial=0)<1e-6
    e=abs(y-np.interp(u,t,c))
    after=u>=IMPACT
    caught=np.flatnonzero(after & valid & (e<50))
    late=valid & (u>=STOP+.10) & (u<IMPACT)
    watch=(u>=IMPACT+.12)&(u<IMPACT+.45)
    score=dict(seed=i,scene=scene,mode=mode,route=route,rate=sr,ref=ref,root=round(f,6),
               pcm=sha(data),stream=sha(result),rows=len(u),late_n=sum(late),
               late_over5=sum(late&(e>5)),post_n=sum(watch),post_missing=sum(watch&~valid),
               post_wrong=sum(watch&valid&(e>50)),post_over5=sum(watch&valid&(e>5)),
               first_ms=round((u[caught[0]]-IMPACT)*1e3,3) if caught.size else '')
    return score,rec

def save(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,rows[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def main(opt):
    keys=[(i,s,m,'mic') for i in range(12) for s in SCENES for m in MODES]
    keys.extend((i,'after_turn',m,k) for i in range(12) for m in MODES
                for k in ('locked','preset','pickup','split','reset'))
    out=opt.out
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        exe=compile_driver(opt.app,opt.core,Path(tmp))
        with ThreadPoolExecutor(opt.jobs) as pool:
            data=list(pool.map(lambda k:capture(exe,k),keys))
    by_key=dict(zip(keys,data))
    resets=[]
    for i,s,m,k in keys:
        if k=='split':
            assert by_key[i,s,m,k][0]['stream']==by_key[i,s,m,'mic'][0]['stream'],(i,s,m,k)
        if k=='reset':
            # The original engine and a newly created instance disagree on
            # an early onset in dev1. Freeze that entire difference mask
            # and require dev2 to match, including the callback positions.
            a,b=by_key[i,s,m,k][1],by_key[i,s,m,'mic'][1]
            rows_changed=np.flatnonzero(np.any(a!=b,axis=1))
            resets.append(dict(seed=i,mode=m,changed=len(rows_changed),
                samples=' '.join(str(int(a[j,0])) for j in rows_changed),
                reset_and_new=sha(a[rows_changed].tobytes()+b[rows_changed].tobytes())))
    if opt.baseline:
        save(out/'reset-dev1.csv',resets)
    else:
        save(out/'reset-dev2.csv',resets)
        assert (out/'reset-dev2.csv').read_bytes()==(opt.reference/'reset-dev1.csv').read_bytes()
    rows=[a for a,b in data]
    native=np.concatenate([b for a,b in data])
    name='baseline' if opt.baseline else 'candidate'
    save(out/(name+'.csv'),rows)
    if opt.baseline:
        np.savez_compressed(out/'baseline.npz',native=native)
        return
    base=list(csv.DictReader((opt.reference/'baseline.csv').open()))
    other=np.load(opt.reference/'baseline.npz')['native']
    assert native.shape==other.shape
    changed=native.view('u8')!=other.view('u8')
    assert not np.any(changed[:,np.r_[0:5,7:39]])
    changes=[]
    summaries={}
    j=0
    for old,new in zip(base,rows,strict=True):
        for key in ('seed','scene','mode','route','rate','ref','pcm','rows'):
            assert old[key]==str(new[key])
        idx=np.flatnonzero(changed[j:j+new['rows'],5])
        assert (old['stream']!=new['stream']) == bool(len(idx))
        scene=new['scene'] if new['route']=='mic' else new['route']
        if scene in ('locked','preset','pickup'):
            assert not len(idx)
        r=summaries.setdefault(scene,dict(scene=scene,n=0,changed=0,frames=0,changed_frames=0,after_impact=0))
        r['n']+=1
        r['frames']+=new['rows']
        r['changed_frames']+=len(idx)
        r['changed']+=bool(len(idx))
        for key in ('late_over5','post_missing','post_wrong','post_over5'):
            for k,q in [('dev1',old),('dev2',new)]:
                col=key+'_'+k
                r[col]=r.get(col,0)+int(q[key])
        for h in idx:
            ts=native[j+h,0]/new['rate']
            r['after_impact']+=int(ts>=IMPACT)
            changes.append(dict(scene=scene,seed=new['seed'],mode=new['mode'],frame=h,
                                seconds=round(ts,6),prev=other[j+h,6],now=native[j+h,6]))
        j+=new['rows']
    assert j==len(native)
    save(out/'changed.csv',changes)
    save(out/'summary.csv',list(summaries.values()))
    print('Verified',len(keys),'trials,',j,'frames and',len(changes),'changed observations.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('app','core','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--reference',type=Path,default=REF)
    p.add_argument('--baseline',action='store_true')
    p.add_argument('--jobs',type=int,default=1)
    main(p.parse_args())
