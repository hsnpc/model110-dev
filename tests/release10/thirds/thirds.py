#!/usr/bin/env python3
"""Paired MONO probes of a swelling third partial versus a real upper strike."""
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

ROOTS = (289, 297, 351, 362, 379, 388)
RATES = (44100, 48000)
MODES = ('standard', 'strong')
SCENES = ('swell', 'bend', 'gap', 'pluck', 'upper', 'upper_gap')
ONSET = 0.62
END = 1.04
FIELDS = ('primed', 'hit', 'late_hit', 'held_wrong', 'any_wrong', 'held_high', 'silent',
          'correct_frames', 'wrong_frames', 'missing_frames', 'low_frames', 'high_frames',
          'other_frames', 'late_correct', 'late_wrong', 'late_missing')

def pcm(f, rate, scene):
    t = np.arange(round(END * rate)) / rate - ONSET
    rise = np.clip(t / .004, 0., 1.)
    age = np.maximum(t, 0.)
    initial = np.clip((t + .47) / .003, 0., 1.)
    gap = scene in ('gap', 'upper_gap', 'pluck')
    fade = np.clip((-t - .185) / .03, 0., 1.) if gap else 1. - rise
    # The bend moves all partials together and crosses the chromatic boundary.
    delta = np.clip((t - .014) / .23, 0., 1.) * 63 if scene == 'bend' else 0.
    hz = f * np.exp2(delta / 1200.)
    base = np.cumsum(np.broadcast_to(hz, t.shape)) * (2 * np.pi / rate)
    def line(k):
        return np.sin(base * k * math.sqrt((1 + .00022 * k*k) / 1.00022) + .41 * k)
    one, two, three, four = (line(i) for i in range(1, 5))
    body = one + .62 * two + .42 * three + .15 * four
    before = fade * initial * body
    if scene.startswith('upper'):
        # The ringing earlier string and independent high note have separate
        # onsets, phases and decay. Even the sparse new note has its own 2f.
        upper = age * (2 * np.pi * f * 3.018)
        strike = (np.sin(upper + 1.6) + .095 * np.sin(upper * 2.007 + .11)
                  + .036 * np.sin(upper * 3.019 + .8))
        tail = 0 if gap else .30 * body * np.exp(-age * 8.)
        after = tail + 2.6 * strike * np.exp(-age * 3.4)
    elif scene == 'swell':
        after = body + 3.8 * three
    else:
        # A bright string with a moving or partially obscured fundamental.
        decay = 10. if scene == 'pluck' else 3.4
        after = (.34 * one + .22 * two + 2.6 * three + .11 * four) * np.exp(-age * decay)
    rng = np.random.default_rng(47300 + f * 100 + rate)
    noise = rng.standard_normal(len(t))
    if scene != 'swell':
        # Fixed resonances do not bend with the string. No resonant line
        # by itself defines a new intentional pitched note.
        spill = (.13 * np.sin(t * 2 * np.pi * 141.4)
                 + .055 * np.sin(t * 2 * np.pi * 274.7)
                 + .046 * np.sin(t * 2 * np.pi * 1632.8))
        noise = .11 * noise + spill
    else:
        noise *= .006
    return (.007 * (before + rise * after + noise * initial)).astype('<f4')

def run_one(job):
    exe, folder, root, rate, mode, scene = job
    key = f'{root}-{rate}-{mode}-{scene}'
    wave = pcm(root, rate, scene)
    path = folder / (key + '.f32')
    wave.tofile(path)
    raw = subprocess.check_output([exe, str(rate), mode, path, 'mic'])
    path.unlink()
    rows = list(csv.DictReader(io.StringIO(raw.decode())))
    prior, track, late, times = '', '', '', []
    for row in rows:
        t = int(row['sample']) / rate - ONSET
        if t < -.30 or (t < 0 and t >= -.22):
            continue
        if t >= (.235 if scene == 'pluck' else END - ONSET):
            continue
        pitch = float(row['hz'])
        truth = root * (2**(63 * min(1., max(0., (t-.014)/.23)) / 1200)
                        if scene == 'bend' else 1.)
        if not int(row['tracked']) or pitch <= 0:
            char = '-'
        elif abs(1200 * math.log2(pitch / truth)) <= 50:
            char = 'L'
        elif abs(1200 * math.log2(pitch / truth / (3.018 if scene.startswith('upper') else 3.))) <= 50:
            char = 'H'
        else:
            char = 'X'
        if t < 0:
            prior += char
        else:
            times.append(t)
            track += char
            if t >= .14:
                late += char
    goal = 'H' if scene.startswith('upper') else 'L'
    i = track.find(goal*3)
    wrong = lambda s: len(s) - s.count(goal) - s.count('-')
    return dict(case=key, root_hz=root, rate=rate, mode=mode, scene=scene,
                pcm_sha256=hashlib.sha256(wave.tobytes()).hexdigest(),
                output_sha256=hashlib.sha256(raw).hexdigest(),
                expected=goal, prior=prior, track=track, late=late,
                primed=int('LLL' in prior), hit=int(i>=0),
                first_ms=round(times[i]*1000, 3) if i>=0 else '',
                late_hit=int(goal*3 in late),
                held_wrong=int(any(c*3 in track for c in 'LHX' if c != goal)),
                any_wrong=int(wrong(track)>0), held_high=int('HHH' in track),
                silent=int(set(track)=={'-'}), correct_frames=track.count(goal),
                wrong_frames=wrong(track), missing_frames=track.count('-'),
                low_frames=track.count('L'), high_frames=track.count('H'),
                other_frames=track.count('X'), late_correct=late.count(goal),
                late_wrong=wrong(late), late_missing=late.count('-'))

