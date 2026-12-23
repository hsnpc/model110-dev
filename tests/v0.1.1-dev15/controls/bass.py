"""True-pitch tests for fine adjustments on fading bass partials."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import io
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'v0.1.1-dev2/continuity'))
from probe import MODES, compile_driver, save, sha

SCENES = ('fixed', 'turn', 'split', 'dip')
ADJUSTMENTS = (0.25, -0.5, 1., -1., 2., -3., 5., -10., 20.)


def signal(seed, scene, blind):
    rng = np.random.default_rng((811032 if blind else 844702)+seed)
    sr = (44100,48000)[seed%2]
    ref = rng.uniform(390,490)
    f = rng.uniform(34,118)
    start = rng.uniform(.53,.69)
    stop = start+rng.uniform(.125,.265)
    t = np.arange(round(sr*(stop+1.16)))/sr
    env = np.clip((t-.08)/.008,0.,1.) * np.exp(-t*rng.uniform(.3,1.1))
    amp = 0. if scene=='fixed' else ADJUSTMENTS[seed%len(ADJUSTMENTS)]*(-1 if seed%2 else 1)
    bend = np.clip((t-start)/(stop-start),0.,1.)
    cents = amp*(0.5-0.5*np.cos(np.pi*bend))
    hz = f*np.exp2(cents/1200)
    # Both 2f components share the same turn. They straddle the physical
    # second order, with the deepest amplitude trough near the stop.
    sep = rng.uniform(0.85,2.8)
    depth = rng.uniform(0.77,1.)
    valley = stop+(-.052,0.,.048)[seed%3]
    if scene=='dip':
        env *= 1-.975*np.exp(-((t-valley)/.062)**2)
    alpha = rng.uniform(.002,.074)
    gains = [0.002,.85,1.,.66,.63,.40,.38,.33,.33,.30,.24,.21]
    y = np.zeros_like(t)
    for order, gain in enumerate(gains,1):
        stretch = np.exp2(alpha*(order*order-1)/1200)
        phase = np.cumsum(hz*order*stretch)*(2*np.pi/sr)+rng.uniform(-np.pi,np.pi)
        if order==2 and scene!='turn':
            angle = np.pi*sep*(t-valley)+np.pi/2
            line = .5*(np.sin(phase+angle)+depth*np.sin(phase-angle))
        else:
            line = np.sin(phase)
        y += gain*line*np.exp(-t*rng.uniform(.005,.085)*order)
    y *= env*rng.uniform(.012,.095)
    assert max(abs(y)) < 1.
    return y.astype('<f4').tobytes(),sr,ref,f,start,stop,t,cents,sep,depth,alpha


def run(job):
    exe,seed,scene,mode,blind = job
    data,sr,ref,f,start,stop,t,truth,sep,depth,alpha = signal(seed,scene,blind)
    raw = subprocess.check_output([exe,str(sr),str(ref),mode,'mic',str(f)],input=data)
    a = np.loadtxt(io.BytesIO(raw),delimiter=',')
    assert a.shape[1]==39 and np.isfinite(a).all()
    x = a[:,0]/sr
    voiced = a[:,4]==1
    y = 1200*np.log2(np.maximum(.01,a[:,5])/f)
    guide = np.interp(x,t,truth)
    err = abs(y-guide)
    watch = (x>=start-.10)&(x<stop+1.1)
    mask = watch & voiced
    pair = mask[1:]&mask[:-1]
    q = dict(seed=seed,scene=scene,mode=mode,blind=int(blind),sr=sr,ref=ref,hz=f,
             start=start,stop=stop,step=truth[-1],sep=sep,depth=depth,stretch=alpha,
             pcm=sha(data),stream=sha(raw),other=sha(a[:,np.r_[0:5,7:39]].tobytes()),
             scheduled=sum(watch),voiced=sum(mask),over5=sum(mask&(err>5)),
             abs_c=sum(err[mask]),peak_c=max(err[mask],default=''),
             jumps=sum(pair&(abs(np.diff(y)-np.diff(guide))>5)))
    for radius in (1,5):
        inside = voiced&(err<=radius)&(x>=stop)
        hits = np.where(inside[2:]&inside[1:-1]&inside[:-2])[0]+2
        q[f'arrive{radius}'] = round((x[hits[0]]-stop)*1000,5) if hits.size else ''
        for span in (500,1000):
            window = (x>=stop+.1)&(x<stop+.1+span/1e3)
            assert sum(window)>=span/24-1
            q[f'hold{radius}_{span}'] = int(inside[window].all())
    return q, a


def capture(args):
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        exe = compile_driver(args.app,args.core,Path(work))
        jobs = [(exe,i,scene,mode,args.blind) for i in range(args.n)
                for scene in SCENES for mode in MODES]
        with ThreadPoolExecutor(args.jobs) as pool:
            packed = list(pool.map(run,jobs))
    save(args.out,[row for row,a in packed])
    np.savez_compressed(args.out.with_suffix('.npz'),**{str(i):a for i,(row,a) in enumerate(packed)})
    print('Captured',len(packed),'streams')


def compare(args):
    files = (args.base,args.candidate)
    tables = [list(csv.DictReader(item.open())) for item in files]
    arrays = [np.load(item.with_suffix('.npz')) for item in files]
    changes,details = [], []
    for i,(a,b) in enumerate(zip(*tables,strict=True)):
        assert all(a[k]==b[k] for k in ('seed','scene','mode','blind','pcm','other','voiced'))
        x,y = [cache[str(i)] for cache in arrays]
        np.testing.assert_array_equal(np.delete(x,[5,6],axis=1),np.delete(y,[5,6],axis=1))
        changed = np.flatnonzero(x[:,5]!=y[:,5])
        assert bool(changed.size) == (a['stream']!=b['stream'])
        raw,sr,ref,f,start,stop,t,truth,*_ = signal(int(a['seed']),a['scene'],bool(int(a['blind'])))
        assert sha(raw)==a['pcm']
        row = {k:a[k] for k in ('seed','scene','mode','blind','pcm','other')}
        row.update(dev14=a['stream'],dev15=b['stream'],changed=len(changed))
        for metric in list(a)[list(a).index('scheduled'):]:
            row['dev14_'+metric]=a[metric]
            row['dev15_'+metric]=b[metric]
        changes.append(row)
        for j in changed:
            assert x[j,4]==1
            when=x[j,0]/sr
            guide=np.interp(when,t,truth)
            old,new=[1200*np.log2(z[j,5]/f) for z in (x,y)]
            details.append(dict(seed=a['seed'],scene=a['scene'],mode=a['mode'],blind=a['blind'],
                                sample=int(x[j,0]),after_ms=(when-stop)*1000,guide=guide,dev14=old,dev15=new,
                                old_error=old-guide,new_error=new-guide,delta_abs=abs(new-guide)-abs(old-guide)))
    args.out.parent.mkdir(parents=True,exist_ok=True)
    save(args.out,changes)
    if details:
        save(args.out.with_name(args.out.stem+'-frames.csv'),details)
    print('Paired',len(changes),'streams with',len(details),'changed readings')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('app','core','base','candidate','out'):
        p.add_argument('--'+arg,type=Path,required=(arg=='out'))
    p.add_argument('--n',type=int,default=18)
    p.add_argument('--jobs',type=int,default=2)
    p.add_argument('--blind',action='store_true')
    args=p.parse_args()
    (compare if args.candidate else capture)(args)
