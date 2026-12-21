#!/usr/bin/env python3
"""Compare the same 180 transposed weak strikes on four native input routes."""
import argparse
import hashlib
import io
import itertools
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
sys.path.insert(0, str(DEV/'tests/release14/motion'))
from report import load, rows, sha, check

treble = load(DEV/'tests/release11/treble/check.py')
reference = DEV/'validation/v014/motion/protection/treble/transposed.csv'
profiles = ('direct_standard', 'pro_standard', 'pro_strong', 'basic_strong')


def driver(jobs, app, objects, dest):
    # Batch equivalent of tests/range/native.py, adding Pro Strong and a pre-gain switch.
    text = jobs.read_text()
    for old, new in [('gateDbfs=strong ?', 'gateDbfs=(strong==2) ?'),
                     ('play(path,config,false);', 'play(path,config,gain!=0);'),
                     ('int strong, rate;', 'int strong, rate, gain;'),
                     ('std::cin >> strong', 'std::cin >> gain >> strong')]:
        check(text.count(old)==1, old)
        text = text.replace(old, new)
    src, exe = dest/'driver.cpp', dest/'driver'
    src.write_text(text)
    subprocess.run([os.getenv('CXX','g++'), '-std=c++17','-O3','-Wall','-Wextra','-Werror',
                    '-I'+str(app/'app/src/main/cpp'), src, *objects, '-pthread','-o',exe], check=True)
    return exe


def run(args):
    args.out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        exe = driver(args.jobs, args.app, args.objects, d)
        data, jobs = treble.prepare(args.pcm, d)
        tasks=[]
        for profile, (gain, mode) in zip(profiles, [(0,0),(1,0),(1,1),(1,2)], strict=True):
            for event, job in zip(data, jobs.splitlines(), strict=True):
                wav=Path(job.split('\t')[-1])
                tasks.append((dict(profile=profile,**event,pcm_sha256=sha(wav)),
                              f'{gain} {mode} '+job[2:]+'\n'))
        raw = subprocess.check_output([exe], input=''.join(t[1] for t in tasks).encode())
        output=[]
        for (row,_), block in zip(tasks,raw.strip().split(b'\n\n'),strict=True):
            sample, tracking, hz = np.loadtxt(io.BytesIO(block),delimiter=',',skiprows=1,usecols=(0,1,2)).T
            np.testing.assert_array_equal(sample,treble.HOP*np.arange(1,row['samples']//treble.HOP+1))
            check(np.isfinite(hz).all() and np.all((hz>0)==tracking),'invalid native Hz')
            time = sample/treble.RATE - row['start_s']
            keep = (time>=0) & (time<.5)
            cents = 1200*np.log2(np.maximum(hz[keep],.001)/row['guide_hz'])
            track = ''.join(np.select([abs(cents)<=50,abs(cents+1200)<=50,hz[keep]>0],['H','L','X'],'-'))
            good = track.find('HHH')
            row.update(near=track.count('H'), stable=int(good>=0), lower_near=track.count('L'),
                       lower_stable=int('LLL' in track), other=track.count('X'), other_run=int('XXX' in track),
                       missing=track.count('-'), stable_ms=round(time[keep][good+2]*1000,4) if good>=0 else '',
                       track=track, output_sha256=hashlib.sha256(block).hexdigest())
            output.append(row)
        check(len(output)==720,'weak matrix')
        if args.tag=='v014':
            for a,b in zip(rows(reference),output[:180],strict=True):
                for key,val in a.items():
                    if key.startswith('v013') or val=='':continue
                    check(val==str(b[key.removeprefix('v014_')]),(key,val))
        treble.save(args.out/(args.tag+'.csv'),output)
        treble.save(args.out/(args.tag+'-identity.csv'),[dict(
            driver_sha256=sha(d/'driver.cpp'), binary_sha256=sha(exe), video_pcm_sha256=sha(args.pcm),
            core_sha256=sha(args.objects[-1]), extra_objects=' '.join(sha(f) for f in args.objects[:-1]))])


def verify_classes(data):
    onsets=[r['onset_s'] for r in treble.read('piano.csv') if r['sequence']=='c8_weaker']
    grid=itertools.product(profiles,onsets,(390,415,440,466,490),(-75,-26,20),treble.EFFECTS)
    for r,case in zip(data,grid,strict=True):
        check(tuple(r[k]for k in ('profile','onset_s','a4','cents','control'))==tuple(map(str,case)),case)
        track=r['track']
        time=np.arange(treble.HOP,int(r['samples'])+1,treble.HOP)/treble.RATE-float(r['start_s'])
        window=time[(time>=0)&(time<.5)]
        check(len(track)==len(window) and set(track)<=set('HLX-'),case)
        i=track.find('HHH')
        result=dict(stable=int(i>=0),near=track.count('H'),lower_stable=int('LLL' in track),
                    lower_near=track.count('L'),other_run=int('XXX' in track),other=track.count('X'),
                    missing=track.count('-'),stable_ms=round(window[i+2]*1000,4) if i>=0 else '')
        check(all(r[k]==str(v) for k,v in result.items()),case)


def compare(src,tag):
    a,b=[rows(src/(key+'.csv')) for key in ('v014',tag)]
    for data in (a,b):
        verify_classes(data)
    out=[]
    for x,y in zip(a,b,strict=True):
        for k in ('profile','control','onset_s','a4','cents','guide_hz','samples','pcm_sha256'):
            check(x[k]==y[k],(x[k],y[k]))
    for profile in profiles:
        for effect in treble.EFFECTS:
            group=[[r for r in d if r['profile']==profile and r['control']==effect]for d in (a,b)]
            old,new=group
            check(len(old)==len(new)==45,profile)
            row=dict(profile=profile,control=effect,n=45)
            for key in ('stable','near','lower_stable','lower_near','other','other_run','missing'):
                row['v014_'+key],row[tag+'_'+key]=[sum(int(r[key]) for r in sub) for sub in group]
            for k in ('stable','lower_stable','other_run'):
                row[k+'_added']=sum(y[k]>x[k] for x,y in zip(old,new))
                row[k+'_lost']=sum(y[k]<x[k] for x,y in zip(old,new))
            row['changed_trials']=sum(x['output_sha256']!=y['output_sha256'] for x,y in zip(old,new))
            out.append(row)
            print(profile,effect,'high',row['v014_stable'],row[tag+'_stable'],
                  'low',row['v014_lower_stable'],row[tag+'_lower_stable'],
                  'changed',row['changed_trials'])
    treble.save(src/'summary.csv',out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('app','jobs','pcm','out'):
        p.add_argument('--'+key,type=lambda f:Path(f).resolve(),required=True)
    p.add_argument('--objects',nargs='+',type=Path,required=True)
    p.add_argument('--tag',required=True)
    args=p.parse_args()
    run(args)
    if args.tag!='v014':
        compare(args.out,args.tag)
