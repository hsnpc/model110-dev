#!/usr/bin/env python3
"""Replay the immutable mono clips. All processing runs offline on a host CPU."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import hashlib
import io
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import numpy as np
import scipy
from scipy.signal import resample_poly
import soundfile as sf
from prepare import sha, write

HERE=Path(__file__).resolve().parent
DEV=HERE.parents[1]


def build(app, work):
    cpp=app/'app/src/main/cpp'
    sys.path.insert(0,str(DEV/'tests'))
    from gemini.run_suites import core_sources,compile_core,FLAGS
    cxx=os.getenv('CXX','g++')
    src=core_sources(cpp)
    objects=compile_core(cxx,cpp,src,work,3)
    lib=work/'core.a'
    subprocess.run([os.getenv('AR','ar'),'rcs',lib,*objects],check=True)
    exe=work/'play'
    subprocess.run([cxx,*FLAGS,'-I'+str(cpp),HERE/'play.cpp',lib,'-pthread','-o',exe],check=True)
    ref=DEV/'validation/results.json'
    digest=sha(lib)
    if ref.exists():
        rec=json.loads(ref.read_text())
        match=all(sha(cpp/name)==item['sha256'] for name,item in rec['hygiene']['files'].items())
    else:
        match=None
    return exe, dict(reference_sources_match=match,core_sha256=digest,
                     driver_sha256=sha(HERE/'play.cpp'),core_files=src,
                     compiler=subprocess.check_output([cxx,'--version'],text=True).splitlines()[0])


def play(job):
    exe, mode, stage, rate, paths=job
    r=subprocess.run([exe,str(rate),mode,'-',stage],input=''.join(str(p)+'\n' for p in paths),
                     stdout=subprocess.PIPE,check=True,text=True)
    buf=r.stdout.rstrip('\n').split('\n\n')
    if len(buf)!=len(paths): raise RuntimeError("Incomplete batch")
    return [list(csv.DictReader(io.StringIO(block))) for block in buf]


def first(xs):
    return xs[0] if xs else ''


def classify(row,rate,mode,stage,frames):
    key=float(row['midi'])
    ref=float(row['ref_delta_c'])
    origin=round(int(row['onset_clip_sample'])*rate/int(row['sr']))
    timeline=[]
    for f in frames:
        t=round(1000*(int(f['sample'])-origin)/rate,3)
        tracked=int(f['tracked'])
        d=round(1200*math.log2(float(f['hz'])/440)+100*(69-key),4) if tracked else None
        if d is None: result='missing'
        elif abs(d)<50:result='correct'
        elif abs(d+1200)<100:result='down1'
        elif abs(d+2400)<100:result='down2'
        elif abs(d-1200)<100:result='up1'
        elif abs(d-2400)<100:result='up2'
        else:result='other'
        timeline.append(dict(id=row['id'],stage=stage,rate=rate,mode=mode,ms=t,**f,
                         cents_from_nominal=d,status=result))
    early=[f for f in timeline if 0<=f['ms']<500]
    if not early: raise ValueError(row['id'])
    hit=[f['ms'] for f in early if f['status']=='correct']
    detected=[f for f in early if int(f['tracked'])]
    wrong=[f for f in detected if f['status']!='correct']
    octave=[f for f in wrong if f['status']!='other']
    streak=longest=bad=maxbad=0
    first3=''
    for f in early:
        streak=streak+1 if f['status']=='correct' else 0
        bad=bad+1 if f['status'] not in ('correct','missing') else 0
        longest=max(longest,streak)
        maxbad=max(maxbad,bad)
        if streak==3 and first3=='':first3=f['ms']
    settled=[f for f in early if f['ms']>=200]
    inband=[f for f in detected if abs(f['cents_from_nominal']-ref)<50]
    med=np.median([f['cents_from_nominal'] for f in settled if f['status']=='correct']) if any(f['status']=='correct' for f in settled) else None
    review=abs(ref)>=50 or (key>=84 and float(row['prominence_db'])<15)
    primary={k:row[k] for k in ['id','source','instrument','midi','note','dynamic','ref_delta_c','peak_db']}
    trial=dict(**primary,review=int(review),stage=stage,rate=rate,mode=mode,
        n=len(early),correct=len(hit),silent=len(early)-len(detected),wrong=len(wrong),
        down1=sum(f['status']=='down1' for f in octave),down2=sum(f['status']=='down2' for f in octave),
        up1=sum(f['status']=='up1' for f in octave),up2=sum(f['status']=='up2' for f in octave),
        octave_frames=len(octave),wrong_run=maxbad,correct_run=longest,stable=int(longest>=3),
        any_correct=int(bool(hit)),no_output=int(not detected),wrong_only=int(not hit and bool(detected)),
        any_wrong=int(bool(wrong)),any_octave=int(bool(octave)),
        first_ms=first([f['ms'] for f in detected]),first_ok_ms=first(hit),third_ok_ms=first3,
        first_hz=first([f['hz'] for f in detected]),first_wrong=int(bool(detected) and detected[0]['status']!='correct'),
        late_n=len(settled),late_correct=sum(f['status']=='correct' for f in settled),
        late_missing=sum(f['status']=='missing' for f in settled),
        late_median_c=round(float(med),3) if med is not None else '',
        near_reference=int(bool(inband)),pretracked=sum(f['ms']<0 and int(f['tracked']) for f in timeline))
    return trial,timeline


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--app-root',type=Path,default=DEV.parent/'InstrumentTuner110_Android')
    p.add_argument('--corpus',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--jobs',type=int,default=4)
    p.add_argument('--rates',nargs='+',type=int,default=[44100,48000])
    p.add_argument('--stages',nargs='+',choices=['direct','mic'],default=['direct','mic'])
    p.add_argument('--match',help='Substring of clip ID')
    p.add_argument('--play',type=Path,help='Reuse a compiled driver for diagnostics')
    a=p.parse_args()
    if a.out.resolve()==(DEV/'validation/real').resolve():p.error('Choose a fresh output directory')
    with (a.corpus/'clips.csv').open() as file:
        rows=[r for r in csv.DictReader(file) if not a.match or a.match in r['id']]
    if not rows or len(rows)!=len(set(r['id'] for r in rows)):p.error('Empty or duplicate clip IDs')
    if len(set(a.rates))!=len(a.rates) or len(set(a.stages))!=len(a.stages):p.error('Duplicate configuration')
    a.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(max_workers=a.jobs) as pool:
        work=Path(tmp)
        if a.play: exe,info=a.play.resolve(),dict(driver_binary_sha256=sha(a.play))
        else: exe,info=build(a.app_root.resolve(),work)
        info.update(clips=len(rows),manifest_sha256=sha(a.corpus/'clips.csv'),rates=a.rates,
                    stages=a.stages,numpy=np.__version__,scipy=scipy.__version__,
                    soundfile=sf.__version__,python=platform.python_version(),match=a.match)
        print(info,flush=True)
        trials=[]
        with gzip.open(a.out/'frames.csv.gz','wt',encoding='utf-8',newline='') as dest:
            writer=None
            # Bound scratch use for larger sample libraries.
            for start in range(0,len(rows),64):
                batch=rows[start:start+64]
                jobs=[]
                for rate in a.rates:
                    for stage in a.stages:
                        paths=[]
                        for i,r in enumerate(batch):
                            path=a.corpus/r['clip']
                            if sha(path)!=r['clip_sha256']:raise ValueError(f'Bad hash {path}')
                            x,sr=sf.read(path)
                            if x.ndim!=1 or sr!=int(r['sr']):raise ValueError(str(path))
                            if rate!=sr:
                                g=math.gcd(sr,rate)
                                x=resample_poly(x,rate//g,sr//g,window=('kaiser',8.6))
                            # Fixed attenuation models a quieter input before the JNI gain.
                            if stage=='mic':x=x*10**(-42/20)
                            raw=work/f'{i}_{rate}_{stage}.f32'
                            x.astype('=f4').tofile(raw)
                            paths.append(raw)
                        for mode in ['standard','strong']:
                            for offset in range(0,len(paths),8):
                                jobs.append((exe,mode,stage,rate,paths[offset:offset+8],batch[offset:offset+8]))
                for job,result in zip(jobs,pool.map(play,[j[:-1] for j in jobs])):
                    _,mode,stage,rate,_,inputs=job
                    for row,frames in zip(inputs,result):
                        trial,timeline=classify(row,rate,mode,stage,frames)
                        trials.append(trial)
                        if writer is None:
                            writer=csv.DictWriter(dest,fieldnames=list(timeline[0]))
                            writer.writeheader()
                        writer.writerows(timeline)
                print(start+len(batch),'of',len(rows),'clips',len(trials),'trials',flush=True)
                write(a.out/'trials.csv',trials)
        info['trials']=len(trials)
        (a.out/'run.json').write_text(json.dumps(info,indent=2)+'\n')
if __name__=='__main__':
    main()
