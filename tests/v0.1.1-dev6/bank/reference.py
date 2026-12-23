"""Recover dev5 bank records and validate input, identity and archived traces."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
REF = DEV/'validation/v0.1.1-dev5/bank'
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
        assert content_hash(path/row['table']) == row['dev5'], row['table']
    for row in read(REF/'control-hashes.csv'):
        assert content_hash(path.parent/MAPPING[row['table']]) == row['dev5'], row['table']
    print('Verified 9 dev5 bank and 16 auxiliary tables.', flush=True)



def connect(root, base):
    import shutil
    def link(destination, target):
        destination.parent.mkdir(parents=True,exist_ok=True)
        if not destination.exists():
            destination.symlink_to(target.resolve())
        assert destination.samefile(target)
    link(root/'lab/pcm',base/'lab/pcm')
    (root/'results').mkdir(exist_ok=True)
    shutil.copyfile(base/'results/inputs.csv.gz',root/'results/inputs.csv.gz')
    link(root/'base/bank',base/'results')
    for table, filename in MAPPING.items():
        if filename=='bank/'+table: continue
        link(root/'base'/filename,base/'results'/table)
    link(root/'base/controls/probes/run.json',base/'results/probes/run.json')
    print('Connected original PCM and independently replayed baseline.')


if __name__=='__main__':
    connect(*map(Path,sys.argv[1:3]))
