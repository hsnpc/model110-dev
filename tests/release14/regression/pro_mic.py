"""Compare Pro Strong at -66 dB with MIC pre-gain on a fixed subset."""
import csv
import hashlib
import io
import json
import os
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import tempfile

TESTS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TESTS / 'range'))
from run import read, render, score, sha


def choose(root):
    catalog = {r['id']: r for r in read(root / 'catalog.csv')}
    assert len(catalog) == 3247
    chosen = []
    families = defaultdict(list)
    for p in read(root / 'native.csv'):
        item = catalog[p['id']]
        if item['review']:
            continue
        if 84 <= int(item['midi']) <= 108:
            chosen.append(('treble', p))
        elif int(item['midi']) < 84:
            families[item['family']].append(p)
    assert len(chosen) == 500 and len(families) == 8
    for family, cases in sorted(families.items()):
        # Fixed sample independent of observed errors, pitch strength or profile.
        ordered = sorted(cases, key=lambda p: hashlib.sha256(p['case'].encode()).digest())
        chosen.extend(('lower_mid', p) for p in ordered[:40])
    chosen.extend(('tail', p) for p in read(root / 'probes.csv') if p['suite'] == 'tail')
    assert Counter(k for k, p in chosen) == dict(treble=500, lower_mid=320, tail=128)
    assert len({p['case'] for k, p in chosen}) == len(chosen)
    return chosen, catalog


def link(build, app, tmp):
    meta = json.loads((build / 'build.json').read_text())
    assert sha(build / 'core.a') == meta['core_sha256']
    entry = build / 'jobs.cpp'
    assert sha(entry) == meta['batch_driver_sha256']
    source = entry.read_text()
    for before, after in [('config.gateDbfs=strong ? -68.0 : -66.0;', 'config.gateDbfs=-66.0;'),
                          ('play(path,config,false);', 'play(path,config,true);')]:
        assert source.count(before) == 1
        source = source.replace(before, after)
    src, exe = tmp / 'mic.cpp', tmp / 'mic'
    src.write_text(source)
    subprocess.run([os.environ.get('CXX', 'g++'), '-std=c++17', '-O3', '-Wall', '-Wextra', '-Werror',
                    '-I' + str(app / 'app/src/main/cpp'), src, build / 'core.a',
                    '-pthread', '-o', exe], check=True)
    return exe, dict(core_sha256=meta['core_sha256'], driver_sha256=sha(src), binary_sha256=sha(exe))


def batch(group, audio, exe, catalog):
    inputs, spec = [], []
    with tempfile.TemporaryDirectory() as temp:
        for i, (category, p) in enumerate(group):
            meta = catalog[p['id']]
            sound, origin, shift, gain = render(meta, p, audio)
            path = Path(temp) / str(i)
            sound.tofile(path)
            assert int(p['lock']) == 0
            inputs.append(f"1 {p['rate']} {p['a4']} 0\t{path}\n")
            spec.append((category, sha(path), meta, p, origin, shift, gain))
        res = subprocess.run([exe], input=''.join(inputs), text=True, capture_output=True, check=True)
        for line, (category, digest, meta, p, origin, shift, gain) in zip(
                res.stdout.rstrip().split('\n\n'), spec, strict=True):
            item, _ = score(meta, p, 'strong', origin, shift, gain, csv.DictReader(io.StringIO(line)))
            yield dict(group=category, family=meta['family'], case=item['case'], source_id=p['id'],
                       note=item['note'], instrument=item['instrument'], pcm_sha256=digest,
                       stable=item['stable'], clean=item['clean'], wrong_only=item['wrong_only'],
                       octave=item['octave'], no_output=item['no_output'],
                       third_ms=item['third_ms'], track=item['track'],
                       native_sha256=hashlib.sha256(line.encode()).hexdigest())


def write(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def play(tag, out):
    if tag == 'v013':
        app, build = (Path(os.environ[k]) for k in ['OLD_APP', 'OLD_BIN'])
    else:
        app, build = (Path(os.environ[k]) for k in ['APP', 'BIN'])
    root = Path(os.environ['REGRESSION_BASE']) / 'range'
    audio = Path(os.environ['AUDIO'])
    selected, catalog = choose(root)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        exe, details = link(build, app, Path(tmp))
        def work(i):
            return list(batch(selected[i:i+5], audio, exe, catalog))
        with ThreadPoolExecutor(int(os.environ.get('JOBS', '1'))) as pool:
            for records in pool.map(work, range(0, len(selected), 5)):
                rows.extend(records)
    assert len(rows) == len(selected)
    assert details['core_sha256'] == sha(build / 'core.a')
    details.update(profile='Pro Strong', gate_dbfs=-66, mic_gain_samples=256, inputs=len(rows))
    write(out / (tag + '.csv'), rows)
    (out / (tag + '.json')).write_text(json.dumps(details, indent=2) + '\n')


def compare(out):
    profiles = [json.loads((out / (tag + '.json')).read_text()) for tag in ['v013', 'v014']]
    assert profiles[0]['driver_sha256'] == profiles[1]['driver_sha256']
    for profile, name in zip(profiles, ('OLD_BIN', 'BIN')):
        assert profile['core_sha256'] == sha(Path(os.environ[name]) / 'core.a')
    pairs = list(zip(read(out / 'v013.csv'), read(out / 'v014.csv'), strict=True))
    assert len(pairs) == 948
    assert all((a['case'], a['pcm_sha256']) == (b['case'], b['pcm_sha256']) for a, b in pairs)
    records = []
    for group in ['treble', 'lower_mid', 'tail']:
        subset = [(a,b) for a,b in pairs if a['group'] == b['group'] == group]
        counts = dict(group=group, trials=len(subset))
        for key in ['stable', 'clean', 'wrong_only', 'octave', 'no_output']:
            counts[key + '_013'] = sum(int(a[key]) for a,b in subset)
            counts[key + '_014'] = sum(int(b[key]) for a,b in subset)
            counts[key + '_gained'] = sum(a[key] < b[key] for a,b in subset)
            counts[key + '_lost'] = sum(a[key] > b[key] for a,b in subset)
        for key in ['track','native_sha256']:
            counts[key + '_changed'] = sum(a[key] != b[key] for a,b in subset)
        records.append(counts)
        print(counts)
    write(out / 'summary.csv', records)


if __name__ == '__main__':
    out = Path(os.environ['OUT']) / 'pro-mic'
    assert out.is_absolute() and not out.resolve().is_relative_to(TESTS.parent / 'validation')
    out.mkdir(exist_ok=True, parents=True)
    assert sys.argv[1] in ('v013', 'v014', 'compare')
    if sys.argv[1] != 'compare':
        play(sys.argv[1], out)
    else:
        compare(out)
