"""Paired native callback timing on real, unshifted clips. Linux only."""
import argparse
import csv
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import tempfile
import numpy as np

DEV = Path(__file__).resolve().parents[3]
TESTS = DEV / 'tests'
HOP, RATE = 1144, 48000
PERIOD = 1000*HOP/RATE
VERSIONS = ('v015','v016')
MODES = ('standard','strong')


def table(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def write(path, data):
    with path.open('w', newline='') as dst:
        w = csv.DictWriter(dst, fieldnames=list(data[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def select():
    groups = {}
    for r in table(DEV / 'validation/range/catalog.csv'):
        if not r['review'] and float(r['available_ms']) >= 500:
            groups.setdefault(r['family'], []).append(r)
    assert len(groups) == 8
    for family, group in sorted(groups.items()):
        group.sort(key=lambda r: (int(r['midi']), r['id']))
        indices = np.linspace(0, len(group)-1, 8).round().astype(int)
        assert len(set(indices)) == 8
        for i in indices:
            yield group[i]


def run(a):
    a.out.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((a.cache/'manifest.json').read_text())
    assert manifest['plan'] == checksum(DEV/'validation/range/native.csv')
    pcm = []
    for row in select():
        case = manifest['cases']['raw_' + row['id']]
        p = a.cache / case['file']
        assert case['start'] == RATE // 2 and case['cents'] == 0 and case['scale'] == 1
        assert checksum(p) == case['sha256'] and p.stat().st_size == RATE * 4
        pcm.append(dict(id=row['id'], family=row['family'], note=row['note'],
                        file=case['file'], sha256=case['sha256']))
    write(a.out/'clips.csv', pcm)
    assert len({r['id'] for r in pcm}) == 64
    meta = {}
    with tempfile.TemporaryDirectory() as tmp:
        sources = TESTS/'release12/cost/cost.cpp'
        for ver, app, lib in zip(VERSIONS, [a.old_app,a.app], [a.old_core,a.core]):
            exe = Path(tmp) / ver
            subprocess.run(['g++','-std=c++17','-O3','-I'+str(app/'app/src/main/cpp'),
                            sources,lib,'-pthread','-o',exe], check=True)
            meta[ver] = dict(core=checksum(lib),exe=checksum(exe),source=checksum(sources))
        expected = json.loads((DEV/'validation/v015/metadata/host.json').read_text())['core_sha256']
        assert meta['v015']['core'] == expected
        (a.out/'builds.json').write_text(json.dumps(meta, indent=2)+'\n')
        with gzip.open(a.out/'timings.csv.gz','wt',newline='') as dst:
            w = csv.writer(dst,lineterminator='\n')
            w.writerow(['pass','clip','mode','version','order','hop','thread_ms','wall_ms','new_calls','mono_bytes'])
            for flip, label in enumerate(['forward','reverse']):
                for i in (reversed(range(64)) if flip else range(64)):
                    for m, mode in enumerate(MODES):
                        order = VERSIONS if (i + m + flip) % 2 == 0 else VERSIONS[::-1]
                        for o, ver in enumerate(order):
                            r = subprocess.check_output([Path(tmp)/ver,str(m),a.cache/pcm[i]['file']],text=True)
                            rows = list(csv.reader(io.StringIO(r)))[1:]
                            assert len(rows) == RATE//HOP
                            for j, row in enumerate(rows):
                                assert int(row[0]) == j+1 and len(row)==5
                                w.writerow([label,i,mode,ver,o+1,*row])
                print(label,'finished', flush=True)


def summary(a):
    reports = []
    names = table(a.out/'clips.csv')
    with gzip.open(a.out/'timings.csv.gz','rt') as src:
        data = list(csv.DictReader(src))
    assert len(data) == 512*(RATE//HOP)
    assert len(names)==64 and len(set(r['family'] for r in names))==8
    for label in ['forward','reverse']:
        for mode in MODES:
            pair = {}
            for ver in VERSIONS:
                rows = [r for r in data if (r['pass'],r['mode'],r['version'])==(label,mode,ver)]
                assert len(rows)==64*(RATE//HOP)
                assert len({(r['clip'],r['hop']) for r in rows}) == len(rows)
                assert sum(r['order']=='1' for r in rows)==len(rows)//2
                pair[ver] = np.array([[float(r[k]) for k in
                        ['hop','thread_ms','wall_ms','new_calls','mono_bytes']] for r in rows])
            for ver, values in pair.items():
                assert np.isfinite(values).all()
                hop, thread, wall, calls, size = values.T
                assert (size == size[0]).all()
                on = hop*HOP >= RATE/2
                reports.append(dict(order=label,mode=mode,version=ver,total_hops=len(hop),
                        post_onset_hops=int(on.sum()),mono_bytes=int(size[0]),new_calls=int(calls.sum()),
                        total_thread_ms=round(thread.sum(),3),post_mean_ms=round(thread[on].mean(),4),
                        post_p95_ms=round(float(np.percentile(thread[on],95)),4),
                        post_p99_ms=round(float(np.percentile(thread[on],99)),4),
                        post_peak_ms=round(thread[on].max(),4),thread_over=int(sum(thread>PERIOD)),
                        wall_over=int(sum(wall>PERIOD))))
    write(a.out/'summary.csv',reports)
    print((a.out/'summary.csv').read_text())


def repeat_peak(a):
    """Run 20 paired repeats at the pooled maximum thread-time hop."""
    with gzip.open(a.out/'timings.csv.gz','rt') as src:
        peak = max(csv.DictReader(src), key=lambda r: float(r['thread_ms']))
    clip, mode = int(peak['clip']), peak['mode']
    row = table(a.out/'clips.csv')[clip]
    pcm = a.cache / row['file']
    assert checksum(pcm) == row['sha256']
    meta = json.loads((a.out/'builds.json').read_text())
    records = []
    with tempfile.TemporaryDirectory() as tmp:
        sources = TESTS/'release12/cost/cost.cpp'
        for ver, app, lib in zip(VERSIONS,[a.old_app,a.app],[a.old_core,a.core]):
            assert meta[ver]['core'] == checksum(lib) and meta[ver]['source'] == checksum(sources)
            exe = Path(tmp)/ver
            subprocess.run(['g++','-std=c++17','-O3','-I'+str(app/'app/src/main/cpp'),
                            sources,lib,'-pthread','-o',exe],check=True)
            assert meta[ver]['exe'] == checksum(exe)
        for attempt in range(20):
            order = VERSIONS[::-1] if attempt % 2 else VERSIONS
            for place,ver in enumerate(order):
                output = subprocess.check_output([Path(tmp)/ver,str(MODES.index(mode)),pcm],text=True)
                data = list(csv.DictReader(io.StringIO(output)))
                assert len(data) == RATE//HOP
                here = data[int(peak['hop'])-1]
                assert here['hop'] == peak['hop']
                records.append(dict(trial=attempt+1,order=place+1,version=ver,id=row['id'],
                               mode=mode,**here,peak_thread_ms=max(float(x['thread_ms']) for x in data),
                               peak_wall_ms=max(float(x['wall_ms']) for x in data)))
    write(a.out/'peak-replay.csv',records)
    for tag in VERSIONS:
        subset = [r for r in records if r['version']==tag]
        ms = np.array([float(r['thread_ms']) for r in subset])
        print(tag, 'median', np.median(ms), 'maximum', ms.max(),
              'whole clip maximum', max(r['peak_thread_ms'] for r in subset))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--summarize',action='store_true')
    parser.add_argument('--repeat-peak',action='store_true')
    for key in ['app','old-app','core','old-core','cache']:
        parser.add_argument('--'+key,type=Path)
    args = parser.parse_args()
    if args.repeat_peak:
        repeat_peak(args)
    else:
        if not args.summarize:
            run(args)
        summary(args)
