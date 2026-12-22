"""Recover the dev2 reference tables from its archive and verify all content digests."""
import argparse
from collections import defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
OLD = DEV/'validation/v0.1.1-dev1'
REF = DEV/'validation/v0.1.1-dev2/bank'
sys.path.insert(0, str(DEV/'tests/v0.1.1-dev2/bank'))
from compare import content_hash, ident, read, write

CORE = json.loads((REF/'probes/run.json').read_text())['core_sha256']


def change_table(src, dst, patch):
    with gzip.open(src, 'rt') as source, gzip.open(dst, 'wt', newline='', compresslevel=1) as output:
        data = csv.DictReader(source)
        writer = csv.DictWriter(output, data.fieldnames, lineterminator='\n')
        writer.writeheader()
        for row in data:
            patch(row)
            writer.writerow(row)


def rebuild(root):
    bank = root/'bank'
    bank.mkdir(exist_ok=True, parents=True)
    changes = {ident(r): r for r in read(REF/'changed-streams.csv')}
    assert len(changes)==65
    assert not list(read(REF/'changed-labels.csv'))
    assert not list(read(REF/'changed-arrivals.csv'))

    def stream(row):
        edit = changes.pop(ident(row), None)
        if edit:
            assert edit['dev1'] == row['sha']
            row['sha'] = edit['dev2']
            # This legacy flag compares to 0.0.18. All 65 edits also differ from it.
            row['stream_changed'] = 1

    change_table(OLD/'bank/runs.csv.gz', bank/'runs.csv.gz', stream)
    assert not changes

    def at(row):
        return tuple(row[k] for k in ('id', 'rate', 'mode', 'route', 'ms'))

    values = {at(r):r for r in read(REF/'changed.csv') if r['panel']=='native'}
    edits = {at(r):r for r in read(REF/'guide-changes.csv')}
    assert len(edits)==11

    def error(row):
        edit = edits.pop(at(row), None)
        if edit:
            hz = values[at(row)]
            assert row['error']==edit['dev1_c'] and row['tick']==edit['tick']
            assert float(row['hz']) == round(float(hz['dev1_hz']), 7)
            row.update(error=edit['dev2_c'], hz=round(float(hz['dev2_hz']), 7))

    change_table(OLD/'bank/errors.csv.gz', bank/'errors.csv.gz', error)
    assert not edits

    # These are references to historical tables only. All new output goes elsewhere.
    for row in read(REF/'paired-hashes.csv'):
        if int(row['exact']):
            target = bank/row['table']
            if not target.exists():
                target.symlink_to(OLD/'bank'/row['table'])
        assert content_hash(bank/row['table'])==row['dev2'], row['table']
    for row in read(REF/'control-hashes.csv'):
        assert row['exact']=='1'
        assert content_hash(OLD/row['baseline'])==row['dev2'], row['baseline']
    print('Verified 9 dev2 bank tables and 16 auxiliary tables against archived hashes.', flush=True)


def batches(table):
    groups = defaultdict(list)
    for row in read(table):
        group = '-'.join(row[k] for k in ('panel','rate','route','mode'))
        groups[group].append(row)
    for group, rows in groups.items():
        for i in range(0,len(rows),20):
            yield f'{group}-{i}.gz', rows[i:i+20]


def check_cache(cache, table):
    n = 0
    for filename, batch in batches(table):
        blocks = gzip.decompress((cache/filename).read_bytes()).strip().split(b'\n\n')
        for r, raw in zip(batch, blocks, strict=True):
            assert hashlib.sha256(raw).hexdigest()==r['sha'], ident(r)
            n += 1
    assert n == 69390
    print('Verified all 69,390 dev2 stream hashes against the original host cache.', flush=True)


def check_live(results):
    for r in read(REF/'paired-hashes.csv'):
        assert content_hash(results/r['table']) == r['dev2']
    for r in read(REF/'control-hashes.csv'):
        assert content_hash(results/r['candidate']) == r['dev2']
    assert json.loads((results/'probes/run.json').read_text())['core_sha256']==CORE
    print('All 25 original host result tables match archived dev2 digests.', flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--results', type=Path)
    parser.add_argument('--cache', type=Path)
    parser.add_argument('--inputs', type=Path)
    args = parser.parse_args()
    if args.inputs:
        assert content_hash(args.inputs) == content_hash(REF/'inputs.csv.gz')
    rebuild(args.root)
    if args.results:
        check_live(args.results)
    if args.cache:
        check_cache(args.cache/CORE, args.root/'bank/runs.csv.gz')
