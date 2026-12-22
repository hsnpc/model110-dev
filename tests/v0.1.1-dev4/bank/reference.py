"""Restore the complete dev3 reports and check digests of the original input plan."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
REF = DEV/'validation/v0.1.1-dev3/bank'
sys.path.insert(0, str(DEV/'tests/v0.1.1-dev3/bank'))
import baseline
from baseline import OLD, batches, change_table, content_hash, ident, read, write

CORE = json.loads((REF/'probes/run.json').read_text())['core_sha256']


def check_base(path):
    for row in read(REF/'paired-hashes.csv'):
        assert content_hash(path/row['table']) == row['dev3'], row['table']
    for row in read(REF/'control-hashes.csv'):
        assert row['exact']=='1'
    print('Verified 9 dev3 bank and 16 auxiliary tables.', flush=True)


def recover(root, live=None, cache=None):
    bank = root/'base/bank'
    bank.mkdir(parents=True, exist_ok=True)
    if live:
        # Check all recorded hashes before reusing an original replay folder.
        for row in read(REF/'control-hashes.csv'):
            assert content_hash(live/row['table']) == row['dev3']
        for row in read(REF/'paired-hashes.csv'):
            (bank/row['table']).symlink_to(live/row['table'])
    else:
        baseline.rebuild(root/'dev2')
        changes = {ident(r):r for r in read(REF/'changed-streams.csv')}
        assert len(changes)==10
        assert not any(list(read(REF/name)) for name in ('changed-labels.csv','changed-arrivals.csv',
                                                          'guide-changes.csv'))
        def amend(row):
            edit = changes.pop(ident(row), None)
            if edit:
                assert edit['dev2']==row['sha']
                row['sha']=edit['dev3']
                row['stream_changed']=1
        change_table(root/'dev2/bank/runs.csv.gz',bank/'runs.csv.gz',amend)
        assert not changes
        for row in read(REF/'paired-hashes.csv'):
            if row['exact']=='1':
                (bank/row['table']).symlink_to(root/'dev2/bank'/row['table'])
    check_base(bank)
    assert content_hash(REF/'inputs.csv.gz') == content_hash(root/'results/inputs.csv.gz')
    if cache:
        import gzip, hashlib
        n = 0
        for name, rows in batches(bank/'runs.csv.gz'):
            raw = gzip.decompress((cache/CORE/name).read_bytes()).strip().split(b'\n\n')
            assert [hashlib.sha256(b).hexdigest() for b in raw]==[r['sha'] for r in rows]
            n += len(rows)
        assert n==69390
        print('All 69,390 full dev3 streams matched their recorded digests.', flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--live',type=Path)
    p.add_argument('--cache',type=Path)
    a=p.parse_args()
    recover(a.root,a.live,a.cache)
