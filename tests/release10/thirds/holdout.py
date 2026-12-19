#!/usr/bin/env python3
"""Reserved third-partial challenge, generated independently from the development probes."""
import argparse
import csv
import hashlib
import io
import itertools
import json
import math
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import thirds

SCENES = ('restrike','recover','thin','upper_shared','upper_sparse','upper_short')
CENTERS = (274., 343., 369., 427.)
EVENT = .62

def source(slot, rate, scene):
    # Different rates sample different source parameters. Suppression modes
    # share the identical bytes. The two target classes share their lead-in.
    rng = np.random.default_rng(140930601 + 5*slot + rate)
    t = np.arange(round(1.04 * rate))/rate - EVENT
    age = np.maximum(0.,t)
    root = CENTERS[slot] * 2**(rng.uniform(-29,29)/1200.)
    stiffness = rng.uniform(.000055,.00089)
    phases = rng.uniform(-np.pi,np.pi,6)
    rise = np.clip(age/rng.uniform(.002,.012),0.,1.)
    pre = np.clip((t+.49)/.004,0.,1.)
    delayed = scene in ('recover','upper_short')
    skirt = np.clip((-t-.145)/.047,0.,1.) if delayed else 1.-rise
    def order(k):
        return k * math.sqrt((1+stiffness*k*k)/(1+stiffness))
    strength = rng.uniform(.0021,.0072)
    noise = rng.standard_normal(len(t))
    noise = .044*noise + .08*np.convolve(noise, np.ones(20)/20., mode='same')
    for band in (90, 160, 920, 1580, 2160):
        phase = rng.uniform(-np.pi,np.pi)
        line = rng.uniform(.019,.07) * np.sin(phase + 2*np.pi*t*band*rng.uniform(.92,1.08))
        noise += line * (1. + .41*np.cos(phase + 2*np.pi*t*rng.uniform(1,7)))
    previous = (1.,rng.uniform(.30,.77),.25,rng.uniform(.12,.26),.08,.043)
    bright = rng.uniform(2.3,3.7)
    reference = np.full_like(t,root)
    if scene == 'thin':
        # A downward turn with a pause and a weaker upward return.
        bend = -79*np.clip((t-.015)/.16,0,1) + 32*np.clip((t-.257)/.105,0,1)
        reference *= np.exp2(bend/1200.)
    phase = 2*np.pi*np.cumsum(reference)/rate
    def lower(gains):
        return sum(g*np.sin(order(i)*phase + phases[i-1]) for i,g in enumerate(gains,1))
    body = lower(previous)
    if scene == 'restrike':
        after = lower((.85,.61,bright,.22,.13,.06))*np.exp(-age*3.1)
    elif scene == 'recover':
        after = lower((.19,.46,bright,.16,.055,.03))*np.exp(-age*4.7)
    elif scene == 'thin':
        after = lower((.72,.25,bright,.06,.012,.01))*np.exp(-age*3.4)
    else:
        # A new oscillator always has an independent strike, envelope and phase.
        # At a shared frequency, its noncoincident upper partials provide
        # positive evidence. Sparse notes instead have a separate leading line.
        if scene == 'upper_shared':
            upper = root*order(3)
            bands = ((1.,1.),(2.029,.172),(3.066,.073))
        elif scene == 'upper_sparse':
            upper = root*order(3)*2**((1 if slot%2 else -1)*rng.uniform(65,103)/1200.)
            bands = ((1.,1.),(2.003,.014)) if slot%2 else ((1.,1.),)
        else:
            upper = root*order(3)*2**(rng.uniform(6.,22.)/1200.)
            bands = ((1.,1.),(2.013,.091),(3.032,.044))
        tone = sum(gain*np.sin(2*np.pi*upper*k*age + rng.uniform(-np.pi,np.pi))
                   for k,gain in bands)
        tail = 0 if delayed else .47*body*np.exp(-age*6.)
        after = tail + bright*tone*np.exp(-age*(8.4 if delayed else 2.1))
        reference[t>=0.] = upper
    wave = strength*(pre*skirt*body + rise*after + pre*noise)
    return wave.astype('<f4'), root, stiffness, reference

