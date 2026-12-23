"""Check the ends of changed runs against adjacent observations and bass partials."""
from functools import lru_cache
import itertools
import math
from statistics import median

import numpy as np

from reference import ident, read, write, REF
import compare
from natural import cents, contiguous
from rings import KEY


def spectrum(pcm, center, span, nominal):
    # Restrict analysis to the source excerpt. Amplitude is measured against
    # the largest peak in this window, regardless of the expected note.
    half = 24 * span
    if center < half or center + half > len(pcm):
        return {}
    part = pcm[center - half:center + half]
    if np.mean(part ** 2) < 1e-7:
        return {}
    size = 131072
    mag = abs(np.fft.rfft((part - part.mean()) * np.hanning(len(part)), size))
    threshold = mag.max() * 0.04
    values = {}
    for order in range(1, 11):
        f = order * nominal
        if len(part) * f < 7 * 48000:
            continue
        left = math.floor(.95 * f * size / 48000)
        right = math.ceil(1.05 * f * size / 48000)
        k = left + int(np.argmax(mag[left:right + 1]))
        if k in (left, right) or mag[k] < threshold:
            continue
        l, m, r = np.log(np.maximum(mag[k-1:k+2], 1e-15))
        hz = (k + .5 * (r - l) / max(2*m - l - r, 1e-15)) * 48000 / size / order
        if abs(cents(hz, nominal)) < 50:
            values[order] = hz
    return values


def upper_guide(pcm, ms, nominal):
    a, b = (spectrum(pcm, round(48*ms), span, nominal) for span in (160, 240))
    stable = {i: math.sqrt(a[i]*b[i]) for i in a.keys() & b.keys()
              if abs(cents(a[i], b[i])) <= 5}
    upper = {i: hz for i, hz in stable.items() if i > 1}
    agreed = []
    if upper:
        mid = median(upper.values())
        agreed = sorted(i for i, hz in upper.items() if abs(cents(hz, mid)) <= 5)
    usable = len(agreed) >= 3 and any(math.gcd(i, j) == 1 for i, j in itertools.combinations(agreed, 2))
    f = median(upper[i] for i in agreed) if usable else None
    return {**{f'order_{i}_hz': stable.get(i, '') for i in range(1, 11)},
            'agreed': ' '.join(map(str, agreed)), 'guide_hz': f or ''}


def review(dest, edits, observed, signal, guides):
    history = {}
    # Check every reading that had changed since dev1, including positions
    # on streams with no changes this time. The stream SHA covers those.
    for name in ('prior-positions.csv', 'changed.csv'):
        for row in read(REF / name):
            pos = ident(row), int(row['sample'])
            if pos in history:
                assert history[pos]['dev4_hz']==float(row['dev4_hz'])
            history[pos] = dict(zip(KEY, pos[0]), sample=pos[1], dev4_hz=float(row['dev4_hz']),
                                dev5_hz=float(row['dev4_hz']), changed=0)
    assert len(history) == 393
    for row in edits:
        pos = ident(row), int(row['sample'])
        if pos in history:
            assert history[pos]['dev4_hz'] == row['dev4_hz']
            history[pos].update(dev5_hz=row['dev5_hz'], changed=1)
    write(dest / 'prior-positions.csv', list(history.values()))

    @lru_cache(maxsize=1024)
    def upper(clip, time):
        c = compare.suite.catalog[clip]
        nominal = 440 * 2**((int(c['midi']) - 69) / 12)
        pcm = signal(clip)[:round(48*float(c['available_ms']))]
        return upper_guide(pcm, time, nominal)

    bass, steps = [], []
    for key, changes in edits_by_key(edits).items():
        _, clip, rate, _, _, pad = key
        data = observed[key]
        samples = data[:, 0].astype(int)
        next_hz = data[:, 2]
        base_hz = next_hz.copy()
        for i, n in enumerate(samples):
            if n in changes:
                base_hz[i] = changes[n]['dev4_hz']
        tag = dict(zip(KEY, key))
        dt = 1000 * (samples[1] - samples[0]) / int(rate)
        ms = 1000 * ((samples - int(pad)) / int(rate) - .5)
        for run in contiguous(np.flatnonzero(base_hz != next_hz)):
            for i in run:
                if min(base_hz[i], next_hz[i]) > 132:
                    continue
                for label, time in [('callback', ms[i]), ('center', ms[i] - 1.5*dt)]:
                    stats = upper(clip, time)
                    f = stats['guide_hz']
                    bass.append(dict(**tag, sample=samples[i], center=label, ms=round(time, 4),
                                     **stats, dev4_c=cents(base_hz[i], f) if f else '',
                                     dev5_c=cents(next_hz[i], f) if f else ''))
            for j in range(run[0], run[-1] + 2):
                if j == 0 or j == len(data) or data[j-1, 3] != data[j, 3]:
                    continue
                if min(base_hz[j-1], base_hz[j], next_hz[j-1], next_hz[j]) <= 0:
                    continue
                f, g = (guides(clip, ms[i])[0] for i in (j-1, j))
                phase = 'entry' if j == run[0] else 'exit' if j > run[-1] else 'inside'
                steps.append(dict(**tag, sample=samples[j], phase=phase,
                                  dev4_step_c=cents(base_hz[j], base_hz[j-1]),
                                  dev5_step_c=cents(next_hz[j], next_hz[j-1]),
                                  guide_step_c=cents(g, f) if f and g else ''))
    if bass:
        write(dest / 'bass-local.csv', bass)
    if steps:
        write(dest / 'steps.csv', steps)


