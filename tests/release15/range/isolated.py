#!/usr/bin/env python3
"""Re-run each changed legacy recording in isolation on both native builds."""
import csv
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def rows(path, selected=None):
    stream = gzip.open(path, 'rt') if path.suffix == '.gz' else path.open()
    with stream:
        return [row for row in csv.DictReader(stream) if selected is None or row['id'] in selected]


def read(path):
    return json.loads(path.read_text())


def main():
    dev = Path(__file__).resolve().parents[3]
    out = Path(os.environ['OUT'])
    assert out.is_absolute() and not out.resolve().is_relative_to(dev / 'validation')
    affected = {r['id'] for r in rows(out / 'real/all-changed-frames.csv')}
    if not affected:
        (out / "real/isolated-replay.json").write_text('{"v014": {}, "v015": {}}\n')
        return
    builds = read(out / 'binary-digests.json')
    result = {}
    for tag, key, source in [('v014', 'OLD_BIN', Path(os.environ['REGRESSION_BASE'])), ('v015', 'BIN', out)]:
        checked = result[tag] = {}
        originals = {name: rows(source / 'real' / name, affected) for name in ('trials.csv', 'frames.csv.gz')}
        for item in sorted(affected):
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                shutil.copyfile(dev / 'validation/real/clips.csv', work / 'clips.csv')
                (work / 'clips').symlink_to(Path(os.environ['AUDIO']) / 'clips', target_is_directory=True)
                subprocess.run([sys.executable, dev / 'tests/real/measure.py', '--corpus', work, '--out', work,
                                '--match', item, '--play', Path(os.environ[key]) / 'play', '--jobs', '1'], check=True)
                run = read(work / 'run.json')
                assert run['driver_binary_sha256'] == builds[tag]['play']
                assert run['manifest_sha256'] == read(source / 'real/run.json')['manifest_sha256']
                fields = checked[item] = dict(play_sha256=builds[tag]['play'], manifest_sha256=run['manifest_sha256'])
                for name, original in originals.items():
                    replayed = rows(work / name, {item})
                    assert replayed and replayed == [r for r in original if r['id'] == item], (item, tag, name)
                    fields[name] = dict(rows=len(replayed), all_fields_match=True)
    (out / 'real/isolated-replay.json').write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
