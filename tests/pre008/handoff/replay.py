#!/usr/bin/env python3
"""Replay matched G# upper-note transitions and no-upper-note controls."""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
import tempfile

import numpy as np
import scipy
from scipy.signal import resample_poly
import soundfile as sf

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[3] if HERE.parents[1].name == "tests" else HERE.parents[1]
ONSET = 52800
STAGES = [('fresh', None), ('cut', None), ('residual24', -24),
          ('residual18', -18), ('residual12', -12)]
WIN = [('early', 0, 120), ('bridge', 120, 200), ('late', 200, 500)]
LOW_HZ = 440 * 2**(11/12)
KEY = ('id','stage','rate','mode')


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def put(p, rows):
    with p.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def keyed(rows, fields):
    index = {tuple(str(r[k]) for k in fields): r for r in rows}
    if len(index) != len(rows):
        raise ValueError('Duplicate key')
    return index


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def event(f):
    if f['status'] == 'missing':
        return '-'
    if f['status'] == 'correct':
        return 'H'
    if abs(1200 * math.log2(float(f['hz']) / LOW_HZ)) < 50:
        return 'L'
    return 'X'


def score(pair, t, tm, control):
    if [f['sample'] for f in tm] != [f['sample'] for f in control]:
        raise ValueError('Timing mismatch')
    rows = [dict(**pair, ms=a['ms'], mix=event(a), prior_only=event(b),
                 mix_hz=a['hz'], prior_hz=b['hz'])
            for a,b in zip(tm,control) if -200 <= a['ms'] < 500]
    prior = [f for f in rows if f['ms'] < 0]
    full = [f for f in rows if f['ms'] >= 0]
    string = ''.join(r['mix'] for r in full)
    ref = ''.join(r['prior_only'] for r in full)
    if int('HHH' in string) != t['stable']:
        raise ValueError('Score disagreement')
    rec = dict(**pair, note=t['note'], dynamic=t['dynamic'],
               before_low=sum(r['mix']=='L' for r in prior),
               before_low_control=sum(r['prior_only']=='L' for r in prior),
               stable=t['stable'], first_hit_ms=t['first_ok_ms'],
               third_hit_ms=t['third_ok_ms'], no_output=t['no_output'],
               old_octave_rule=t['any_octave'], control_high=int('H' in ref),
               control_stable_high=int('HHH' in ref), control_other=int('X' in ref),
               stable_by_200=int(t['stable'] and t['third_ok_ms'] < 200),
               returned_low=int('HHH' in string and 'L' in string.split('HHH',1)[-1]),
               mix_track=string, control_track=ref)
    for name,start,stop in WIN:
        part = [r for r in full if start <= r['ms'] < stop]
        m = ''.join(r['mix'] for r in part)
        b = ''.join(r['prior_only'] for r in part)
        metrics = dict(n=len(m), high=m.count('H'), low=m.count('L'),
                       other=m.count('X'), missing=m.count('-'),
                       control_low=b.count('L'),
                       shared_low=sum(x==y=='L' for x,y in zip(m,b)),
                       mix_only_low=sum(x=='L' and y!='L' for x,y in zip(m,b)))
        rec.update({name+'_'+k:v for k,v in metrics.items()})
    rec['late_complete'] = int(rec['late_high']==rec['late_n']>0)
    return rec, rows


def aggregate(rows):
    result=[]
    for dims in [('stage',), ('stage','rate','mode'), ('stage','rate','mode','note')]:
        groups={}
        for r in rows:
            groups.setdefault(tuple(r[k] for k in dims), []).append(r)
        for group, trials in groups.items():
            counts = dict(stage='', rate='', mode='', note='')
            counts.update(dict(zip(dims, group)))
            counts['pairs'] = len(trials)
            for key in ['stable','stable_by_200','late_complete','returned_low','no_output',
                        'old_octave_rule','control_high','control_stable_high','control_other']:
                counts[key] = sum(r[key] for r in trials)
            times = [r['third_hit_ms'] for r in trials if r['stable']]
            counts['median_third_ms'] = round(statistics.median(times),3) if times else ''
            for name,_,_ in WIN:
                for k in ['n','high','low','other','missing','control_low','shared_low','mix_only_low']:
                    field=name+'_'+k
                    counts[field+'_frames']=sum(r[field] for r in trials)
                    if k in ('low','mix_only_low','shared_low','other','control_low'):
                        counts[field+'_cases']=sum(r[field]>0 for r in trials)
            result.append(counts)
    return result