def run(job):
    play, path, slot, rate, mode, scene = job
    wave, root, stiffness, ref = source(slot, rate, scene)
    key = f'held-{slot}-{rate}-{mode}-{scene}'
    audio = path/(key+'.f32')
    wave.tofile(audio)
    raw = subprocess.check_output([play, str(rate), mode, audio, 'mic'])
    audio.unlink()
    expected = 'H' if scene.startswith('upper') else 'L'
    prior, track, late, when = '', '', '', []
    for row in csv.DictReader(io.StringIO(raw.decode())):
        index = int(row['sample'])
        t = index/rate - EVENT
        if t < -.30 or -.22 <= t < 0. or t >= (.28 if scene == 'upper_short' else .42):
            continue
        hz = float(row['hz'])
        target = ref[min(index,len(ref)-1)]
        lower = root if expected=='H' else target
        upper = target if expected=='H' and t>=0 else 3*lower
        if not int(row['tracked']) or hz <= 0:
            status = '-'
        elif abs(1200*math.log2(hz/lower)) <= 50:
            status = 'L'
        elif abs(1200*math.log2(hz/upper)) <= 50:
            status = 'H'
        else:
            status = 'X'
        if t < 0:
            prior += status
        else:
            track += status
            when.append(t)
            if t>=.14:
                late += status
    first = track.find(expected*3)
    def wrong(s):
        return len(s)-s.count(expected)-s.count('-')
    return dict(case=key, root_hz=round(root,6), stiffness=round(stiffness,9),
                final_hz=round(ref[-1],6), rate=rate, mode=mode, scene=scene,
                pcm_sha256=hashlib.sha256(wave.tobytes()).hexdigest(),
                output_sha256=hashlib.sha256(raw).hexdigest(),
                expected=expected, prior=prior, track=track, late=late,
                primed=int('LLL' in prior), hit=int(first>=0),
                first_ms=round(1000*when[first],3) if first>=0 else '',
                late_hit=int(expected*3 in late),
                held_wrong=int(any(c*3 in track for c in 'LHX' if c!=expected)),
                any_wrong=int(wrong(track)>0), held_high=int('HHH' in track),
                silent=int(set(track)=={'-'}), correct_frames=track.count(expected),
                wrong_frames=wrong(track), missing_frames=track.count('-'),
                low_frames=track.count('L'), high_frames=track.count('H'),
                other_frames=track.count('X'), late_correct=late.count(expected),
                late_wrong=wrong(late), late_missing=late.count('-'))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--play',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--baseline',type=Path)
    p.add_argument('--jobs',type=int,default=2,choices=(1,2,3))
    args = p.parse_args()
    out = args.out
    if args.baseline and (out/'trials.csv').resolve()==args.baseline.resolve():
        p.error('Keep the locked reference separate from candidate results.')
    out.mkdir(parents=True, exist_ok=True)
    play = args.play.resolve()
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(args.jobs) as pool:
        cases = itertools.product(range(len(CENTERS)),thirds.RATES,thirds.MODES,SCENES)
        rows = list(pool.map(run,[(play,Path(folder),*r) for r in cases]))
    if len(rows)!=96 or len({r['case'] for r in rows})!=len(rows):
        raise ValueError('Incomplete matrix')
    # Shared reporting API groups by expected pitch, mode and scene.
    thirds.SCENES = SCENES
    summary = thirds.summarize(rows)
    if args.baseline:
        paired, changes = thirds.compare(args.baseline,rows)
        thirds.write_csv(out/'paired.csv',paired)
        thirds.write_csv(out/'changes.csv',changes)
    thirds.write_csv(out/'trials.csv',rows)
    thirds.write_csv(out/'summary.csv',summary)
    meta = dict(play_sha256=hashlib.sha256(play.read_bytes()).hexdigest(),
                script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                reporting_sha256=hashlib.sha256(Path(thirds.__file__).read_bytes()).hexdigest(),
                numpy=np.__version__,trials=len(rows),
                pcm_manifest_sha256=hashlib.sha256(''.join(r['pcm_sha256'] for r in rows).encode()).hexdigest())
    (out/'identity.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(f'Completed {len(rows)} reserved conditions')

if __name__ == '__main__':
    main()
