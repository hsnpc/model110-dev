#!/usr/bin/env python3
"""Separate G sharp 6 and 7 attacks from G sharp 5 and short action sounds."""
import argparse
import hashlib
import io
import itertools
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from scipy.signal import resample_poly

from weak import rows, sha, driver, check, profiles, treble

SCENES = ('upper','impact','low_to_high','high_to_low')


def impulse(f,t):
    # Short, deterministic decaying impact near the lower key.
    return .088*np.sin(2*np.pi*f*t+.3)*np.sin(np.clip(t/.009,0,1)*np.pi)**2


def note(catalog,midi,rate,t,ref,detune,audio):
    import soundfile as sf
    key=f'iowa_piano_pp_ab{(midi-8)//12-1}' if rate==44100 else f'meta_{midi:03d}_1'
    info=catalog[key]
    path=audio/info['clip']
    check(sha(path)==info['clip_sha256'] and not info['review'] and int(info['midi'])==midi,key)
    source,sr=sf.read(path)
    check(sr==rate and source.ndim==1,key)
    # Shift the measured guide with the source. A4=440 is the catalog reference.
    ratio=round(1000/(ref/440*2**(detune/1200)))
    shifted=resample_poly(source,ratio,1000)
    onset=round(int(info['onset_clip_sample'])*ratio/1000)
    start=onset+int(round(t[0]*rate))
    part=shifted[start:start+len(t)]
    check(start>=0 and len(part)==len(t),key)
    amp=np.max(np.abs(part[(t>=0)&(t<.20)]))
    part=part*(.009/amp)*np.clip(1+t/.01,0,1)
    return part, float(info['line_hz'])*1000/ratio, key


def render(catalog,audio,rate,ref,midi,scene):
    # Use a shorter pickup than the pre-roll in either source.
    onset=round(.38*rate)
    t=(np.arange(onset+round(.525*rate))-onset)/rate
    earlier=.28
    lo,lf,lid=note(catalog,80,rate,t+(earlier if scene=='low_to_high' else 0),ref,-11,audio)
    hi,hf,hid=note(catalog,midi,rate,t+(earlier if scene=='high_to_low' else 0),ref,+13,audio)
    if scene=='upper':
        y=hi
    elif scene=='impact':
        y=hi+impulse(lf,t)
    else:
        # Both notes are real attacks. Attenuate the first note through the transition.
        fall=1-.82*np.clip((t+.07)/.10,0,1)
        y=lo*fall+hi if scene=='low_to_high' else hi*fall+lo
    wave=y.astype('<f4')
    check(np.isfinite(wave).all() and np.max(np.abs(wave))<.15,scene)
    meta=dict(scene=scene,sr=rate,a4=ref,midi=midi,high_id=hid,low_reference=lid,
              high_hz=hf,low_hz=lf,onset=onset,samples=len(y),pcm_sha256=hashlib.sha256(wave).hexdigest())
    return wave,meta


