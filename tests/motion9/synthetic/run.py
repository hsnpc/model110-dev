#!/usr/bin/env python3
"""Phase-continuous tuning ramps and stationary/turning beat controls."""
from pathlib import Path
from itertools import product
import csv
import hashlib
import gzip
import json
import io
import math
import os
import re
import sys
import subprocess
import tempfile
import argparse

import numpy as np

HERE = Path(__file__).resolve().parent
KEYS = dict(C0=12, E1=28, E2=40, A2=45, A4=69, C6=84, G7=103, C8=108)
LEAD, END = .5, 3.2
# Relative pitch state starts before the first tone and settles after the turn.
MOTION = dict(still=[(0, 0)])
for name, size, dur in [('tiny', .5, .8), ('micro', 1., .5), ('fine', 3., .35),
                         ('move', 10., .4), ('wide', 42., .85), ('cross', 105., .8),
                         ('late', 3., .38)]:
    for s, d in [('up', 1), ('down', -1)]:
        start = 2.15 if name=='late' else .95
        MOTION[name+'_'+s] = [(0, 0), (start, 0), (start+dur, d*size)]
MOTION['reverse']=[(0, -4), (.9, -4), (1.25, 5), (1.55, 5), (2.1, -1)]
# Near upper range edges avoid a commanded movement outside the supported interval.
MOTION['bound_up']=[(0, -12), (.95, -12), (1.5, 3)]
MOTION['bound_down']=[(0, 12), (.95, 12), (1.5, -3)]
# A clear signal, decaying partials, common AM, one-partial AM, and actual close sources.
# (harmonic orders, decay_dB, modulation model)
SCENE = dict(
    clear=((1,2,3,4,5,6,7), 0, 'none'),
    tail=((1,2,3,4,5,6,7), 38, 'none'),
    sparse=((1,2), 27, 'am'),
    solo=((1,), 27, 'am'),
    partial=((1,2,3,4,5), 32, 'partial'),
    pair=((1,2,3,4,5,6,7), 24, 'pair'),
    pair_sparse=((1,2), 24, 'pair'),
    missing1=((2,3,4,5,6), 25, 'partial'),
    pair_unequal=((1,2,3,4,5), 25, 'pair_unequal'),
    high=((1,2,3), 25, 'none'),
)
# key, scene, motion, sample rate, A4, profile, suppression, beat spacing, phase
# Main matrix emphasises sparse bass, where the existing lock-up is most severe.
def matrix():
    cases = {}
    def add(keys, scenes, motions, rates=((48000,440),), profiles=('mic',), beats=((.94,.4),)):
        for key, scene, motion, (sr, ref), profile, mode, (beat, a) in product(
                keys,scenes,motions,rates,profiles,('standard','strong'),beats):
            if ref!=440 and key in ('C0','C8') and not motion.startswith(('bound','still')):
                continue
            row = dict(key=key,scene=scene,motion=motion,sr=sr,ref=ref,profile=profile,mode=mode,
                       beat=beat,beat_phase=a)
            ident = '/'.join(map(str,row.values()))
            cases[ident]=dict(id=ident,**row)
    # Primary tests: complete eight trajectories under five typical low-note conditions.
    add(('E2','A2'),('clear','tail','sparse','partial','pair'),
         ('still','tiny_up','fine_down','micro_up','move_down','wide_up','cross_down','reverse'))
    # Include upward/downward tests near deep nulls and a single surviving line.
    add(('A2',), ('sparse','solo','partial','pair_sparse','pair_unequal','missing1'),
        ('still','fine_up','fine_down','late_up','late_down'), beats=((1.7,1.1),))
    # Wider register tests with the same core trajectories.
    add(('E1','A4','C6','G7'),('clear','tail','partial','pair'),
        ('still','fine_down','wide_up','reverse'))
    add(('A2','C6'), ('clear','partial'), ('still','fine_up','wide_down'),
        rates=((44100,440),(48000,390),(48000,490)))
    add(('C0','C8'),('clear','pair_unequal'),('still','bound_up','bound_down'),
        rates=((48000,390),(48000,490)))
    add(('E1','A2','A4'),('sparse','partial','pair'),('still','fine_up','wide_down'),
        profiles=('pickup',))
    add(('A2',), ('partial','pair'), ('still','fine_down','reverse'),
        beats=((.4,2.3),(3.1,0.3)))
    return list(cases.values())


