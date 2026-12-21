"""Replay the v0.0.16 host checks. No Android SDK or device is simulated."""
import argparse
import csv
import gzip
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
TEST = HERE.parents[1]
DEV = TEST.parent
REF = DEV / 'validation/v015'
BASE = REF / 'host/release'
sys.path.insert(0, str(TEST))
from gemini.run_suites import core_sources

SIDECAR = 'test_v005_treble_sidecar_48k.cpp'
TIMING = '6. 48 kHz Single-Core CPU Occupancy & Conditional Wake Budget'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_module(path):
    spec = spec_from_file_location(path.stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(path):
    return json.loads(path.read_text())


def rows(path):
    with (gzip.open(path, 'rt', newline='') if path.suffix == '.gz' else path.open(newline='')) as f:
        return list(csv.DictReader(f))


def write_csv(path, data):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def link(src, archive, dest):
    cpp = src / 'app/src/main/cpp'
    dest.mkdir(exist_ok=True)
    obj = dest / 'core.a'
    obj.symlink_to(archive.resolve())
    info = dict(core_sha256=digest(obj), core_files=core_sources(cpp))
    (dest / 'build.json').write_text(json.dumps(info) + '\n')
    return info


def guards(args):
    with TemporaryDirectory() as temp:
        link(args.app, args.core, Path(temp))
        cmd = [sys.executable, TEST / 'release9/guard.py', '--app', args.app,
               '--audio', args.audio, '--out', args.out, '--jobs', '1',
               '--build', temp, args.stage]
        try:
            subprocess.run(cmd, check=True)
        finally:
            # Symlink resolution in the historical suite can expose host paths.
            name = dict(daily='run.log', gemini='gemini.log').get(args.stage)
            if name and (args.out / 'host' / name).is_file():
                log = args.out / 'host' / name
                data = log.read_text().replace(str(args.core.resolve()), 'core.a')
                log.write_text(data.replace(str(args.out.resolve()), '.'))


def ambient(args):
    # The comparison algorithm reads the VERSIONS tuple from its module.
    ambient_test = load_module(TEST / 'release15/ambient/run.py')
    ambient_test.VERSIONS = ('v015', 'v016')
    folder = args.out / 'ambient'
    folder.mkdir(exist_ok=True)
    with TemporaryDirectory() as temp:
        left, right = [Path(temp) / d for d in ['a', 'b']]
        old = link(args.old_app, args.old_core, left)
        assert old['core_sha256'] == read(REF / 'metadata/host.json')['core_sha256']
        link(args.app, args.core, right)
        opts = SimpleNamespace(old=args.old_app, new=args.app, left=left, right=right)
        ambient_test.capture(opts, folder)
    ambient_test.compare(folder, False)
    baseline = [r for r in rows(REF / 'ambient/trials.csv') if r['version'] == 'v015']
    check = [r for r in rows(folder / 'trials.csv') if r['version'] == 'v015']
    for prior, current in zip(baseline, check, strict=True):
        for k in prior.keys() - {'changed_hops'}:
            assert prior[k] == current[k], (k, prior[k], current[k])


def repeat(args):
    """Re-link only the unmodified timing suite. Preserve the first verdict."""
    first = read(args.out / 'host/suites/results.json')
    assert first['core_lib_sha256'] == digest(args.core)
    dest = args.out / 'repeat'
    dest.mkdir()  # Each release report permits one distinct repeat.
    cmd = [sys.executable, TEST / 'gemini/run_suites.py', args.app / 'app/src/main/cpp',
           dest, '--core-lib', args.core, '--jobs', '1', '--no-fixtures', '--only', SIDECAR]
    code = subprocess.run(cmd).returncode
    report = dest / 'results.json'
    data = read(report)
    data.update(cpp_dir='app/src/main/cpp', core_lib='core.a')
    report.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    assert data['suites_total'] == 1 and data['suites'][0]['suite'] == SIDECAR
    for k in ['core_lib_sha256','flags','compiler','hygiene','jni_portable','no_fixtures']:
        assert first[k] == data[k], k
    old = next(s for s in first['suites'] if s['suite'] == SIDECAR)
    new = data['suites'][0]
    def fixed_lines(s):
        return [x for x in s['lines'] if x.startswith(('[PASS]', '[FAIL]', '[SKIP]')) and TIMING not in x]
    assert fixed_lines(old) == fixed_lines(new)
    verdict = 'passed' if new['passed'] else 'failed'
    timing, = [x for x in new['lines'] if TIMING in x]
    print(timing)
    (dest / 'README.md').write_text(
        '# Separate repeat of the 48 kHz suite\n\n'
        'The original suite was relinked against the same release archive and rerun in isolation. '
        'The source hashes and all functional test lines matched the first run. '
        f'The wall-time check {verdict} on repeat. The original run remains in '
        '[the complete suite results](../host/suites/results.json).\n\n'
        f'`{timing}`\n')
    raise SystemExit(code)


def sanitize(args):
    with TemporaryDirectory() as temp:
        link(args.app, args.core, Path(temp))
        env = dict(os.environ, APP=str(args.app), BIN=temp, DETECT_LEAKS='0')
        with (args.out / 'sanitize.log').open('w') as log:
            subprocess.run(['bash', TEST / 'release10/output/sanitize.sh'], check=True,
                           env=env, stdout=log, stderr=subprocess.STDOUT)
    print((args.out / 'sanitize.log').read_text())


def source(args):
    # Check immutable project settings, generated-file ignore status and JavaScript.
    script = (TEST / 'release15/host/source.py').read_text()
    for old, new in [('versionCode 15','versionCode 16'), ('versionCode 14','versionCode 15'),
                     ('0.0.15','0.0.16'), ('0.0.14','0.0.15'),
                     ('v=15','v=16'), ('changelog015_', 'changelog016_')]:
        assert old in script
        script = script.replace(old, new)
    with (args.out / 'static.log').open('w') as f:
        subprocess.run([sys.executable, '-', args.old_app, args.app],
                       input=script, text=True, check=True, stdout=f)
    print((args.out / 'static.log').read_text())
    # Reuse the history test with the new badge, locale keys, and release count.
    m = load_module(TEST / 'history15/check.py')
    m.CODE, m.VERSION = 16, '0.0.16'
    sys.argv = ['check.py', '--app', str(args.app), '--out', str(args.out / 'history.json'),
                '--java', '--qt', '--portable']
    m.main()


def low_rates(args):
    # Only replay the candidate. The baseline digests and counts are frozen.
    import numpy as np
    import io
    driver = load_module(TEST / 'release14/field/build.py')
    dataset = rows(REF / 'host/low-rates.csv')
    assert len(dataset) == 96
    with TemporaryDirectory() as temp:
        player, pcm = Path(temp) / 'player', Path(temp) / 'sweep.f32'
        driver.build(args.app, args.core, player)
        results = []
        for r in dataset:
            rate, end = int(r['rate']), float(r['limit_hz'])
            assert end == rate * .41
            a, delay, b = float(r['margin']), float(r['delay']), .62
            t = np.arange(rate * 1.25) / rate
            x = .018 * (np.where((t > .08) & (t < b), np.sin(2*np.pi*end*.86*t), 0)
                       + np.where(t > b, np.sin(2*np.pi*(end*(1-a)*t + np.maximum(t-b-delay,0)*end*.008)),0))
            x.astype('<f4').tofile(pcm)
            raw = subprocess.check_output([player, str(rate), r['mode'], pcm])
            data = np.loadtxt(io.BytesIO(raw), delimiter=',', skiprows=1)
            assert np.isfinite(data).all()
            record = {k:v for k,v in r.items() if not k.startswith(('v014_', 'unguarded_'))}
            record.update(v016_over=int(sum(data[:,2] > end)), v016_sha256=hashlib.sha256(raw).hexdigest())
            results.append(record)
        write_csv(args.out / 'low-rates.csv', results)
        print('Over-limit frames', sum(int(r['v015_over']) for r in results),
              sum(r['v016_over'] for r in results))
        print('Different streams', sum(r['v015_sha256'] != r['v016_sha256'] for r in results))


def summary(args):
    result = read(args.out / 'host/suites/results.json')
    dyn = read(args.out / 'dynamics/run.json')
    core = result['core_lib_sha256']
    assert core == dyn['core_archive_sha256'] == digest(args.core)
    assert core == read(args.out / 'ambient/builds.json')['v016']['core_sha256']
    assert all(digest(args.app / 'app/src/main/cpp' / f) == h for f,h in dyn['sources'].items())
    assert result['jni_portable']['passed'] and result['suites_total'] == 20
    assert result['no_fixtures'] and result['optional_fixture_checks_skipped'] == 19
    assert len(rows(args.out / 'low-rates.csv')) == 96
    assert 'PASS instrumented lifecycle' in (args.out / 'sanitize.log').read_text()
    assert read(args.out / 'history.json')['versionCode'] == 16
    print('Gemini:', result['active_checks_passed'], 'active checks passed,',
          result['checks_failed'], 'failed')
    counts, changes = [], []
    key_columns = {'host/trials.csv':4, 'host/transitions.csv':5, 'host/limits.csv':3,
                   'live-reference.csv':3, 'host/frames.csv':6, 'dynamics/trials.csv':6,
                   'dynamics/summary.csv':4, 'dynamics/gaps.csv':4, 'dynamics/phase.csv':6,
                   'dynamics/recorded.csv':4, 'dynamics/recorded-frames.csv':5,
                   'dynamics/frames.csv.gz':7}
    for name, size in key_columns.items():
        prior, current = rows(BASE/name), rows(args.out/name)
        assert list(prior[0]) == list(current[0]) and len(prior) == len(current), name
        keys = [tuple(a.values())[:size] for a in prior]
        assert len(set(keys)) == len(keys) and keys == [tuple(b.values())[:size] for b in current], name
        n = sum(a != b for a,b in zip(prior, current))
        counts.append(dict(name=name, rows=len(current), different_rows=n))
        for key, a, b in zip(keys, prior, current):
            if a != b:
                changes.extend(dict(table=name, case='|'.join(key), field=k, v015=a[k], v016=b[k])
                               for k in a if a[k] != b[k])
    write_csv(args.out / 'paired.csv', counts)
    if changes:
        write_csv(args.out / 'changes.csv', changes)
    for row in counts:
        print(*row.values())
    assert sum(r['status']=='PASS' for r in rows(args.out/'host/trials.csv')) == 259
    assert result['active_checks_passed'] + result['checks_failed'] == 250
    if result['checks_failed']:
        assert result['failed_suite_names'] == [SIDECAR] and result['checks_failed'] == 1
        failures = [x for s in result['suites'] for x in s['lines'] if x.startswith('[FAIL]')]
        assert len(failures) == 1 and TIMING in failures[0]
        print('WARNING: 249 functional checks passed but the original wall-time check failed.')
    else:
        assert result['suites_passed'] == 20


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    stages = dict.fromkeys(['gemini','daily','dynamics','live'], guards)
    stages.update(ambient=ambient, low_rates=low_rates, sanitize=sanitize, source=source,
                  summary=summary, repeat=repeat)
    parser.add_argument('stage', choices=stages)
    parser.add_argument('--core', required=True, type=Path)
    parser.add_argument('--old-core', type=Path)
    parser.add_argument('--old-app', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--audio', type=Path, default=DEV.parent/'InstrumentTuner110_RealAudio')
    parser.add_argument('--app', type=Path, default=DEV.parent/'InstrumentTuner110_Android')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Keep assertions enabled')
    if args.stage in ('source','ambient') and not args.old_app:
        parser.error('--old-app required')
    if args.stage == 'ambient' and not args.old_core:
        parser.error('--old-core required')
    args.out.mkdir(parents=True, exist_ok=True)
    os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
    stages[args.stage](args)