def write_csv(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def groups(rows):
    for target in ('L','H'):
        chosen = [r for r in rows if r['expected'] == target]
        name = 'same_string' if target == 'L' else 'new_upper'
        yield name, chosen
        for mode in MODES:
            yield name + '/' + mode, [r for r in chosen if r['mode'] == mode]
    for scene in SCENES:
        yield scene, [r for r in rows if r['scene'] == scene]

def summarize(rows):
    summary = []
    for name, group in groups(rows):
        delays = [float(r['first_ms']) for r in group if r['hit']]
        record = dict(group=name, n=len(group), frames=sum(len(r['track']) for r in group),
                      late_frames=sum(len(r['late']) for r in group))
        record.update({k:sum(r[k] for r in group) for k in FIELDS})
        record.update(first_ms_median=round(float(np.median(delays)),3) if delays else '')
        summary.append(record)
    return summary

def compare(baseline, rows):
    with baseline.open(newline='') as stream:
        original = list(csv.DictReader(stream))
    if [b['case'] for b in original] != [r['case'] for r in rows]:
        raise ValueError('Expected exactly the original identifiers, in the original order')
    paired = []
    for b, r in zip(original, rows):
        for name in ('pcm_sha256','expected'):
            if b[name] != r[name]:
                raise ValueError(f'Mismatched {name} for {r["case"]}')
        if any(len(r[k]) != len(b[k]) for k in ('prior', 'track', 'late')):
            raise ValueError('Frame geometry mismatch')
        p = {k:r[k] for k in ('case','scene','mode','expected')}
        p.update(old_track=b['track'], new_track=r['track'],
                 changed=int(b['output_sha256'] != r['output_sha256']))
        for k in ('primed','hit','late_hit','held_high','held_wrong','silent'):
            p[k+'_lost'] = int(int(b[k]) > r[k])
            p[k+'_added'] = int(int(b[k]) < r[k])
        for k in ('correct_frames','wrong_frames','missing_frames','late_correct','late_wrong','late_missing'):
            p[k+'_delta'] = r[k] - int(b[k])
        common = r['hit'] and int(b['hit'])
        p['slower'] = int(common and float(b['first_ms']) < r['first_ms'])
        p['faster'] = int(common and float(b['first_ms']) > r['first_ms'])
        p['wrong_to_missing'] = p['wrong_to_correct'] = p['correct_to_missing'] = p['correct_to_wrong'] = 0
        def label(c):
            return 'missing' if c == '-' else 'correct' if c == r['expected'] else 'wrong'
        for x, y in zip(b['track'],r['track']):
            field = label(x) + '_to_' + label(y)
            if field in p:
                p[field] += 1
        p['first_ms_delta'] = round(r['first_ms']-float(b['first_ms']),3) if common else ''
        paired.append(p)
    summary = []
    for name, group in groups(paired):
        changes = {k:sum(r[k] for r in group) for k,v in paired[0].items()
                   if isinstance(v,int) and k != 'first_ms_delta'}
        summary.append(dict(group=name,n=len(group),**changes))
    return paired, summary

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--play', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, help='Frozen v009 trials.csv for paired reporting.')
    parser.add_argument('--jobs', type=int, default=2, choices=(1,2,3))
    args = parser.parse_args()
    play = args.play.resolve()
    out = args.out
    if args.baseline and (out/'trials.csv').resolve() == args.baseline.resolve():
        parser.error('Use a separate output directory for comparisons.')
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(args.jobs) as pool:
        jobs = [(play,Path(folder),*spec) for spec in itertools.product(ROOTS,RATES,MODES,SCENES)]
        rows = list(pool.map(run_one, jobs))
    if len(rows) != 144 or len({r['case'] for r in rows}) != len(rows):
        raise ValueError('Incomplete matrix')
    summary = summarize(rows)
    if args.baseline:
        paired, changes = compare(args.baseline, rows)
        write_csv(out/'paired.csv',paired)
        write_csv(out/'changes.csv',changes)
        print('Paired changes',changes[0],changes[3],sep='\n')
    write_csv(out/'trials.csv',rows)
    write_csv(out/'summary.csv',summary)
    print('Metrics',summary[0],summary[3],sep='\n')
    meta = dict(play_sha256=hashlib.sha256(play.read_bytes()).hexdigest(),
                script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                numpy=np.__version__, trials=len(rows),
                pcm_manifest_sha256=hashlib.sha256(''.join(r['pcm_sha256'] for r in rows).encode()).hexdigest())
    (out/'identity.json').write_text(json.dumps(meta,indent=2)+'\n')

if __name__ == '__main__':
    main()
