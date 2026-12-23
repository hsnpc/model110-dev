"""Additional paired low-register trials with known fundamental trajectories.

A constant pitch can have a deep beat notch. A moving pitch may pass
through the notch or reverse nearby. Score both sides and both build
outputs at exactly the same input callback, without an arrival mask.
"""
import csv, os, sys, io, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from bass import compile_driver, sha, MODES, save

def render(seed, scene):
    rng = np.random.default_rng(9811420+seed)
    sr = (44100,48000)[seed%2]
    ref = (390,412.1,438.7,467.5,490)[seed%5]
    f = rng.uniform(32,134)
    pause = rng.uniform(.75,1.01)
    span = rng.uniform(.12,.31)
    when = pause + rng.uniform(-.065,.065)
    amplitude = (.4,.7,1.2,3.8,8.5,17.5)[seed%6] * (-1 if (seed//2)%2 else 1)
    t=np.arange(round((pause+.86)*sr))/sr
    notch = 1 - rng.uniform(.67,.985)*np.exp(-((t-when)/.084)**2)
    move=np.clip((t-pause+span)/span,0,1)
    if scene in ('still','beating'):
        move*=0
    if scene=='reverse':
        move=move-1.4*np.clip((t-pause+.5*span)/(.5*span),0,1)
    truth=move*amplitude
    phase=np.cumsum(f*np.exp2(truth/1200))*(2*np.pi/sr)
    stiffness=rng.uniform(.002,.085)
    spread=rng.uniform(.5,3.6)
    weight=rng.uniform(.62,.985)
    wave=np.zeros_like(t)
    for k,amp in enumerate((rng.uniform(.003,.12),1.,.36,.24,.18,.11,.07,.05),1):
        carrier=k*phase*np.exp2(stiffness*(k*k-1)/1200) + rng.uniform(-np.pi,np.pi)
        line=np.cos(carrier)
        if scene in ('beating','mixed'):
            offset=k*np.pi*spread*(t-when)+np.pi/2
            line=(np.cos(carrier-offset)+weight*np.cos(carrier+offset))/(1+weight)
        wave+=amp*line*np.exp(-k*t*rng.uniform(.01,.06))
    wave*=np.clip((t-rng.uniform(.05,.11))/.01,0,1)*np.exp(-t*rng.uniform(.24,1.03))
    if scene!='beating': wave*=notch
    pcm=(.16*wave).astype('<f4').tobytes()
    return pcm,sr,ref,f,t,truth,when,pause

def replay(pair):
    seed,scene,mode=pair
    payload,sr,ref,f,t,c,dip,stop=render(seed,scene)
    route=('mic','pickup')[(seed//3)%2]
    frames=[];row=dict(seed=seed,scene=scene,mode=mode,sr=sr,ref=ref,route=route,hz=f,
                       step=c[-1],dip=dip,stop=stop,pcm=sha(payload))
    for i,exe in enumerate(exes):
        raw=subprocess.check_output([exe,str(sr),str(ref),mode,route,str(f)],input=payload)
        a=np.loadtxt(io.BytesIO(raw),delimiter=',')
        assert np.isfinite(a).all()
        frames.append(a)
        row[('dev12','dev13')[i]]=sha(raw)
    x,y=frames
    np.testing.assert_array_equal(np.delete(x,[5,6],axis=1),np.delete(y,[5,6],axis=1))
    ix=x[:,0]/sr
    truth=np.interp(ix,t,c)
    voiced=x[:,4]==1
    pitch=np.array([1200*np.log2(np.maximum(.01,a[:,5])/f) for a in frames])
    errors=pitch-truth
    changed=x[:,5]!=y[:,5]
    row['changed']=int(changed.sum())
    row['frames']=len(x)
    row['max_c']=float(np.max(np.abs(pitch[0]-pitch[1])))
    for name,where in [('full',ix>=.18),('dip',np.abs(ix-dip)<=.09),
                       ('tail',(ix>=stop+.1)&(ix<=stop+.60))]:
        use=where&voiced
        row[name+'_missing']=int((where&~voiced).sum())
        row[name+'_valid']=int(use.sum())
        for tag,v in zip(('dev12','dev13'),errors):
            prefix=name+'_'+tag+'_'
            inside=use&(abs(v)<=1)
            bad=use&~inside
            row[prefix+'over1']=int(bad.sum())
            row[prefix+'over5']=int((use&(abs(v)>5)).sum())
            row[prefix+'run1']=int(np.any(bad[:-2]&bad[1:-1]&bad[2:]))
            row[prefix+'abs']=float(abs(v[use]).sum())
            row[prefix+'step5']=int(np.sum((abs(np.diff(v))>5)&use[1:]&use[:-1]))
    edits=[]
    for j in np.flatnonzero(changed):
        edits.append(dict(seed=seed,scene=scene,mode=mode,j=j,ms=1000*(ix[j]-stop),
                    truth=truth[j],dev12_error=errors[0,j],dev13_error=errors[1,j],
                    delta_abs=abs(errors[1,j])-abs(errors[0,j])))
    return row,edits

if __name__=='__main__':
    out=Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=True)
    rows=[];edits=[];exes=[]
    scenes=('still','beating','move','mixed','reverse')
    with tempfile.TemporaryDirectory() as tmp:
        for i in ['12','13']:
            dest=Path(tmp)/i
            dest.mkdir()
            exes.append(compile_driver(Path(os.environ['APP'+i]),Path(os.environ['CORE'+i]),dest))
        with ThreadPoolExecutor(int(os.environ.get('JOBS','1'))) as pool:
            for row,changes in pool.map(replay,[(i,s,m) for i in range(24) for s in scenes for m in MODES]):
                rows.append(row);edits.extend(changes)
    save(out/'weak.csv',rows)
    if edits:save(out/'weak-edits.csv',edits)
    summary=[]
    for scene in scenes:
        group=[r for r in rows if r['scene']==scene]
        q=dict(scene=scene,n=len(group),frames=sum(r['frames'] for r in group),
            changed=sum(r['changed'] for r in group),max_c=max(r['max_c'] for r in group))
        for k in group[0]:
            if k.startswith(('full_','dip_','tail_')):q[k]=sum(r[k] for r in group)
        summary.append(q)
    save(out/'weak-summary.csv',summary)
    print('Verified',len(rows),'inputs and',len(edits),'edits.')
