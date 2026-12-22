"""Repeat the short sparse A3 turn around the original frequency, rate and AM pattern."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import numpy as np
from baseline import digest, save, F

# A4 reference, start offset (cents), rate, silence, ramp, AM rate and phase.
# Offset values start close to or away from a chromatic boundary. Each row
# includes both signs of each motion and an unmodified static control.
PARAMETERS = [
    (390, -37.3, 44100, .784, .19, .84, .24),
    (413,   4.2, 48000, .805, .11, 1.13, 2.1),
    (436,  11.8, 44100, .812, .15, 1.19, 1.28),
    (444,  -8.3, 48000, .809, .15, .94, .04),
    (469,  49.6, 44100, .791, .13, 1.37, -.37),
    (490, -48.9, 48000, .806, .18, .75, 1.24),
]
STEPS = (-6., -3., -1.5, 0., 1.5, 3., 6.)
MODES = ('standard', 'strong')
VERSIONS = ('v017', 'v018')


def render(params, step):
    a4, detune, rate, lead, ramp, beat, phase = params
    t = np.arange(round(2.2 * rate)) / rate
    base = (a4 / 2) * np.exp2(detune / 1200)
    freq = base * np.exp2(step * np.clip((t - 1.) / ramp, 0, 1) / 1200)
    angle = np.cumsum(2 * np.pi * freq / rate)
    y = np.zeros_like(t)
    for k in (1, 2):
        amp = (.12 / k**.85) * np.exp(-t * (1.15 + .14 * k))
        amp *= 1 + .95 * np.cos(2 * np.pi * beat * t + phase + .02 * k)
        y += amp * np.sin(k * (angle + .41))
    data = np.pad(y * np.minimum(t / .006, 1.), (round(lead * rate), 0))
    return data.astype('<f4'), base


def measure(params, step, clock, cents):
    ramp = params[4]
    offset = 1 + ramp
    late = clock >= offset + .2
    measured = np.isfinite(cents)
    deviation = np.abs(cents - step)
    match = measured & (deviation <= .5)
    first = np.flatnonzero(np.convolve(((clock >= offset) & match).astype(int),
                                      np.ones(3, dtype=int), 'valid') == 3)
    valid = late & measured
    assert valid.any()
    return dict(samples=late.sum(), blank=(late & ~measured).sum(),
                wrong=(valid & (deviation > 50)).sum(), near_half=(late & match).sum(),
                over5=(valid & (deviation > 5)).sum(),
                hit3=int(len(first) > 0), hit_ms=round((clock[first[0]+2]-offset)*1000,3) if len(first) else '',
                held_half=int((late & match).sum() >= .75 * late.sum()),
                held_one=int((valid & (deviation <= 1)).sum() >= .75 * late.sum()),
                median_abs_c=round(float(np.median(deviation[valid])),6))


def capture(old, new, dest):
    dest.mkdir(exist_ok=True, parents=True)
    builds, jobs, cases = {}, [], []
    with tempfile.TemporaryDirectory() as tmp:
        for index, params in enumerate(PARAMETERS):
            a4, detune, rate, lead, ramp, beat, phase = params
            for step in STEPS:
                pcm, base = render(params, step)
                source = Path(tmp) / f'{index}-{step}.f32'
                pcm.tofile(source)
                for j, mode in enumerate(MODES):
                    jobs.append(f'{j} {rate} {a4} 0\t{source}\n')
                    cases.append(dict(index=index, a4=a4, detune=detune, rate=rate, lead=lead,
                                      ramp=ramp, beat=beat, phase=phase, step=step, mode=mode,
                                      base_hz=base, pcm=digest(source)))
        assert len(cases) == 84
        traces = []
        for version, folder in zip(VERSIONS, (old, new)):
            meta = json.loads((folder/'build.json').read_text())
            assert digest(folder/'jobs') == meta['binary_sha256']
            assert digest(folder/'core.a') == meta['core_sha256']
            builds[version] = meta['core_sha256']
            raw = subprocess.check_output([folder/'jobs'], input=''.join(jobs), text=True)
            traces.append(raw.strip().split('\n\n'))
            print('Completed',version,len(traces[-1]),flush=True)
    assert builds['v017'] == json.loads((F/'controls/identity.json').read_text())['tested']
    rows, frames = [], []
    for item, before, after in zip(cases, *traces, strict=True):
        params = PARAMETERS[item['index']]
        sample_times, estimates = [], []
        for version, block in zip(VERSIONS,(before, after)):
            values = list(csv.DictReader(io.StringIO(block)))
            samples = np.array([int(x['sample']) for x in values])
            hz = np.array([float(x['hz']) if int(x['tracked']) else np.nan for x in values])
            t = (samples - round(item['lead'] * item['rate'])) / item['rate']
            pitch = 1200 * np.log2(hz / item['base_hz'])
            results = measure(params, item['step'], t, pitch)
            rows.append(dict(version=version, **item, **results,
                             trace=hashlib.sha256(block.encode()).hexdigest()))
            sample_times.append(samples)
            estimates.append(pitch)
        np.testing.assert_array_equal(*sample_times)
        for sample, a, b in zip(samples, *estimates, strict=True):
            frames.append(dict(index=item['index'], step=item['step'], mode=item['mode'],
                               sample=sample, v017=a if np.isfinite(a) else '', v018=b if np.isfinite(b) else ''))
    save(dest/'trials.csv', rows)
    with gzip.open(dest/'frames.csv.gz','wt',newline='') as f:
        writer=csv.DictWriter(f,list(frames[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(frames)
    (dest/'builds.json').write_text(json.dumps(builds,indent=2)+'\n')


def validate(folder):
    """Independently recompute all headline fields from distributed frame pairs."""
    from collections import defaultdict
    groups = defaultdict(list)
    with gzip.open(folder/'frames.csv.gz','rt', newline='') as f:
        for row in csv.DictReader(f):
            key = (int(row['index']), float(row['step']), row['mode'])
            groups[key].append(row)
    assert len(groups)==84
    with (folder/'trials.csv').open(newline='') as f:
        trials = list(csv.DictReader(f))
    seen=set()
    for trial in trials:
        index, step = int(trial['index']), float(trial['step'])
        mode, version = trial['mode'], trial['version']
        assert version in VERSIONS and mode in MODES and step in STEPS
        key = index, step, mode
        assert (key, version) not in seen
        seen.add((key,version))
        rows=groups[key]
        assert rows
        params=PARAMETERS[index]
        _,_,rate,lead,*_ = params
        samples=np.array([int(r['sample']) for r in rows])
        assert (np.diff(samples)>0).all()
        t=(samples-round(lead*rate))/rate
        pitch=np.array([float(r[version] or 'nan')for r in rows])
        result=measure(params,step,t,pitch)
        assert all(str(v)==trial[k] for k,v in result.items()), (key,version)
    assert len(seen)==168


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('old','new','out'):
        p.add_argument('--'+k, required=True, type=Path)
    a = p.parse_args()
    capture(a.old,a.new,a.out)
    validate(a.out)
