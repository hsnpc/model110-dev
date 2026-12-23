"""Stationary companion-tone stress cases for partial weighting."""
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


def pair(i):
    kind = ('root', 'second', 'bright')[i//16]
    sr = (44100,48000)[i%2]
    sign = (1,-1)[(i//2)%2]
    rng = np.random.default_rng(7430033 + i//4)
    hz = rng.uniform(230.,530.) if kind=='bright' else rng.uniform(37.,100.)
    sep = sign*rng.uniform(8.,18.)
    ref = rng.uniform(390,490)
    off = rng.uniform(.06,.16)
    t = np.arange(round(1.86*sr))/sr - off
    y = np.zeros_like(t)
    # The main source keeps the same frequency and amplitude contour.
    # Only the companion's partial amplitudes change during the two swells.
    swell = np.exp(-((t-.62)/.16)**2)+.87*np.exp(-((t-1.22)/.24)**2)
    for k in range(1,9):
        low = (k==1 and kind=='root') or (k==2 and kind=='second')
        top = kind=='bright' and k>=4
        main = (1.0 if k==1 else .83/k) if kind=='bright' else 0.25
        if kind=='second' and k==1:
            main = .001
        phi, psi = rng.uniform(-np.pi,np.pi,2)
        y += main*np.sin(2*np.pi*hz*k*t+phi)
        if low or top:
            gain = (1.6 if low else .49)*swell
            y += gain*np.sin(2*np.pi*hz*np.exp2(sep/1200.)*k*t+psi)
    y *= .09*np.clip(t/.012,0.,1.)*np.exp(-.31*t)
    assert abs(y).max() < 1
    return y.astype('<f4').tobytes(),sr,ref,hz,sep,kind,off


def run(job):
    exe, i, mode = job
    pcm,sr,ref,hz,sep,kind,off = pair(i)
    out = subprocess.check_output([exe,str(sr),str(ref),mode,'mic',str(hz)],input=pcm)
    a = np.loadtxt(io.BytesIO(out),delimiter=',')
    assert a.shape[1]==39 and np.isfinite(a).all()
    t = a[:,0]/sr-off
    window = (t>=.3)&(t<1.66)
    active = window & (a[:,4]==1)
    linked = active[1:] & active[:-1]
    delta = 1200*np.log2(np.maximum(.001,a[:,5])/hz)
    error = abs(delta[active])
    steps = abs(np.diff(delta)[linked])
    outside = abs(delta[active]-np.clip(delta[active],min(0.,sep),max(0.,sep)))
    other = np.delete(a,(5,6),axis=1)
    row = dict(id=i,scene=kind,mode=mode,sr=sr,ref=ref,hz=hz,sep=sep,
               pcm=sha(pcm),stream=sha(out),other=sha(other.tobytes()),
               scheduled=sum(window),voiced=sum(active),abs_c=sum(error),
               over1=sum(error>1),over5=sum(error>5),outside=sum(outside),
               out5=sum(outside>5),step1=sum(steps>1),step5=sum(steps>5))
    return row, a


def capture(args):
    args.out.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as d:
        exe = compile_driver(args.app,args.core,Path(d))
        with ThreadPoolExecutor(args.jobs) as pool:
            out = list(pool.map(run, [(exe,i,mode) for i in range(48) for mode in MODES]))
    save(args.out,[a for a,b in out])
    np.savez_compressed(args.out.with_suffix('.npz'),**{str(i):b for i,(a,b) in enumerate(out)})


def compare(args):
    a,b = [list(csv.DictReader(p.open())) for p in (args.base,args.candidate)]
    sx,sy = [np.load(p.with_suffix('.npz')) for p in (args.base,args.candidate)]
    report, late, details = [], [], []
    for j,(u,v) in enumerate(zip(a,b,strict=True)):
        assert all(u[k]==v[k] for k in ('id','mode','other','pcm','scene'))
        x,y = sx[str(j)],sy[str(j)]
        np.testing.assert_array_equal(np.delete(x,[5,6],axis=1),np.delete(y,[5,6],axis=1))
        changed = x[:,5]!=y[:,5]
        assert np.all(y[changed,4]==1)
        row = {k:u[k] for k in ('id','scene','mode','sr','ref','hz','sep','pcm','other')}
        row.update(dev13=u['stream'],dev14=v['stream'],changed=sum(changed))
        row['max_change'] = (max(abs(1200*np.log2(x[changed,5]/y[changed,5]))) if changed.any() else 0.)
        for k in list(u)[list(u).index('scheduled'):]:
            row['dev13_'+k],row['dev14_'+k] = u[k],v[k]
        report.append(row)
        i = int(u['id'])
        pcm,sr,ref,hz,sep,kind,off = pair(i)
        assert sha(pcm)==u['pcm'] and ref==float(u['ref']) and hz==float(u['hz'])
        t = x[:,0]/sr-off
        active = (t>=.3)&(x[:,4]==1)
        pairwise = active[1:]&active[:-1]
        extended = dict(id=i,scene=kind,mode=u['mode'],hz=hz,sep=sep,
                        scheduled=int(sum(t>=.3)),voiced=int(sum(active)),
                        changed=int(sum(active&changed)))
        bounds = (min(0.,sep),max(0.,sep))
        for lab,arr in [('dev13',x),('dev14',y)]:
            cents = 1200*np.log2(np.maximum(.01,arr[:,5])/hz)
            error = abs(cents[active])
            outside = abs(cents[active]-np.clip(cents[active],*bounds))
            steps = abs(np.diff(cents)[pairwise])
            for k,v in [('abs_c',sum(error)),('over1',sum(error>1)),('over5',sum(error>5)),
                        ('over50',sum(error>50)),('near2f',sum(abs(cents[active]-1200)<50)),
                        ('near3f',sum(abs(cents[active]-1200*np.log2(3.))<50)),
                        ('outside',sum(outside)),('out5',sum(outside>5)),
                        ('step1',sum(steps>1)),('step5',sum(steps>5))]:
                extended[lab+'_'+k] = v
        for index in np.flatnonzero(changed):
            c0,c1 = (1200*np.log2(z[index,5]/hz) for z in (x,y))
            details.append(dict(id=i,scene=kind,mode=u['mode'],hz=hz,sep=sep,ms=t[index]*1000,
                                dev13=c0,dev14=c1,delta_abs=abs(c1)-abs(c0),
                                outside_dev13=abs(c0-np.clip(c0,*bounds)),
                                outside_dev14=abs(c1-np.clip(c1,*bounds))))
        late.append(extended)
    assert len(report)==144
    save(args.out,report)
    save(args.out.with_name(args.out.stem+'-extended.csv'),late)
    if details:
        save(args.out.with_name(args.out.stem+'-frames.csv'),details)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('app','core','base','candidate','out'):
        p.add_argument('--'+k,type=Path,required=k=='out')
    p.add_argument('--jobs',type=int,default=2)
    args = p.parse_args()
    (compare if args.candidate else capture)(args)
