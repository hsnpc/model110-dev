#!/usr/bin/env python3
"""Paired MIC step and partial-swell controls for the sparse attack handoff."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

INTERVALS = (100, 600, 619, 620, 621, 650, 680, 700, 720, 735, 750, 800, 1200)
PROFILES = ('pro_standard', 'pro_strong', 'basic_strong')
PARTIALS = {
    'sine': [(1,1,.70)],
    'inharmonic': [(1,1,.70), (3.32,.046,.18), (6.29,.057,.13)],
    'harmonic': [(1,1,.70), (2,.32,.41), (3,.20,.34), (4,.14,.31), (5,.07,.27)],
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def experiments():
    for ref, bias, sr, phase, span, level in [
            (390, +17, 44100, .1, .347, .012),
            (440, -11, 48000, 1.7, .405, .019),
            (490, +29, 48000, 2.1, .461, .005)]:
        old = ref*2**(bias/1200)
        start = round(sr*.12)
        onset = start+round(sr*span)
        t = np.arange(onset+round(sr*.525))/sr
        x = t-start/sr
        z = t-onset/sr

        def note(clock, fundamental, shape, angle):
            tt = np.maximum(0, clock)
            attack = -np.expm1(-tt/.0019)
            return attack*sum(w*np.exp(-tt/decay)*np.sin(2*np.pi*fundamental*k*tt+angle+.33*k)
                              for k,w,decay in PARTIALS[shape])

        for timbre in PARTIALS:
            prev = note(x,old,timbre,phase)
            for kind, cents in ([('repeat',0)] +
                    [('switch',sign*i) for i in INTERVALS for sign in (-1,1)] +
                    [('swell',0), ('swell3',0)]):
                ratio = 2**(cents/1200)
                guide = old*ratio
                if kind.startswith('swell'):
                    order = 2 if kind == 'swell' else 3
                    # A weak partial shares one continuous oscillator phase
                    # across the rise. The fundamental stays at the old pitch.
                    tt = np.maximum(0,x)
                    q = np.maximum(0,z)
                    gain = .022*np.exp(-tt/.75) + .88*(-np.expm1(-q/.025))*np.exp(-q/.29)
                    raised = gain*(-np.expm1(-tt/.0019))*np.sin(2*np.pi*order*old*tt+phase+.33*order)
                    audio = prev+raised
                else:
                    audio = prev + note(z,guide,timbre,phase+.63)
                y = (level*audio).astype('<f4')
                assert np.max(np.abs(y))<.09 and np.isfinite(y).all()
                yield dict(case=f'{ref}_{timbre}_{kind}_{cents}',kind=kind,timbre=timbre,
                           sample_rate=sr,a4=ref,detune_c=bias,change_c=cents,
                           onset=onset,root=old,guide=guide,samples=y.size,pcm_sha256=sha(y)),y


def player(build, cpp, lab):
    source = (build/'jobs.cpp').read_text()
    for old,new in [('play(path,config,false);','play(path,config,true);'),
                    ('gateDbfs=strong ?', 'gateDbfs=(strong==2) ?')]:
        if source.count(old) != 1:
            raise ValueError('Rebuild the batch driver with tests/range/native.py')
        source = source.replace(old,new)
    file,exe = lab/'mic.cpp',lab/'mic'
    file.write_text(source)
    subprocess.run([os.environ.get('CXX','g++'),'-O3','-std=c++17','-Wall','-Wextra','-Werror',
                    '-I'+str(cpp),file,build/'core.a','-pthread','-o',exe], check=True)
    return exe,sha(file.read_bytes())


def capture(build, cpp, dest):
    dest.mkdir(exist_ok=False,parents=True)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        exe,driver = player(build,cpp,folder)
        inputs, tasks = [], []
        for data,y in experiments():
            inputs.append(data)
            path = folder/(data['case']+'.f32')
            y.tofile(path)
            tasks.extend((data,i,path) for i in range(len(PROFILES)))
        write(dest/'inputs.csv',inputs)
        jobs = ''.join(f"{i} {e['sample_rate']} {e['a4']} 0\t{path}\n" for e,i,path in tasks)
        chunks = subprocess.check_output([exe],input=jobs.encode()).rstrip(b'\n').split(b'\n\n')
        assert len(chunks)==len(tasks)==783
        raw = io.BytesIO()
        header = b'sample,tracked,hz,target_hz,clarity,rms'
        raw.write(b'case,profile,'+header+b'\n')
        checked = 0
        for (e,i,path),chunk in zip(tasks,chunks,strict=True):
            if i!=1 and e['a4']==440 and e['kind']=='switch' and abs(e['change_c'])==700:
                check = subprocess.check_output([build/'play',str(e['sample_rate']),
                                                 'strong' if i==2 else 'standard',path,'mic'])
                assert check.rstrip(b'\n')==chunk
                checked+=1
            first,*values = chunk.splitlines()
            assert first==header
            stem = f"{e['case']},{PROFILES[i]},".encode()
            for line in values:
                raw.write(stem+line+b'\n')
        assert checked==12
        stream = raw.getvalue()
        (dest/'frames.csv.gz').write_bytes(gzip.compress(stream,mtime=0))
        info = dict(core_sha256=sha((build/'core.a').read_bytes()),driver_sha256=driver,
                    trials=len(tasks),match_native_play=checked,inputs_sha256=sha((dest/'inputs.csv').read_bytes()),
                    frames_sha256=sha(stream),numpy=np.__version__)
        (dest/'capture.json').write_text(json.dumps(info,indent=2)+'\n')
        print(info,flush=True)


def score(meta, rows):
    x = np.array([[float(r[k]) for k in ('sample','tracked','hz')] for r in rows])
    rate = int(meta['sample_rate'])
    t = 1000*(x[:,0]-int(meta['onset']))/rate
    y = x[:,2]
    assert np.isfinite(x).all() and np.all(np.diff(t)>0) and (x[:,1]==(y>0)).all()
    hop = {44100:1050,48000:1144}[rate]
    np.testing.assert_array_equal(x[:,0], np.arange(hop,int(meta['samples'])+1,hop))
    assert t[-1]>=500 and t[0]<-250
    def match(hz):
        return abs(1200*np.log2(np.maximum(.00001,y)/float(hz)))<=50
    good = match(meta['guide'])
    previous = match(meta['root']) & ~good
    attack = (t>=0)&(t<500)
    def three(mask):
        return np.flatnonzero(mask[:-2]&mask[1:-1]&mask[2:])+2
    hits = three(good&attack)
    before = three(match(meta['root'])&(t<0)&(t>=-150))
    late = attack&(t>=200)
    wrong = (y>0)&~good&~previous
    # Exclude previous-note reads before labeling false octaves.
    other_octave = wrong&(match(float(meta['guide'])*2)|match(float(meta['guide'])/2))
    labels = np.select([good,previous,wrong],['G','P','X'],'-')[attack]
    return dict(prior=int(len(before)>0),hit=int(len(hits)>0),
                hit_ms=round(t[hits[0]],3) if len(hits) else '',
                quick=int(bool(len(hits) and t[hits[0]]<250)),endpoint=int(good[attack][-3:].all()),
                reverted=int(bool(len(hits) and len(three(previous&attack&(t>t[hits[0]]))))),
                late_other_run=int(len(three(wrong&late))>0),late_blank_run=int(len(three((y==0)&late))>0),
                other=int(wrong[attack].sum()),previous=int(previous[attack].sum()),
                octave=int(other_octave[attack].sum()),octave_run=int(len(three(other_octave&attack))>0),
                blank=int((y[attack]==0).sum()),classes=''.join(labels))


def load(folder):
    info = json.loads((folder/'capture.json').read_text())
    assert info['inputs_sha256']==sha((folder/'inputs.csv').read_bytes())
    raw = gzip.decompress((folder/'frames.csv.gz').read_bytes())
    assert sha(raw)==info['frames_sha256']
    frames = {}
    for r in csv.DictReader(io.StringIO(raw.decode())):
        frames.setdefault((r['case'],r['profile']),[]).append(r)
    data = []
    for e, (expected,_) in zip(read(folder/'inputs.csv'), experiments(),strict=True):
        assert e=={k:str(v) for k,v in expected.items()}
        for profile in PROFILES:
            group = frames.pop((e['case'],profile))
            data.append((dict(**e,profile=profile),score(e,group)))
    assert not frames and len(data)==info['trials']==783
    return data


def compare(src, out):
    out.mkdir(exist_ok=True,parents=True)
    assert (src/'v013/inputs.csv').read_bytes()==(src/'v014/inputs.csv').read_bytes()
    trials = []
    for (e0,a),(e1,b) in zip(load(src/'v013'), load(src/'v014'),strict=True):
        assert e0==e1
        item = {k:e0[k] for k in ('case','profile','kind','a4','change_c','timbre')}
        for ver,values in [('v013',a),('v014',b)]:
            item.update({ver+'_'+k:v for k,v in values.items()})
        trials.append(item)
        item['hit_delay_delta_ms']=(round(b['hit_ms']-a['hit_ms'],3) if a['hit'] and b['hit'] else '')
    write(out/'paired.csv',trials)

    def total(group, **labels):
        line = dict(**labels,trials=len(group))
        for k in ('prior','hit','quick','endpoint','reverted','late_other_run','late_blank_run','other','previous','blank','octave','octave_run'):
            a,b = [[r[v+'_'+k] for r in group] for v in ('v013','v014')]
            line[k+'_13'],line[k+'_14']=sum(a),sum(b)
            if k in ('hit','quick','endpoint','reverted','late_other_run','late_blank_run','octave_run'):
                line[k+'_up']=sum(y>x for x,y in zip(a,b))
                line[k+'_down']=sum(y<x for x,y in zip(a,b))
        delays=[r['hit_delay_delta_ms'] for r in group if r['hit_delay_delta_ms']!='']
        line.update(common_hits=len(delays),later_over_one_hop=sum(t>24 for t in delays),
                    earlier_over_one_hop=sum(t< -24 for t in delays))
        return line

    result=[]
    for kind in ('switch','repeat','swell','swell3'):
        for profile in PROFILES:
            subset = [r for r in trials if r['kind']==kind and r['profile']==profile]
            for timbre in ('all',*PARTIALS):
                group = [r for r in subset if timbre=='all' or r['timbre']==timbre]
                result.append(total(group,kind=kind,profile=profile,timbre=timbre))
    write(out/'summary.csv',result)

    detail=[]
    for interval in INTERVALS:
        subset = [r for r in trials if abs(int(r['change_c']))==interval]
        assert len(subset)==54
        for direction,sign in [('both',0),('down',-1),('up',1)]:
            group = [r for r in subset if sign*int(r['change_c'])>=0]
            detail.append(total(group,interval_c=interval,direction=direction))
    write(out/'steps.csv',detail)
    shifts=[]
    for profile in PROFILES:
        cells=[(x,y) for t in trials if t['profile']==profile and t['kind']=='switch'
               for x,y in zip(t['v013_classes'],t['v014_classes'],strict=True)]
        for a in 'GPX-':
            shifts.append(dict(profile=profile,v013=a,**{
                'v014_'+('blank' if b=='-' else b):cells.count((a,b)) for b in 'GPX-'}))
    write(out/'hops.csv',shifts)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build',type=Path)
    p.add_argument('--cpp',type=Path)
    p.add_argument('--compare',type=Path)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    if not __debug__:
        p.error('Enable assertions')
    if args.compare:
        compare(args.compare,args.out)
    elif args.build and args.cpp:
        capture(args.build.resolve(),args.cpp.resolve(),args.out)
    else:
        p.error('Specify --build and --cpp to capture, or --compare to score both builds')
