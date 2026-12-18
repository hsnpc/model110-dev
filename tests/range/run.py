"""Replay a saved experiment plan on the native MONO driver."""
import argparse, math, hashlib, csv, tempfile, subprocess, io, json, gzip, itertools
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from fractions import Fraction
import numpy as np
from scipy.signal import resample_poly
import soundfile as sf
from native import DEV,sha
from prepare import write
from summarize import read

def render(c, p, audio):
    path=audio/c['clip']
    if sha(path)!=c['clip_sha256']:
        raise ValueError('Clip changed '+str(path))
    x,s=sf.read(path)
    assert s==int(c['sr']) and x.ndim==1
    onset=int(c['onset_clip_sample'])
    sr=int(p['rate'])
    cents=1200*math.log2(float(p['a4'])/440)+float(p['shift'])
    frac=Fraction(sr/s*2**(-cents/1200)).limit_denominator(8192)
    up,dn=frac.numerator,frac.denominator
    actual=1200*math.log2(sr*dn/(s*up))
    if abs(actual-cents)>=.06:
        frac=Fraction(sr/s*2**(-cents/1200)).limit_denominator(32768)
        up,dn=frac.numerator,frac.denominator
        actual=1200*math.log2(sr*dn/(s*up))
    if abs(actual-cents)>=.06:raise ValueError('Resampling ratio is too coarse')
    pad=(-onset)%dn
    y=resample_poly(np.pad(x,(pad,0)),up,dn,window=('kaiser',8.6))
    start=(onset+pad)*up//dn
    dest=round(sr*(.5+float(p['delay_ms'])/1000))
    y=np.pad(y[max(start-dest,0):],(max(0,dest-start),0))
    y=y[:dest+sr//2]*10**(float(p['level_db'])/20)
    # A later release can rerun the same transformations from the stored plan.
    if p.get('tail_id'):
        other=audio/p['tail_clip']
        if sha(other)!=p['tail_hash']: raise ValueError(other)
        z,sz=sf.read(other)
        q=Fraction(sr/sz).limit_denominator()
        z=resample_poly(z,q.numerator,q.denominator,window=('kaiser',8.6))
        offset=round(sr*.36)
        z=np.pad(z[offset:offset+len(y)],(0,len(y)))[:len(y)]
        sl=slice(dest,dest+round(.16*sr))
        ratio=10**(float(p['tail_db'])/20)*np.linalg.norm(y[sl])/max(np.linalg.norm(z[sl]),1e-10)
        y=y+z*min(ratio,3)
    scale=1. if p['suite']=='native' else min(1.,.999/max(1e-8,np.max(np.abs(y))))
    return (y*scale).astype('=f4'),dest,actual,scale

def score(c,p,mode,t0,actual,scale,frames):
    sr=int(p['rate'])
    key=int(c['midi'])
    ref=float(p['a4'])
    aim=440*2**((key-69)/12+actual/1200)
    label=ref*2**((key-69)/12)
    track=''; first=''; first_hz=''; first_target=''; acquired=''
    late=[]; residuals=[]; late_on_key=0; late_on_lock=0; late_count=0
    detail=[]
    for f in frames:
        ms=round((int(f['sample'])-t0)*1000/sr,3)
        if not 0<=ms<500: continue
        ok=int(f['tracked'])
        hz=float(f['hz']); target=float(f['target_hz'])
        mark='-'; err=None
        if ok:
            err=round(1200*math.log2(hz/aim),4)
            if first_hz=='': first_hz=round(hz,5); first_target=round(target,5)
            if abs(err)<50:
                mark='+'
                if first=='': first=ms
            elif abs(abs(err)-1200)<100:mark='d' if err<0 else 'u'
            elif abs(abs(err)-2400)<100:mark='D' if err<0 else 'U'
            else:mark='x'
        track+=mark
        if track.endswith('+++') and acquired=='': acquired=ms
        if ms>=200:
            late.append(mark)
            if ok:
                late_count+=1
                if abs(target-label)<.01:late_on_lock+=1
                if target>0 and abs(1200*math.log2(target/aim))<=50.001: late_on_key+=1
                residuals.append(err)
        detail.append([ms,mark,f['hz'],f['target_hz']])
    if not track: raise ValueError(c['id'])
    wrong=sum(track.count(x) for x in 'dDuUx')
    result=dict(case=p['case'],suite=p['suite'],id=p['id'],mode=mode,rate=sr,a4=ref,
        shift=p['shift'],lock=p['lock'],level_db=p['level_db'],delay_ms=p['delay_ms'],
        tail_id=p.get('tail_id',''),ratio_c=round(actual,6),gain_scale=round(scale,7),
        note=c['note'],dynamic=c['dynamic'],instrument=c['instrument'],
        aim_hz=round(aim,6),first_hz=first_hz,first_target=first_target,first_hit_ms=first,
        third_ms=acquired,hit=int('+' in track),stable=int('+++' in track),
        no_output=int(set(track)=={'-'}),wrong_only=int(wrong>0 and '+' not in track),
        any_wrong=int(wrong>0),octave=int(any(ch in track for ch in 'dDuU')),
        clean=int('+++' in track and wrong==0),late_full=int(len(late)>0 and set(late)=={'+'}),
        late_frames=len(late),late_tracked=late_count,late_nearest=late_on_key,late_original=late_on_lock,
        late_resid_c=round(float(np.median(residuals)),4) if residuals else '',track=track)
    return result,detail

def batch(group, clips, audio, exe):
    records=[]; lines=[]
    with tempfile.TemporaryDirectory() as tmp:
        for i,p in enumerate(group):
            c=clips[p['id']]
            pcm,t0,actual,scale=render(c,p,audio)
            path=Path(tmp)/str(i)
            pcm.tofile(path)
            lock=float(p['a4'])*2**((int(c['midi'])-69)/12) if int(p['lock']) else 0
            for m,mode in enumerate(('standard','strong')):
                lines.append(f"{m} {p['rate']} {p['a4']} {lock}\t{path}\n")
                records.append((c,p,mode,t0,actual,scale))
        r=subprocess.run([exe],input=''.join(lines),text=True,check=True,stdout=subprocess.PIPE)
        data=r.stdout.rstrip().split('\n\n')
        if len(data)!=len(records):raise RuntimeError('Incomplete native stream')
        return [score(*rec,csv.DictReader(io.StringIO(out))) for rec,out in zip(records,data)]

def run(a):
    clips={c['id']:c for c in read(a.audio/'clips.csv')}
    plan=read(a.plan)
    if len({p['case'] for p in plan})!=len(plan): raise ValueError('Duplicate cases')
    a.out.mkdir(parents=True,exist_ok=True)
    exe=a.build.resolve()/'jobs'
    info=json.loads((a.build/'build.json').read_text())
    assert info['binary_sha256']==sha(exe)
    info.update(plan=sha(a.plan),cases=len(plan))
    groups=[plan[i:i+5] for i in range(0,len(plan),5)]
    with ThreadPoolExecutor(max_workers=a.jobs) as pool, (a.out/'trials.csv').open('w',newline='') as f, gzip.open(a.out/'frames.csv.gz','wt',newline='',compresslevel=4) as g:
        timeline=csv.writer(g)
        timeline.writerow(['case','mode','ms','status','hz','target_hz'])
        writer=None; n=0
        for group in pool.map(lambda x:batch(x,clips,a.audio,exe),groups):
            for row,frames in group:
                if writer is None:
                    writer=csv.DictWriter(f,fieldnames=list(row));writer.writeheader()
                writer.writerow(row); n+=1
                timeline.writerows([row['case'],row['mode'],*x] for x in frames)
            if n%100==0 or n==len(plan)*2:
                f.flush(); print(n,'of',len(plan)*2,flush=True)
    info.update(trials=n)
    (a.out/'run.json').write_text(json.dumps(info,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--audio',type=Path,required=True)
    p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--build',type=Path,default=DEV/'build/range')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--jobs',type=int,default=4)
    run(p.parse_args())
