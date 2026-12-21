"""v0.0.15 MONO transition, octave, bass and pitch-conflict replay."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import phase

DEV = Path(__file__).resolve().parents[3]
BASE = DEV / 'validation/v014/legacy/controls'
TEST = DEV / 'tests'
ATTACKS = TEST / 'release12/attacks'
sys.path.insert(0, str(TEST / 'release13/octave'))
import check as octave
sys.path.insert(0, str(TEST / 'release13/controls'))
import score as bass
import capture


def records(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def attack(args, panel):
    cmd = [sys.executable, ATTACKS / 'run.py', '--build', args.build, '--cpp', args.cpp,
           '--out', args.out / panel]
    if args.pcm:
        subprocess.run([*cmd, '--work', args.pcm / panel], check=True)
    else:
        with TemporaryDirectory() as tmp:
            subprocess.run([*cmd, '--work', tmp, '--audio', args.audio,
                            *(['--supplement'] if panel == 'extra' else [])], check=True)


def octave_checks(root, out):
    old = octave.load(BASE / 'octave', 'v014')
    new = octave.load(root / 'synthetic', 'v015')
    for a, b in zip(old, new, strict=True):
        assert a['pcm_sha256'] == b['pcm_sha256']
        assert all(len(a[k]) == len(b[k]) for k in ('prior', 'track'))
        b['changed'] = int(any(a[k] != b[k] for k in ('prior', 'track')))
    rows = []
    for tag, data in (('v014', old), ('v015', new)):
        for scene in octave.SCENES:
            group = [r for r in data if r['scenario'] == scene]
            keys = ('established', 'acquired', 'any_high', 'false_octave',
                    'missed_upper', 'low', 'high', 'other', 'silent', 'changed')
            rows.append(dict(build=tag, scenario=scene, n=len(group),
                             **{k: sum(int(r.get(k, 0)) for r in group) for k in keys}))
    phase.save(out / 'octave.csv', rows)


def octave_timing(root, out):
    """Include the first triple even if its last reading is late."""
    results = []
    for tag, source in [('v014', BASE / 'main'), ('v015', root / 'main')]:
        cases = {r['case']: r for r in records(source / 'inputs.csv') if r['kind'] == 'real_octave'}
        with gzip.open(source / 'frames.csv.gz', 'rt') as stream:
            frames = [r for r in csv.DictReader(stream) if r['case'] in cases]
        for key, case in cases.items():
            rate, onset = int(case['sr']), int(case['onset'])
            guide, prior = float(case['guide']), float(case['prior'])

            def near(f, ref):
                return ref * 2**(-1/24) <= f <= ref * 2**(1/24)

            for mode in ('standard', 'strong'):
                seq, elapsed = '', []
                for frame in frames:
                    if frame['case'] != key or frame['mode'] != mode:
                        continue
                    t = 1000 * (int(frame['sample']) - onset) / rate
                    if t < 0:
                        continue
                    elapsed.append(round(t, 3))
                    hz = float(frame['hz']) if frame['tracked'] == '1' else 0.0
                    seq += 'G' if near(hz, guide) else 'P' if near(hz, prior) else 'X' if hz else '-'
                i = seq.find('GGG')
                n = sum(t < 500 for t in elapsed)
                results.append(dict(case=key, mode=mode, build=tag, guide_hz=guide,
                                    prior_hz=prior, first_ms=elapsed[i] if i >= 0 else '',
                                    stable_ms=elapsed[i+2] if i >= 0 else '',
                                    within_500_ms=seq[:n], following=seq[n:]))
    phase.save(out / 'octave_timing.csv', results)


def recorded_pairs(root, out):
    tables = []
    for tag, expected in [('v014', BASE / 'main'), ('v015', root / 'main')]:
        p = root / ('pairs/' + tag + '.csv')
        meta = json.loads(p.with_suffix('.json').read_text())
        assert meta['table_sha256'] == phase.sha(p)
        assert meta['core_sha256'] == json.loads((expected / 'capture.json').read_text())['core_sha256']
        tables.append(records(p))
    rows = []
    known = {v for group in ('main', 'extra') for r in records(BASE / group / 'inputs.csv')
             for k, v in r.items() if k.startswith('sha')}
    ids = {r[k] for r in tables[0] for k in ['low_source', 'upper_source']}
    assert len(ids) == 20 and not known.intersection(ids)
    assert len(tables[0]) == 80
    for a, b in zip(*tables, strict=True):
        for key in list(a)[:list(a).index('previous')]:
            assert a[key] == b[key]
        for r in (a, b):
            assert int(r['before_ok']) == int('LLL' in r['previous'])
            assert int(r['hit']) == int('HHH' in r['track'])
        rows.append(dict(case=a['case'], family=a['family'], mode=a['mode'],
                         old_hit=a['hit'], new_hit=b['hit'], old_ms=a['stable_ms'],
                         new_ms=b['stable_ms'], old_before=a['before_ok'], new_before=b['before_ok'],
                         stream_changed=int(a['stream_sha256'] != b['stream_sha256'])))
    phase.save(out / 'recorded_pairs.csv', rows)
    print('Independent pairs', len(rows), 'stream changes', sum(r['stream_changed'] for r in rows))
    for mode in ['standard', 'strong']:
        subset = [r for r in rows if r['mode'] == mode]
        print(mode, *(sum(int(r[k]) for r in subset) for k in ['old_hit', 'new_hit', 'new_before']))


def isolated(root):
    folder = root / 'isolated'
    if not folder.exists():
        return
    meta = json.loads((folder / 'identity.json').read_text())
    for name, sha in meta['tables'].items():
        assert phase.sha(folder / name) == sha
    rows = records(folder / 'attack_hashes.csv')
    assert len(rows) == 696
    assert meta['base_core'] == json.loads((BASE / 'main/capture.json').read_text())['core_sha256']
    for row in rows:
        assert int(row['identical']) == int(row['sha256'] == row['baseline_sha256'])
    print('Isolated change', sum(int(r['identical']) for r in rows), 'of', len(rows), 'streams unchanged')
    before = octave.load(BASE / 'octave', 'v014')
    after = records(folder / 'synthetic.csv')
    for x, y in zip(before, after, strict=True):
        assert x['pcm_sha256'] == y['pcm_sha256']
        assert all(int(y[k]) == n for k, n in octave.flags(y['prior'], y['track'], y['scenario']).items())
    dev = records(folder / 'phase_dev.csv')
    assert len(dev) == 120
    assert all(r['reference'] == b['track'] for r, b in
               zip(dev, records(root / 'phase/v014.csv')[:120], strict=True))


def audit(root, out, source_dir=None):
    isolated(root)
    if (root / 'identity.json').exists():
        meta = json.loads((root / 'identity.json').read_text())
        host = root.parent / 'metadata/host.json'
        if host.exists():
            assert meta['core_sha256'] == json.loads(host.read_text())['core_sha256']
        if source_dir:
            for unit, digest in meta['sources'].items():
                assert phase.sha(source_dir / 'mono' / unit) == digest, unit
        for panel in ('main/capture', 'extra/capture', 'bass/capture', 'pairs/v015'):
            assert json.loads((root / (panel + '.json')).read_text())['core_sha256'] == meta['core_sha256']
        for panel in ('phase/v015', 'energy/v015'):
            assert json.loads((root / (panel + '.json')).read_text())['driver_sha256'] == meta['jobs_sha256']
        for panel in ('synthetic/v015', 'main/capture', 'extra/capture'):
            assert json.loads((root / (panel + '.json')).read_text())['play_sha256'] == meta['play_sha256']
    out.mkdir(parents=True, exist_ok=True)
    recorded_pairs(root, out)
    phase.compare(root / 'phase', out)
    if (root / 'energy').exists():
        import energy
        for tag in ('v014', 'v015'):
            def identity(panel):
                return json.loads((root / panel / (tag + '.json')).read_text())['driver_sha256']
            assert identity('energy') == identity('phase')
        phase.compare(root / 'energy', out, energy.cases, energy.render, 'energy_comparison.csv')
    octave_checks(root, out)
    octave_timing(root, out)
    before = bass.collect(BASE / 'controls')
    after = bass.collect(root / 'bass')
    bass.compare(before, after, out)
    phase.save(out / 'bass_groups.csv', list(bass.aggregate(after[0]).values()))
    phase.save(out / 'bass_pairs.csv', bass.pairs(after[0]))
    phase.save(out / 'bass_trials.csv', list(after[0].values()))
    play = json.loads((root / 'synthetic/v015.json').read_text())['play_sha256']
    for panel in ('main', 'extra'):
        meta = json.loads((root / panel / 'capture.json').read_text())
        assert meta['play_sha256'] == play and meta['core_sha256'] == after[2]['core_sha256']
        assert records(root / panel / 'inputs.csv') == records(BASE / panel / 'inputs.csv')
        subprocess.run([sys.executable, ATTACKS / 'score.py', BASE / panel, root / panel,
                        '--out', out / panel], check=True)


def main(args):
    if not __debug__:
        raise ValueError('Enable Python assertions')
    out = args.out
    if args.verify:
        with TemporaryDirectory() as tmp:
            test = Path(tmp)
            audit(out, test, args.cpp)
            tables = out / 'tables'
            files = {p.relative_to(test) for p in test.rglob('*.csv')}
            assert files == {p.relative_to(tables) for p in tables.rglob('*.csv')}
            for p in files:
                assert (test / p).read_bytes() == (tables / p).read_bytes(), p.name
        print('Reproduced all v0.0.15 control tables')
        return
    if not (args.cpp and args.build and args.jobs_cpp and args.audio):
        raise ValueError('Specify --cpp --build --jobs-cpp and --audio')
    if not args.old_build and not (out / 'pairs/v014.csv').exists():
        raise ValueError('Use --old-build to capture the reference pairs and phase checks')
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for name in ('core.a', 'play'):
            (tmp / name).symlink_to((args.build / name).resolve())
        (tmp / 'jobs.cpp').symlink_to(args.jobs_cpp.resolve())
        args.build = tmp
        play = args.build / 'play'
        (out / 'synthetic').mkdir(parents=True)
        (out / 'phase').mkdir(exist_ok=True)
        (out / 'pairs').mkdir(exist_ok=True)
        jobs = tmp / 'jobs'
        subprocess.run([os.getenv('CXX', 'g++'), '-std=c++17', '-O3', '-Wall', '-Wextra',
                        '-Werror', '-I' + str(args.cpp), tmp / 'jobs.cpp', tmp / 'core.a',
                        '-pthread', '-o', jobs], check=True)
        def capture_pairs(build, tag):
            subprocess.run([sys.executable, Path(__file__).with_name('pairs.py'),
                            '--build', build, '--jobs-cpp', args.jobs_cpp, '--audio', args.audio,
                            '--cpp', args.cpp, '--out', out / ('pairs/' + tag + '.csv')], check=True)

        if args.old_build:
            assert (args.old_build / 'jobs.cpp').read_bytes() == args.jobs_cpp.read_bytes()
            phase.capture((args.old_build / 'jobs').resolve(), out / 'phase/v014.csv')
            capture_pairs(args.old_build, 'v014')
        with ThreadPoolExecutor(args.workers) as pool:
            tasks = [pool.submit(capture_pairs, tmp, 'v015'),
                     pool.submit(attack, args, 'main'),
                     pool.submit(octave.replay, play, out / 'synthetic', 'v015'),
                     pool.submit(capture.main, args.build, args.cpp, out / 'bass'),
                     pool.submit(phase.capture, jobs, out / 'phase/v015.csv'),
                     pool.submit(attack, args, 'extra')]
            for job in tasks:
                job.result()
        audit(out, out / 'tables')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, required=True)
    for flag in ('build', 'cpp', 'audio', 'pcm', 'old-build', 'jobs-cpp'):
        cli.add_argument('--' + flag, type=Path)
    cli.add_argument('--workers', type=int, default=1, choices=range(1, 5))
    cli.add_argument('--verify', action='store_true')
    main(cli.parse_args())