def prepare(c):
    sr,ref = c['sr'],c['ref']
    base=ref*2**((KEYS[c['key']]-69)/12)
    t=np.arange(round(sr*END)+1)/sr
    curve=np.interp(t,*zip(*MOTION[c['motion']]))
    hz=base*np.exp2(curve/1200)
    theta=np.r_[0., np.cumsum((hz[1:]+hz[:-1])*math.pi/sr)]
    orders, decay, model=SCENE[c['scene']]
    x=np.zeros_like(t); envelopes={}
    for k in orders:
        if k*max(hz.max()+c['beat']/2,base)>.42*sr: continue
        # Asymmetric amplitudes and phase offsets avoid perfectly periodic
        # cancellations shared identically by every partial.
        phase = .31*(k-1) + (k%2)*.16
        amp = .19/k**1.17
        b = math.pi*c['beat']*k*t+c['beat_phase']+.14*k
        decay_env = 10**(-decay/20*t/END)
        if model=='am':
            env=(1+.97*np.cos(2*math.pi*c['beat']*t+c['beat_phase']))/1.97
            y=env*np.sin(k*theta+phase)
        elif model=='partial':
            env=(1+.98*np.cos(2*math.pi*c['beat']*t+c['beat_phase']+.78*k))/1.98 if k in (1,3,4) else np.ones_like(t)
            y=env*np.sin(k*theta+phase)
        elif model in ('pair','pair_unequal'):
            q=1 if model=='pair' else (.54+.045*k)
            env=np.sqrt((1+q*q+2*q*np.cos(2*b)))/(1+q)
            y=(np.sin(k*theta+phase+b)+q*np.sin(k*theta+phase-b))/(1+q)
        else:
            env=np.ones_like(t)
            y=np.sin(k*theta+phase)
        x += amp*decay_env*y
        envelopes[k]=env
    x*=1-np.exp(-t/.006)
    assert np.max(np.abs(x))<.99
    audio=np.pad(x[:-1],(round(LEAD*sr),0)).astype('<f4')
    return audio,curve,base,envelopes,model


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def compile_driver(app,archive,where):
    core=app.resolve()/'app/src/main/cpp'
    paths=[core/f for f in re.findall(r'^\s*([\w/]+\.cpp)\s*$',(core/'core_sources.cmake').read_text(),re.M)]
    assert len(paths)>2
    executable=where/'probe'
    cxx=os.environ.get('CXX','g++')
    subprocess.run([cxx,'-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(core),
                    HERE/'probe.cpp',*( [archive] if archive else paths),'-pthread','-o',executable],check=True)
    return executable,dict(compiler=subprocess.check_output([cxx,'--version'],text=True).splitlines()[0],
                           sources={str(p.relative_to(core)):digest(p) for p in sorted(paths+list(core.rglob('*.hpp'))+[core/'core_sources.cmake'])},
                           core_sha256=digest(archive) if archive else None,driver_sha256=digest(HERE/'probe.cpp'),
                           generator_sha256=digest(Path(__file__)), numpy=np.__version__)


def num(p):
    if not np.isfinite(p):return ''
    return round(float(p),7)


def run(args):
    args.out.mkdir(parents=True,exist_ok=True)
    cases=matrix()
    if args.quick: 
        cases=[c for c in cases if (c['key'] in ('A2','E2') and c['scene'] in ('clear','sparse','partial','pair_sparse','solo','tail') and
               c['motion'] in ('still','fine_up','fine_down','late_up','late_down','wide_up','cross_down','reverse') and c['profile']=='mic' and 
               c['sr']==48000 and c['ref']==440)]
    if args.ids:
        with open(args.ids) as f:ids={line.strip() for line in f if line.strip()}
        cases=[c for c in cases if c['id'] in ids]
        assert len(cases)==len(ids)
    with (args.out/'plan.csv').open('w',newline='') as p:
        writer=csv.DictWriter(p,fieldnames=list(cases[0]));writer.writeheader();writer.writerows(cases)
    fields=['id','ms','reference_c','measured_c','target_c','rms_db','clarity','min_partial_envelope','mean_partial_envelope']
    for i in range(1,5):
        fields += [f'h{i}_{k}' for k in ('tracked','confidence','measured_c','amplitude','phase','envelope','present')]
    with tempfile.TemporaryDirectory() as tmp, gzip.open(args.out/'frames.csv.gz','wt',newline='') as dest:
        driver,info=compile_driver(args.app_root,args.core_lib,Path(tmp))
        recorder=csv.writer(dest);recorder.writerow(fields)
        count=0
        for c in cases:
            audio,curve,base,env,model=prepare(c)
            sr=c['sr'];lead=round(sr*LEAD)
            result=subprocess.check_output([driver,str(sr),str(c['ref']),c['mode'],c['profile']],input=audio.tobytes())
            data=np.loadtxt(io.BytesIO(result),delimiter=',')
            assert data.shape[1]==30 and np.isfinite(data).all() and np.all(np.diff(data[:,0])>0)
            for row in data:
                k=int(row[0])-lead
                if k<0: continue
                assert k<len(curve)
                valid=bool(row[1]) and row[2]>0 and row[3]>0
                assert not row[1] or valid
                q=lambda x:1200*math.log2(x/base)
                envk=[v[k] for v in env.values()]
                rec=[c['id'],num(k/sr*1000),num(curve[k]),num(q(row[2])) if valid else '',num(q(row[3])) if valid else '',num(row[4]),num(row[5]),num(min(envk)),num(np.mean(envk))]
                for i in range(1,5):
                    track,hz,cent,amp,conf,phase=row[6+(i-1)*6:6+i*6]
                    rec += [int(track),num(conf),num(q(hz/i)) if track and hz>0 else '',num(amp),num(phase),num(env[i][k]) if i in env else '',int(i in env)]
                recorder.writerow(rec)
            count+=1
            if count%24==0: print(count,'/',len(cases),flush=True)
        info['trials']=len(cases)
        (args.out/'run.json').write_text(json.dumps(info,indent=2)+'\n')
    print(len(cases),'completed',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--app-root',required=True,type=Path)
    p.add_argument('--core-lib',type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--quick',action='store_true')
    p.add_argument('--ids',type=Path)
    run(p.parse_args())
