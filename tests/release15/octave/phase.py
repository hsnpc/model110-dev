"""Paired MONO checks for almost coincident octave changes."""
import csv
import hashlib
import io
import itertools
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np


def cases():
    # This set was used for development, including the upper harmonic level.
    for i, (detune, phase, harmonic, decay) in enumerate(itertools.product(
            [0, 1, -2, 4, 11], [0, .3, 1.5, 2.8], [0., .008, .027], [0., 6.])):
        root = (461., 495., 551.)[i % 3]
        rate = (44100, 48000)[i % 2]
        ambiguous = not (detune or phase or harmonic or decay)
        yield dict(id=i, panel='development', mode='standard', root=root, rate=rate,
                   detune=detune, phase=phase, harmonic=harmonic, decay=decay,
                   expected='ambiguous' if ambiguous else 'upper')
    # Fixed variations in root, phase, harmonic strength, beat pattern and rate.
    # Keep the exact aligned single-line stimulus out of the positive labels.
    for j, (mode, root, expected) in enumerate(itertools.product(
            ['standard', 'strong'], [448, 478, 508, 539, 568],
            ['swell', 'pulsed', 'detuned', 'fading', 'paired', 'displaced'])):
        cell = j // 6
        detune, phase, harmonic, decay = {
            'swell': (0, 0, 0., 0.),
            'pulsed': (0, 0, 0., 0.),
            'detuned': ((-5, 3, 2)[cell % 3], .9, 0., 0.),
            'fading': (0, 0, 0., 9.),
            'paired': (0, 0, .018, 0.),
            'displaced': (0, 1.1, 0., 0.),
        }[expected]
        yield dict(id=j+120, panel='extra', mode=mode, root=float(root),
                   rate=(44100, 48000)[cell % 2], detune=detune, phase=phase,
                   harmonic=harmonic, decay=decay, expected=expected)


def render(row):
    fs, root = row['rate'], row['root']
    t = np.arange(round(1.6 * fs)) / fs - .5
    a = t * root * 2 * np.pi
    rel = t - .6
    old = np.sin(a) + .26 * np.sin(a * 2) + .07 * np.sin(a * 3)
    high = a * 2 + 4 * np.pi * rel * root * (2 ** (row['detune'] / 1200) - 1) + row['phase']
    new = 4 * (np.sin(high) + row['harmonic'] * np.sin(2 * high + .1))
    env = np.clip(rel / .004, 0, 1)
    if row['expected'] == 'pulsed':
        env = .5 - .5 * np.cos(2 * np.pi * 4.1 * np.maximum(0., rel))
    wave = old * np.exp(-row['decay'] * np.maximum(0, rel)) + env * new
    return np.asarray(np.clip(t / .003, 0, 1) * .04 * wave, '<f4')


def save(p, rows):
    with p.open('w', newline='') as f:
        writer = csv.DictWriter(f, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def capture(exe, dest, stimuli=cases, synth=render):
    jobs = []
    rows = list(stimuli())
    with tempfile.TemporaryDirectory() as work:
        for row in rows:
            path = Path(work) / (str(row['id']) + '.f32')
            synth(row).tofile(path)
            row['pcm_sha256'] = sha(path)
            jobs.append(f"{int(row['mode']=='strong')} {row['rate']} 440 0\t{path}\n")
        raw = subprocess.check_output([exe], input=''.join(jobs).encode()).decode()
    for row, block in zip(rows, raw.strip().split('\n\n'), strict=True):
        guide = row['root']
        def label(hz):
            if hz <= 0:
                return '-'
            for k, mark in ((1, 'L'), (2, 'H')):
                if abs(1200 * np.log2(hz / (guide * k))) <= 50:
                    return mark
            return 'X'
        seq = []
        for frame in csv.DictReader(io.StringIO(block)):
            if int(frame['sample']) / row['rate'] >= 1.1:
                seq.append(label(float(frame['hz']) * int(frame['tracked'])))
        assert len(seq) == 21
        row['track'] = ''.join(seq)
    save(dest, rows)
    dest.with_suffix('.json').write_text(json.dumps(
        dict(driver_sha256=sha(exe), table_sha256=sha(dest), runs=len(rows)), indent=2) + '\n')


def compare(folder, out, stimuli=cases, synth=render, name='phase_comparison.csv'):
    tables = []
    for tag in ('v014', 'v015'):
        p = folder / (tag + '.csv')
        assert sha(p) == json.loads(p.with_suffix('.json').read_text())['table_sha256']
        with p.open() as f:
            tables.append(list(csv.DictReader(f)))
    findings = []
    for row, a, b in zip(stimuli(), *tables, strict=True):
        assert {k: str(v) for k, v in row.items()} == {k: a[k] for k in row}
        assert {k: v for k, v in a.items() if k != 'track'} == {k: v for k, v in b.items() if k != 'track'}
        assert a['pcm_sha256'] == hashlib.sha256(synth(row).tobytes()).hexdigest()
        x, y = a['track'], b['track']
        assert len(x) == len(y) == 21 and not set(x+y) - set('HL-X')
        findings.append(dict(**row, old=x, new=y, old_first=x.find('HHH'),
                             new_first=y.find('HHH'), changed=int(x != y)))
    save(out / name, findings)
    for scene in sorted({r['expected'] for r in findings}):
        subset = [r for r in findings if r['expected'] == scene]
        print('Phase', scene, 'n', len(subset), 'upper locks',
              *(sum(r[k] >= 0 for r in subset) for k in ('old_first','new_first')),
              'class changes', sum(r['changed'] for r in subset))