def compare_historical(dev, trials, frames):
    ref = dev/'validation/v007/real'
    old = keyed(read(ref/'handoff.csv'),KEY)
    new = keyed(trials,KEY)
    if len(old)!=64 or not old.keys() <= new.keys():
        raise ValueError('Missing historical trials')
    n = 0
    f_old = read(ref/'handoff-frames.csv')
    for f in f_old:
        if float(f['ms']) < -200 or float(f['ms']) >= 500:
            continue
        key = tuple(f[k] for k in KEY)
        b = frames[key][float(f['ms'])]
        if b['mix_hz'] != f['hz'] or b['mix'] != event(f):
            raise ValueError(f'Historical frame mismatch {key} at {f["ms"]}')
        n += 1
    for k,row in old.items():
        r = new[k]
        for field,name in [('first_ok_ms','first_hit_ms'), ('third_ok_ms','third_hit_ms'),
                           ('stable','stable'), ('any_octave','old_octave_rule'),
                           ('prior_gs5_last200','before_low'),('gs5_at_200_500','late_low')]:
            if row[field]!=str(r[name]):
                raise ValueError(f'Historical mismatch {k} {field}')
    return dict(exact_trials=len(old), exact_frames_minus200_to_500=n)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dev',type=Path,default=BASE/'InstrumentTuner110_Dev')
    ap.add_argument('--audio',type=Path,default=BASE/'InstrumentTuner110_RealAudio')
    ap.add_argument('--play',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--jobs',type=int,choices=(1,2),default=2)
    ap.add_argument('--verify-v007',action='store_true',help='Require exact historical replay on the same build')
    args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(args.dev/'tests/real'))
    from measure import play, classify
    index = {r['id']:r for r in read(args.audio/'clips.csv')}
    hashes = {r['id']:r['clip_sha256'] for r in read(args.dev/'validation/real/clips.csv')}
    sources={}
    for midi in (80,92,104):
        for layer in range(1,5):
            key=f'meta_{midi:03}_{layer}'
            p=args.audio/index[key]['clip']
            if sha(p)!=hashes[key] or int(index[key]['onset_clip_sample'])!=24000:
                raise ValueError(f'Source mismatch {key}')
            x,s=sf.read(p)
            if s!=48000 or x.ndim!=1 or len(x)<81600:
                raise ValueError(key)
            sources[key]=x
    def task(q):
        midi,layer,stage,db,sr=q
        key=f'meta_{midi:03}_{layer}'
        lo=sources[f'meta_080_{layer}'][:ONSET+24000]
        hi=np.pad(sources[key][:48000],(28800,0))
        def rms(x):
            return np.sqrt(np.mean(x[ONSET:ONSET+9600]**2))
        ratio=0. if db is None else 10**(db/20)*rms(hi)/rms(lo)
        gain=np.ones_like(lo)
        if stage=='fresh':
            gain.fill(0)
        else:
            gain[ONSET-4800:ONSET]=np.linspace(1.,ratio,4800)
            gain[ONSET:]=ratio
        prior=lo*gain
        mix=hi+prior
        if sr==44100:
            mix=resample_poly(mix,147,160,window=('kaiser',8.6))
            prior=resample_poly(prior,147,160,window=('kaiser',8.6))
        scale=min(1.,.99/max(np.max(abs(mix)),np.max(abs(prior))))
        out=[]
        with tempfile.TemporaryDirectory() as tmp:
            paths=[]
            for path,y in [('mix',mix),('prior',prior)]:
                paths.append(Path(tmp)/path)
                (y*scale).astype('=f4').tofile(paths[-1])
            label=dict(index[key],onset_clip_sample=ONSET)
            for mode in ['standard','strong']:
                m,b=play((args.play.resolve(),mode,'direct',sr,paths))
                t,mt=classify(label,sr,mode,stage,m)
                _,bt=classify(label,sr,mode,stage,b)
                pair=dict(id=key, stage=stage, rate=sr, mode=mode)
                rec,fr=score(pair,t,mt,bt)
                rec.update(tail_gain=ratio,scale=scale)
                out.append((rec,fr))
        return out
    specs=[(m,l,stage,db,sr) for m in (92,104) for l in range(1,5)
           for stage,db in STAGES for sr in (48000,44100)]
    trials=[]
    frames=[]
    lookup={}
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for i,result in enumerate(pool.map(task,specs),1):
            for record,rows in result:
                trials.append(record)
                frames.extend(rows)
                lookup[tuple(str(record[k]) for k in KEY)]={r['ms']:r for r in rows}
            if i%10==0:print(i*4,'of',len(specs)*4,flush=True)
    if len(keyed(trials,KEY))!=160:
        raise ValueError('Expected 160 pairs')
    put(args.out/'pairs.csv',trials)
    put(args.out/'summary.csv',aggregate(trials))
    with gzip.open(args.out/'frames.csv.gz','wt',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(frames[0]))
        writer.writeheader()
        writer.writerows(frames)
    report=dict(pairs=len(trials), replays=2*len(trials), matched_frames=len(frames),
                play_sha256=sha(args.play), numpy=np.__version__, scipy=scipy.__version__,
                soundfile=sf.__version__, clip_sha256={k:hashes[k] for k in sources})
    if args.verify_v007:
        report.update(compare_historical(args.dev,trials,lookup))
    (args.out/'run.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report.get('exact_trials',0),'historical trials matched')

if __name__=='__main__':
    main()
