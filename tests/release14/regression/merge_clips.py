"""Merge disjoint complete legacy measurement slices in the original trial order."""
import argparse
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path

DEV = Path(__file__).resolve().parents[3]
KEY = ('id', 'stage', 'rate', 'mode')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def key(row):
    return tuple(row[k] for k in KEY)


def rows(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', newline='') as stream:
        yield from csv.DictReader(stream)


def save(path, data):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'xt', newline='') as stream:
        writer = None
        for row in data:
            if writer is None:
                writer = csv.DictWriter(stream, list(row))
                writer.writeheader()
            writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parts', type=Path, nargs='+')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert not out.is_relative_to(DEV / 'validation')
    out.mkdir(parents=True, exist_ok=True)
    base = Path(os.environ['REGRESSION_BASE']) / 'real'
    manifest = DEV / 'validation/real/clips.csv'
    clips = {r['id']: r for r in rows(manifest)}
    expected = json.loads((base / 'run.json').read_text())
    assert expected['manifest_sha256'] == sha(manifest)
    assert len(clips) == 657 and len(set(clips)) == 657
    build_hash = sha(Path(os.environ['BIN']) / 'play')
    info = None
    seen = set()
    trials = {}
    frames = {}
    provenance = []
    for folder in args.parts:
        selection = list(rows(folder / 'clips.csv'))
        ids = [r['id'] for r in selection]
        assert selection and len(ids) == len(set(ids))
        assert all(clips[r['id']] == r for r in selection)
        assert not seen.intersection(ids)
        seen.update(ids)
        run = json.loads((folder / 'run.json').read_text())
        assert run['driver_binary_sha256'] == build_hash
        assert run.pop('clips') == len(ids) and run.pop('trials') == len(ids) * 8
        assert run.pop('manifest_sha256') == sha(folder / 'clips.csv')
        assert run.get('match') is None
        if info is None:
            info = run
        assert info == run
        before = len(trials)
        for r in rows(folder / 'trials.csv'):
            k = key(r)
            assert k not in trials and r['id'] in ids
            trials[k] = r
        assert len(trials) - before == 8 * len(ids)
        n = 0
        for r in rows(folder / 'frames.csv.gz'):
            k = (*key(r), r['sample'])
            assert k not in frames and r['id'] in ids
            frames[k] = r
            n += 1
        provenance.append(dict(first=ids[0], last=ids[-1], clips=len(ids), trials=len(ids)*8, frames=n,
                               prefix_capture=(folder / 'prefix.json').is_file(),
                               manifest_sha256=sha(folder / 'clips.csv'),
                               trials_sha256=sha(folder / 'trials.csv'),
                               frames_sha256=hashlib.sha256(gzip.decompress((folder / 'frames.csv.gz').read_bytes())).hexdigest()))
    assert seen == set(clips) and len(trials) == 5256 and len(frames) == 370120
    # The baseline supplies only the row identities and their order.
    def ordered_trials():
        for ref in rows(base / 'trials.csv'):
            yield trials.pop(key(ref))
    def ordered_frames():
        for ref in rows(base / 'frames.csv.gz'):
            observed = frames.pop((*key(ref), ref['sample']))
            assert observed['ms'] == ref['ms']
            yield observed
    save(out / 'trials.csv', ordered_trials())
    save(out / 'frames.csv.gz', ordered_frames())
    assert not trials and not frames
    info.update(manifest_sha256=sha(manifest), clips=len(clips), trials=5256)
    (out / 'run.json').write_text(json.dumps(info, indent=2) + '\n')
    (out / 'measurement-slices.json').write_text(json.dumps(provenance, indent=2) + '\n')
    print('Paired all 5,256 trials and 370,120 frames from', len(provenance), 'slices.')


if __name__ == '__main__':
    main()
