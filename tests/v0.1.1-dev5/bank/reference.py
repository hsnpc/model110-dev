"""Recover dev4 bank records and validate input, identity and archived traces."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
REF = DEV/'validation/v0.1.1-dev4/bank'
PREVIOUS = DEV/'tests/v0.1.1-dev4/bank'
spec = importlib.util.spec_from_file_location('archive3', PREVIOUS/'reference.py')
archive3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(archive3)
from baseline import OLD, batches, change_table, content_hash, ident, read, write
import baseline

CORE = json.loads((REF/'probes/run.json').read_text())['core_sha256']
MAPPING = {r['candidate']:r['baseline'] for r in read(baseline.REF/'control-hashes.csv')}


def check_base(path):
    for row in read(REF/'paired-hashes.csv'):
        assert content_hash(path/row['table']) == row['dev4'], row['table']
    for row in read(REF/'control-hashes.csv'):
        assert content_hash(path.parent/MAPPING[row['table']]) == row['dev4'], row['table']
    print('Verified 9 dev4 bank and 16 auxiliary tables.', flush=True)


def link(path, target):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.symlink_to(target.resolve())


def at(row):
    return tuple(row[k] for k in ('id', 'rate', 'mode', 'route', 'ms'))


def rebuild(root):
    folder = root/'dev3'
    bank = root/'base/bank'
    link(folder/'results/inputs.csv.gz', root/'results/inputs.csv.gz')
    archive3.recover(folder)
    changes = {ident(r):r for r in read(REF/'changed-streams.csv')}
    assert len(changes)==84
    assert not any(list(read(REF/name)) for name in ('changed-labels.csv','changed-arrivals.csv'))

    def amend(row):
        edit = changes.pop(ident(row), None)
        if edit:
            assert edit['dev3']==row['sha']
            row.update(sha=edit['dev4'], stream_changed='1')

    change_table(folder/'base/bank/runs.csv.gz',bank/'runs.csv.gz',amend)
    assert not changes
    values = {at(r):r for r in read(REF/'changed.csv') if r['panel']=='native'}
    corrections = {at(r):r for r in read(REF/'guide-changes.csv')}
    assert len(corrections)==10

    def adjust(row):
        patch = corrections.pop(at(row), None)
        if patch:
            pitch = values[at(row)]
            assert row['error']==patch['dev3_c'] and row['tick']==patch['tick']
            assert float(row['hz'])==round(float(pitch['dev3_hz']),4)
            row.update(error=patch['dev4_c'],hz=round(float(pitch['dev4_hz']),4))

    change_table(folder/'base/bank/bass-errors.csv.gz',bank/'bass-errors.csv.gz',adjust)
    assert not corrections
    for row in read(REF/'paired-hashes.csv'):
        if row['exact']=='1':
            link(bank/row['table'],folder/'base/bank'/row['table'])

    edits = list(read(REF/'control-differences.csv'))
    assert len(edits)==3
    for table, filename in MAPPING.items():
        dst = root/'base'/filename
        if table!='acoustic/v018.csv':
            link(dst, OLD/filename)
            continue
        rows = list(read(OLD/filename))
        for row in edits:
            assert row['table']==table
            field = rows[int(row['row'])]
            assert field[row['column']]==row['dev3']
            field[row['column']] = row['dev4']
        dst.parent.mkdir(parents=True,exist_ok=True)
        write(dst,rows)


def recover(root, live=None, cache=None):
    bank = root/'base/bank'
    bank.mkdir(parents=True, exist_ok=True)
    assert content_hash(REF/'inputs.csv.gz')==content_hash(root/'results/inputs.csv.gz')
    if live:
        assert json.loads((live/'probes/run.json').read_text())['core_sha256']==CORE
        for table, filename in MAPPING.items():
            link(root/'base'/filename,live/table)
        for row in read(REF/'paired-hashes.csv'):
            link(bank/row['table'],live/row['table'])
    else:
        rebuild(root)
    link(root/'base/controls/probes/run.json',REF/'probes/run.json')
    check_base(bank)
    if cache:
        import gzip, hashlib
        n = 0
        for name, rows in batches(bank/'runs.csv.gz'):
            raw = gzip.decompress((cache/CORE/name).read_bytes()).strip().split(b'\n\n')
            assert [hashlib.sha256(b).hexdigest() for b in raw]==[r['sha'] for r in rows]
            n += len(rows)
        assert n==69390
        print('All 69,390 dev4 stream hashes matched the original replay.',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--live',type=Path)
    p.add_argument('--cache',type=Path)
    a=p.parse_args()
    recover(a.root,a.live,a.cache)
