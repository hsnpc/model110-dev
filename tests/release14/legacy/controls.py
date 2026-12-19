"""Run the independent attack, octave, bass and upper-note controls against v0.0.13."""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


DEV = Path(__file__).resolve().parents[3]
BASE = DEV / 'validation/v013'
OCTAVE = DEV / 'tests/release13/octave'
ATTACKS = DEV / 'tests/release12/attacks'
CONTROLS = DEV / 'tests/release13/controls'
sys.path.insert(0, str(OCTAVE))
import check as octave
sys.path.insert(0, str(CONTROLS))
import score as bass
import capture


def records(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def run(script, *args):
    subprocess.run([sys.executable, script, *args], check=True)


def octave_panel(root, out):
    rows = []
    old = octave.load(BASE / 'octave', 'v013')
    new = octave.load(root / 'octave', 'v014')
    for a, b in zip(old, new, strict=True):
        assert a['pcm_sha256'] == b['pcm_sha256']
        assert all(len(a[k]) == len(b[k]) for k in ('prior','track'))
        b['changed'] = int(any(a[k] != b[k] for k in ('prior','track')))
    for name, data in (('v013', old), ('v014', new)):
        for scene in octave.SCENES:
            group = [r for r in data if r['scenario'] == scene]
            fields = ('established','acquired','any_high','false_octave',
                      'missed_upper','low','high','other','silent','changed')
            rows.append(dict(build=name, scenario=scene, n=len(group),
                        **{k:sum(int(r.get(k,0)) for r in group) for k in fields}))
    octave.save(out / 'octave.csv', rows)


def octave_timing(root, out):
    """Report the first confirmed real octave even if it misses the frozen deadline."""
    results = []
    for tag, source in [('v013', BASE / 'attacks/candidate'), ('v014', root / 'main')]:
        cases = {r['case']:r for r in records(source / 'inputs.csv') if r['kind'] == 'real_octave'}
        with gzip.open(source / 'frames.csv.gz', 'rt') as f:
            frames = [r for r in csv.DictReader(f) if r['case'] in cases]
        for key, r in cases.items():
            rate, onset = int(r['sr']), int(r['onset'])
            guide, prior = float(r['guide']), float(r['prior'])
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
                    seq += ('G' if near(hz, guide) else 'P' if near(hz, prior) else 'X' if hz else '-')
                i = seq.find('GGG')
                n = sum(t < 500 for t in elapsed)
                results.append(dict(case=key, mode=mode, build=tag, guide_hz=guide,
                               prior_hz=prior, first_ms=elapsed[i] if i>=0 else '',
                               stable_ms=elapsed[i+2] if i>=0 else '', within_500_ms=seq[:n],
                               following=seq[n:]))
    octave.save(out / 'octave_timing.csv', results)


def audit(root, out):
    out.mkdir(parents=True, exist_ok=True)
    octave_panel(root, out)
    octave_timing(root, out)
    before = bass.collect(BASE / 'controls/v013')
    after = bass.collect(root / 'controls')
    bass.compare(before, after, out)
    bass.write(out / 'bass_groups.csv', list(bass.aggregate(after[0]).values()))
    bass.write(out / 'bass_pairs.csv', bass.pairs(after[0]))
    bass.write(out / 'bass_trials.csv', list(after[0].values()))
    for group, path in [('main', 'attacks'), ('extra', 'attacks/supplement')]:
        run(ATTACKS / 'score.py', BASE / path / 'candidate', root / group, '--out', out / group)
    old_play, = {r['play_sha256'] for r in records(BASE / 'field/v013-primary.csv')}
    play = json.loads((root / 'octave/v014.json').read_text())['play_sha256']
    assert json.loads((BASE / 'octave/v013.json').read_text())['play_sha256'] == old_play
    for name in ('main', 'extra'):
        meta = json.loads((root / name / 'capture.json').read_text())
        assert meta['play_sha256'] == play and meta['core_sha256'] == after[2]['core_sha256']
    for manifest in (root.parent / 'raw').glob('*.csv'):
        assert {r['play_sha256'] for r in records(manifest)} == {play}


def main(args):
    if not __debug__:
        raise ValueError('Enable Python assertions')
    root = args.root / 'controls'
    out = root / 'tables'
    if not args.verify and args.build and out.exists():
        play = json.loads((root / 'octave/v014.json').read_text())['play_sha256']
        core = json.loads((root / 'main/capture.json').read_text())['core_sha256']
        if octave.sha(args.build / 'play') != play or octave.sha(args.build / 'core.a') != core:
            raise ValueError('Use a fresh output directory for another build')
        args.verify = True
    if args.verify:
        with TemporaryDirectory() as tmp:
            test = Path(tmp)
            audit(root, test)
            assert {p.relative_to(test) for p in test.rglob('*.csv')} == {
                   p.relative_to(out) for p in out.rglob('*.csv')}
            for p in test.rglob('*.csv'):
                assert p.read_bytes() == (out / p.relative_to(test)).read_bytes(), p.name
        print('Verified paired attack, bass and octave controls')
        return
    if not (args.build and args.cpp and args.audio):
        raise ValueError('Provide --build, --cpp and --audio for new captures')
    binary = args.build / 'play'
    sha = octave.sha(binary)
    (root / 'octave').mkdir(parents=True)
    def attack(group):
        with TemporaryDirectory() as work:
            run(ATTACKS / 'run.py', '--work', work, '--build', args.build, '--cpp', args.cpp,
                '--audio', args.audio, '--out', root / group, *(['--supplement'] if group == 'extra' else []))

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        runs = [pool.submit(attack, 'main'),
                pool.submit(capture.main, args.build, args.cpp, root / 'controls'),
                pool.submit(octave.replay, binary, root / 'octave', 'v014'),
                pool.submit(attack, 'extra')]
        for task in runs:
            task.result()
    assert sha == octave.sha(binary)
    audit(root, out)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('--build', type=Path)
    cli.add_argument('--cpp', type=Path)
    cli.add_argument('--audio', type=Path)
    cli.add_argument('--jobs', type=int, default=3, choices=range(1,5))
    cli.add_argument('--verify', action='store_true')
    main(cli.parse_args())