def edits_by_key(edits):
    by_key = {}
    for row in edits:
        by_key.setdefault(ident(row), {})[int(row['sample'])] = row
    return by_key


def acoustic(a, out, dest):
    """Rerun all acoustic cases with a changed trace digest and capture every ring."""
    reference = out.parent/'base'
    import rings
    import subprocess
    import importlib.util
    path = compare.DEV / 'tests/release16/bounds/replay.py'
    spec = importlib.util.spec_from_file_location('bounds16', path)
    controls = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(controls)
    table = 'acoustic/v018.csv'
    jobs = [(i, x, y) for i, (x, y) in enumerate(zip(read(reference/'controls'/table), read(out/table), strict=True))
            if x['output_sha256'] != y['output_sha256']]
    if not jobs:
        return
    # Reuse the instrumented emit() from the primary comparison. Keep the
    # exact reference frequency, profile and target of the acoustic control.
    drivers = []
    for folder, app, core in [('reference', a.base_app, a.base_core),
                              ('candidate', a.app, a.root/'native/core.a')]:
        working = a.root / folder
        code = (working/'ring.cpp').read_text()
        src = working/'boundary.cpp'
        src.write_text(code[:code.index('int main(')] + controls.MAIN)
        program = working/'boundary'
        subprocess.run(['g++', '-O3', '-std=c++17', '-I'+str(app/'app/src/main/cpp'),
                        src, core, '-pthread', '-o', program], check=True)
        drivers.append(program)
    rows = []
    for i, before, after in jobs:
        p = a.root / 'work/acoustic' / before['file']
        assert controls.sha(p) == before['pcm_sha256'] == after['pcm_sha256']
        keys = 'file panel id family midi ref sr cents shape route label aim profile'.split()
        assert all(before[k] == after[k] for k in keys)
        job = "{sr} {ref} {k} {route} {label}\t{p}\n".format(
            **before, k=controls.PROFILES.index(before['profile']), p=p)
        def capture(player, ref):
            data = subprocess.check_output([player], input=job.encode())
            return rings.parse(data, ref['output_sha256'])
        x, u = capture(drivers[0], before)
        y, v = capture(drivers[1], after)
        assert u == v
        for left, right in zip(x, y, strict=True):
            if left == right:
                continue
            assert left[:2] == right[:2] and left[3:] == right[3:] and left[1] == b'1'
            old, new, t = float(left[2]), float(right[2]), float(before['aim'])
            rows.append(dict(row=i, **{k: before[k] for k in keys},
                             sample=int(left[0]), ms=1000*(int(left[0])/int(before['sr']) - controls.PAD),
                             dev4_hz=old, dev5_hz=new, delta_c=cents(new, old),
                             dev4_aim_c=cents(old, t), dev5_aim_c=cents(new, t),
                             hops=len(u), rings_sha256=rings.sha(b'\n'.join(u))))
    assert len(set(row['row'] for row in rows)) == len(jobs)
    write(dest/'acoustic-changes.csv', rows)