def evaluate(row,block):
    sample,tracking,hz=np.loadtxt(io.BytesIO(block),delimiter=',',skiprows=1,usecols=(0,1,2)).T
    hop={44100:1050,48000:1144}[row['sr']]
    np.testing.assert_array_equal(sample,hop*np.arange(1,row['samples']//hop+1))
    check(np.isfinite(hz).all() and np.all((hz>0)==tracking),'bad trace')
    ms=(sample-row['onset'])*1000/row['sr']
    def match(f):
        return abs(1200*np.log2(np.maximum(.001,hz)/f))<=50
    classes=np.select([match(row['high_hz']),match(row['low_hz']),hz>0],['H','L','X'],'-')
    segment=(ms>=0)&(ms<500)
    track=''.join(classes[segment])
    previous=''.join(classes[(ms>=-200)&(ms<0)])
    expected='L' if row['scene']=='high_to_low' else 'H'
    rival='H' if expected=='L' else 'L'
    index=track.find(expected*3)
    return dict(**row,expected=expected,previous=previous,track=track,hit=int(index>=0),
                delay_ms=round(ms[segment][index+2],3) if index>=0 else '',
                primed=int(rival*3 in previous),rival_run=int(rival*3 in track),
                late_rival_run=int(rival*3 in ''.join(classes[segment&(ms>=150)])),
                endpoint=int(track.endswith(expected*3)),blank=track.count('-'),
                other=track.count('X'),other_run=int('XXX' in track),rival=track.count(rival),
                near=track.count(expected),output_sha256=hashlib.sha256(block).hexdigest())


def verify_classes(data):
    grid=itertools.product((44100,48000),(390,440,490),(92,104),SCENES,profiles[1:])
    for r,case in zip(data,grid,strict=True):
        check(tuple(r[k]for k in ('sr','a4','midi','scene','profile'))==tuple(map(str,case)),case)
        sr=case[0]
        step={44100:1050,48000:1144}[sr]
        ms=(np.arange(step,int(r['samples'])+1,step)-int(r['onset']))*1000/sr
        window=ms[(ms>=0)&(ms<500)]
        before,track=r['previous'],r['track']
        check(len(track)==len(window) and set(before+track)<=set('HLX-'),case)
        check(len(before)==sum((ms>=-200)&(ms<0)),case)
        target,prior=('L','H') if r['scene']=='high_to_low' else ('H','L')
        i=track.find(target*3)
        late=''.join(c for c,t in zip(track,window,strict=True) if t>=150)
        result=dict(expected=target,hit=int(i>=0),delay_ms=round(window[i+2],3) if i>=0 else '',
                    primed=int(prior*3 in before),rival_run=int(prior*3 in track),
                    late_rival_run=int(prior*3 in late),endpoint=int(track.endswith(target*3)),
                    blank=track.count('-'),other=track.count('X'),other_run=int('XXX' in track),
                    near=track.count(target),rival=track.count(prior))
        check(all(r[k]==str(v) for k,v in result.items()),case)


def compare(folder):
    a,b=[rows(folder/(tag+'.csv')) for tag in ('v014','v015')]
    check(len(a)==len(b)==144,'matrix')
    for data in (a,b):
        verify_classes(data)
    for x,y in zip(a,b):
        check(all(x[k]==y[k] for k in ('scene','sr','a4','midi','profile','pcm_sha256','expected')),x)
    summary=[]
    for scene,midi in itertools.product(SCENES,('92','104')):
        group=[(x,y)for x,y in zip(a,b) if x['scene']==scene and x['midi']==midi]
        d=dict(scene=scene,midi=midi,trials=len(group),changed=sum(x!=y for x,y in group))
        for field in ('hit','primed','rival_run','late_rival_run','endpoint','other_run','blank','other','rival','near'):
            d[field+'_14'],d[field+'_15']=[sum(int(pair[i][field]) for pair in group)for i in (0,1)]
            if field in ('hit','late_rival_run','endpoint','other_run'):
                d[field+'_added']=sum(y[field]>x[field]for x,y in group)
                d[field+'_lost']=sum(x[field]>y[field]for x,y in group)
        summary.append(d)
    return summary


def run(a):
    catalog={r['id']:r for r in rows(a.audio/'catalog.csv')}
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        exe=driver(a.jobs,a.app,[a.build/'core.a'],root)
        tasks=[]
        for rate,ref,midi,scene in itertools.product((44100,48000),(390,440,490),(92,104),SCENES):
            wave,meta=render(catalog,a.audio,rate,ref,midi,scene)
            path=root/(str(len(tasks))+'.f32')
            wave.tofile(path)
            for index,profile in enumerate(profiles[1:]):
                tasks.append((dict(profile=profile,**meta),f'1 {index} {rate} {ref} 0\t{path}\n'))
        raw=subprocess.check_output([exe],input=''.join(line for r,line in tasks).encode())
        output=[evaluate(r,block) for (r,_),block in zip(tasks,raw.strip().split(b'\n\n'),strict=True)]
        check(len(output)==144,'matrix')
        a.out.mkdir(exist_ok=True,parents=True)
        treble.save(a.out/(a.tag+'.csv'),output)
        treble.save(a.out/(a.tag+'-identity.csv'),[dict(core_sha256=sha(a.build/'core.a'),
                    binary_sha256=sha(exe),driver_sha256=sha(root/'driver.cpp'))])
        if a.tag=='v015':
            treble.save(a.out/'summary.csv',compare(a.out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('app','build','jobs','audio','out'):
        p.add_argument('--'+key,type=lambda f:Path(f).resolve(),required=True)
    p.add_argument('--tag',choices=('v014','v015'),required=True)
    run(p.parse_args())
