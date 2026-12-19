"""Verify v0.0.13 result archives and the matching Android project."""
import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REF = ROOT / 'validation/v013'
BASE = ROOT / 'validation/v012'
os.environ.update(PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def table(path):
    with path.open(newline='') as src:
        return list(csv.DictReader(src))


def read(path):
    return json.loads(path.read_text())


def digests(path):
    rows = [row.split('  ', 1) for row in path.read_text().splitlines()]
    hashes = {name: value for value, name in rows}
    assert rows and len(hashes) == len(rows)
    return hashes


def verify(archive):
    manifest = digests(REF / 'checksums.sha256')
    for name, value in manifest.items():
        path = (ROOT / name).resolve()
        assert ROOT in path.parents and sha(path) == value, name
    print('Verified development kit files', len(manifest), flush=True)
    app = digests(REF / 'app-files.sha256')
    old = digests(BASE / 'app-files.sha256')
    info = read(REF / 'metadata/archive.json')
    history = read(REF / 'metadata/history.json')
    assert history['versionName'] == '0.0.13' and history['versionCode'] == 13
    assert all(app[k] == v for k, v in history['input_sha256'].items())
    assert history['portable']['link'] == 'pass' and len(history['history']['qt_webengine']) == 4
    assert len(app) == info['public_files'] == 75
    assert app.keys() == old.keys() and old['README.md'] == app['README.md']
    assert sorted(k for k in app if old[k] != app[k]) == info['changed_from_v012']
    assert len((REF/'metadata/rebuild.log').read_text().splitlines()) == 4
    assert sum(line.startswith('PASS ') for line in (REF/'field/view-check.log').read_text().splitlines()) == 4
    assert 'PASS instrumented lifecycle' in (REF / 'metadata/sanitizer.log').read_text()
    if archive:
        assert sha(archive) == info['sha256'] and archive.stat().st_size == info['bytes']
        prefix = 'InstrumentTuner110_Android/'
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None and len(z.namelist()) == info['members']
            assert {prefix+n for n in set(app) | {'local.properties'}} == set(z.namelist())
            for name, digest in app.items():
                assert sha256(z.read(prefix+name)).hexdigest() == digest, name
            assert b'/local.properties' in z.read(prefix+'.gitignore').splitlines()
            assert z.getinfo(prefix+'gradlew').external_attr >> 16 & 0o100
        print('Verified source archive files', info['members'], flush=True)
    bins = read(REF / 'metadata/binary-digests.json')
    assert bins == read(REF / 'regression/binary-digests.json')
    motion = read(REF / 'protection/run.json')
    assert set(bins) == {'v012', 'v013'}
    for tag, binary in bins.items():
        product = read((REF if tag == 'v013' else BASE) / 'build.json')
        assert product['core_sha256'] == binary['core.a']
        assert product['binary_sha256'] == binary['jobs']
        for unit in ('jobs', 'play', 'core'):
            assert motion[tag+'_'+unit] == binary['core.a' if unit == 'core' else unit]
        assert read(REF / 'octave' / (tag+'.json'))['play_sha256'] == binary['play']
        assert read(REF / 'controls' / tag / 'capture.json')['core_sha256'] == binary['core.a']
        for subset in ('attacks', 'attacks/supplement'):
            base = REF if tag == 'v013' else BASE
            receipt = read(base / subset / 'candidate/capture.json')
            assert receipt['play_sha256'] == binary['play'] and receipt['core_sha256'] == binary['core.a']
        for suffix, n in (('primary', 216), ('stress', 188)):
            rows = table(REF / 'field' / (tag+'-'+suffix+'.csv'))
            assert len(rows) == n and {r['play_sha256'] for r in rows} == {binary['play']}
    for name, count in [('legacy/v013',18), ('legacy/v013_extra',4), ('piano/v013',54)]:
        rows = table(REF / (name+'.csv'))
        assert len(rows) == count and {r['play_sha256'] for r in rows} == {bins['v013']['play']}
    print('Verified host build and capture identities', flush=True)


def rescore(tmp):
    def run(script, *args):
        print('Checking', script, flush=True)
        return subprocess.check_output([sys.executable, '-B', HERE/script, *args], cwd=ROOT)

    def compare(folder):
        files = list((tmp / folder).rglob('*.csv'))
        assert files, folder
        for f in files:
            target = REF / f.relative_to(tmp)
            assert sha(f) == sha(target), target

    run('field/verify.py')
    run('isolation/trajectory.py', REF / 'isolation')
    run('register.py', '--out', tmp / 'register')
    compare('register')
    run("summary.py", "--out", tmp / "metrics.csv")
    assert sha(tmp / "metrics.csv") == sha(REF / "metrics.csv")
    run('field/view.py', '--out', tmp / 'index.html')
    assert sha(tmp / 'index.html') == sha(REF / 'field/index.html')
    run('controls/check.py', REF / 'controls', '--verify-pcm')
    run('legacy/score.py', '--src', REF / 'legacy', '--out', tmp / 'legacy')
    compare('legacy')
    run('piano/field.py', '--rescore', REF / 'piano', '--out', tmp / 'piano')
    compare('piano')
    for folder in ('attacks', 'attacks/supplement'):
        run('../release12/attacks/score.py', BASE / folder / 'candidate', REF / folder / 'candidate',
            '--out', tmp / folder)
        compare(folder)
    assert json.loads(run('protection/report.py', REF / 'protection')) == read(REF / 'protection/summary.json')
    shutil.copytree(REF / 'octave', tmp / 'octave')
    run('octave/check.py', '--out', tmp / 'octave')
    compare('octave')
    for folder in ('cost', 'cost/reversed'):
        run('cost/run.py', '--rescore', REF / folder, '--out', tmp / folder)
        compare(folder)
    run('../release10/regression/storage.py', '--archive', REF / 'regression', '--restore', tmp / 'restored')
    print('PASS archived scoring and restoration')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--zip', type=Path)
    ap.add_argument('--rescore', action='store_true')
    args = ap.parse_args()
    if not __debug__:
        ap.error('Enable Python assertions.')
    verify(args.zip)
    if args.rescore:
        with tempfile.TemporaryDirectory() as output:
            rescore(Path(output))
