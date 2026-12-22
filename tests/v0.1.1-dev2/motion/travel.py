"""Re-run the dev1 off-grid panel with both matched and frozen control traces."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import io
import json
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'validation/v0.1.1-dev1/travel'
sys.path.insert(0, str(ROOT / 'tests/v0.1.1-dev1/travel'))
import sweep as s


def capture(args, r, clip, exe, controls):
    """Use the original interpolation and jobs driver, preserving unrounded controls."""
    sr = r['rate']
    name = r['id']
    grid = r['ref'] * 2**((r['midi'] - 69) / 12)
    nominal = grid * 2**(r['off'] / 1200)
    pad = round({48000: 1144, 44100: 1050}[sr] * r['align'] / 9)
    t, render = s.input_signal(clip, r, args.audio)
    jobs, labels, shifted, hashes = [], [], {}, []
    measured, own, frozen = {}, [], []
    with tempfile.TemporaryDirectory(dir=args.work) as tmp:
        for path in ['fixed', 'notch', *([] if args.freeze else s.DESIGN)]:
            amp = r['amount'] * (-1 if path in ('slow', 'late') else 1)
            move = np.zeros_like(t)
            if path in s.DESIGN:
                start, stop = s.DESIGN[path]
                if path == 'reverse':
                    move = amp*np.interp(t, [start, .245, .305, stop], [0, -1, -1, 1])
                else:
                    move = amp*np.interp(t, [start, stop], [0, 1])
            y, clock = render(move, path in ('notch', 'dip'))
            shifted[path] = amp, move, clock
            for route in ('auto', r['other']):
                file = Path(tmp) / (path + route)
                buf = bytes(4 * pad) + (y * (1 if route == 'pickup' else 10**(-42/20))).astype('<f4').tobytes()
                file.write_bytes(buf)
                jobs.append(f"{sr} {r['ref']} {r['mode']} {route} {grid:.5f}\t{file}\n")
                labels.append((path, route, s.sha(buf)))
        if args.refresh:
            original = (args.refresh/'travel'/(name+'.trace')).read_bytes().split(b'\n\n')
            assert len(original) == len(labels)
            selected = []
            for i,(path,route,pcm) in enumerate(labels):
                key = name,path,route
                baseline,stage = args.previous[key]
                assert pcm == baseline['pcm'] == stage['pcm']
                assert s.sha(original[i]) == stage['stream']
                if baseline['stream'] != stage['stream']:
                    selected.append(i)
            if selected:
                batch = ''.join(jobs[i] for i in selected)
                updated = subprocess.check_output([exe], input=batch.encode()).strip().split(b'\n\n')
                for i,raw in zip(selected,updated,strict=True):
                    x,y = (np.loadtxt(io.BytesIO(b),delimiter=',',skiprows=1) for b in (original[i],raw))
                    np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(y,2,axis=1))
                    original[i] = raw
            output = original
        else:
            output = subprocess.check_output([exe], input=''.join(jobs).encode()).strip().split(b'\n\n')
        if not args.freeze:
            # Cache only the pitch/target rows, never waveforms.
            (args.work / (name + '.trace')).write_bytes(b'\n\n'.join(output))
        for (path, route, digest), raw in zip(labels, output, strict=True):
            stream = s.sha(raw)
            hashes.append(dict(id=name, path=path, route=route, pcm=digest, stream=stream))
            a = np.loadtxt(io.BytesIO(raw), delimiter=',', skiprows=1)
            assert np.isfinite(a).all()
            x = (a[:, 0] - pad) / sr - .39
            y = np.full(len(x), np.nan)
            ok = a[:, 1] == 1
            y[ok] = 1200 * np.log2(a[ok, 2] / nominal)
            if path not in s.DESIGN:
                measured[f'{name}_{path}_{route}'] = y
                continue
            base = 'notch' if path == 'dip' else 'fixed'
            key = f'{name}_{base}_{route}'
            amp, move, clock = shifted[path]
            before = x < s.DESIGN[path][0]
            np.testing.assert_array_equal(measured[key][before], y[before])
            mapped = np.interp(x, t, clock)
            idx = np.where(abs(mapped - x) < 1e-8, x, mapped)
            for result, values in [(own, measured), (frozen, controls)]:
                ref = np.where(abs(values[key]) < 50, values[key], np.nan)
                fixed = np.interp(idx, x, ref, left=np.nan, right=np.nan)
                result.append(s.metric(r, path, route, amp, x, y, fixed, np.interp(x, t, move), nominal))
    return measured, own, frozen, hashes


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('app', 'core', 'audio', 'work', 'out', 'controls'):
        p.add_argument('--'+arg, type=Path, required=True)
    p.add_argument('--freeze', action='store_true')
    p.add_argument('--jobs', type=int, default=1)
    p.add_argument('--refresh', type=Path, help='Earlier capture matching the restricted revision protocol')
    p.add_argument('--anchor', help='Expected SHA-256 of the earlier build')
    a = p.parse_args()
    if a.refresh:
        assert not a.freeze and a.anchor
        earlier = a.refresh/'observed/travel'
        assert json.loads((earlier/'identity.json').read_text())['core'] == a.anchor
        previous = zip(s.read(BASE/'hashes.csv'), s.read(earlier/'hashes.csv'), strict=True)
        a.previous = {}
        for x,y in previous:
            key = ('id','path','route')
            assert all(x[k] == y[k] for k in key)
            a.previous[tuple(x[k] for k in key)] = (x,y)
        assert len(a.previous) == 2688
    a.work.mkdir(exist_ok=True, parents=True)
    a.out.mkdir(exist_ok=True, parents=True)
    exe = a.work / 'travel'
    subprocess.run(['g++', '-std=c++17', '-O3', '-Wall', '-Wextra', '-Werror',
                    '-I'+str(a.app/'app/src/main/cpp'), s.HERE/'jobs.cpp', a.core, '-pthread', '-o', exe], check=True)
    (a.out / 'identity.json').write_text(json.dumps(dict(
        core=s.sha(a.core.read_bytes()), probe=s.sha(exe.read_bytes()),
        generator=s.sha(Path(s.__file__).read_bytes())), indent=2) + '\n')
    catalog = {r['id']: r for r in s.read(a.audio / 'catalog.csv')}
    roster = s.choose(a.audio)
    assert [{k: str(v) for k, v in r.items()} for r in roster] == s.read(BASE / 'plan.csv')
    refs = {}
    if not a.freeze:
        with np.load(a.controls, allow_pickle=False) as saved:
            refs = dict(saved)
    matched, fixed, hashes, measured = [], [], [], {}
    with ThreadPoolExecutor(a.jobs) as pool:
        for n, (traces, own, frozen, manifest) in enumerate(pool.map(
                lambda r: capture(a, r, catalog[r['id']], exe, refs), roster), 1):
            measured.update(traces)
            matched.extend(own)
            fixed.extend(frozen)
            hashes.extend(manifest)
            if n % 16 == 0:
                print('Travel', n, '/', len(roster), flush=True)
    previous = [r for r in s.read(BASE/'hashes.csv') if not a.freeze or r['path'] not in s.DESIGN]
    for old, new in zip(previous, hashes, strict=True):
        for key in ('id', 'route', 'path', 'pcm'):
            assert old[key] == new[key]
    assert len(measured) == 768
    if a.freeze:
        assert hashes == previous
        np.savez_compressed(a.controls, **measured)
        print('Verified all 768 archived dev1 control traces.')
        return
    assert len(matched) == len(fixed) == 1920
    assert measured.keys() == refs.keys()
    print('Changed control pitches:', sum(not np.array_equal(v, refs[key], equal_nan=True)
                                          for key, v in measured.items()))
    s.save(a.out/'hashes.csv', hashes)
    if a.refresh:
        rechecks = []
        for row in hashes:
            x, y = a.previous[row['id'],row['path'],row['route']]
            if x['stream'] != y['stream']:
                rechecks.append(dict(**row,anchor=y['stream']))
            else:
                assert row['stream'] == y['stream']
        if rechecks:
            s.save(a.out/'travel-follow.csv',rechecks)
        print('Travel revision replayed',len(rechecks),'retained',len(hashes)-len(rechecks))
    for label, rows in [('own', matched), ('fixed', fixed)]:
        summary = s.summarize(rows)
        s.save(a.out/(label + '-trials.csv'), rows)
        s.save(a.out/(label + '-summary.csv'), summary)
        print(label, summary[:2])


if __name__ == '__main__':
    main()
