#!/usr/bin/env python3
"""Restore the selected VCSL source recordings and verify SHA-256 integrity."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
from pathlib import Path
import re
import shutil
import tempfile
import time
from urllib.request import urlopen


PREFIX = 'https://raw.githubusercontent.com/sgossner/VCSL/c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e/'


def restore(row, out, offline):
    key = row['id']
    rel = 'audio/' + key + '.wav'
    if (not re.fullmatch('ext_[a-z0-9_]+', key) or row['path'] != rel
            or row['source'] != 'VCSL' or not row['url'].startswith(PREFIX)):
        raise ValueError('Unexpected VCSL entry ' + key)
    path = out / rel

    def matches(p):
        return p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() == row['sha256']

    if matches(path):
        return
    if offline:
        raise ValueError('Missing or damaged source file ' + key)
    for attempt in range(3):
        temp = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as dst:
                temp = Path(dst.name)
                with urlopen(row['url'], timeout=90) as src:
                    shutil.copyfileobj(src, dst)
            if not matches(temp):
                raise ValueError('Digest mismatch for ' + key)
            temp.replace(path)
            return
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, help='Local source directory')
    parser.add_argument('--reference', type=Path, default=Path(__file__).with_name('manifest.csv'))
    parser.add_argument('--jobs', type=int, choices=range(1, 9), default=4)
    parser.add_argument('--offline', action='store_true')
    a = parser.parse_args()
    with a.reference.open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    if not rows or len(rows) != len({r['id'] for r in rows}):
        parser.error('Expected a nonempty set of unique recordings')
    (a.out / 'audio').mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(a.jobs) as workers:
        list(workers.map(lambda r: restore(r, a.out, a.offline), rows))
    manifest = a.out / 'manifest.csv'
    if manifest.resolve() != a.reference.resolve():
        shutil.copyfile(a.reference, manifest)
    print('Verified', len(rows), 'VCSL files')


if __name__ == '__main__':
    main()
