"""Verify paired artifacts without a compiler or private media."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
DATA=HERE.parents[1]/'validation/v011'

def rows(name):
    with (DATA/name).open(newline='') as f:
        return list(csv.DictReader(f))

def load(name):
    return json.loads((DATA/name).read_text())

def sha(data):
    return hashlib.sha256(data).hexdigest()

def run(script,*args):
    subprocess.run([sys.executable,HERE/script,*args],check=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})

def main():
    if not __debug__:
        raise RuntimeError('Enable assertions for verification')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--zip',type=Path,help='Optional application source ZIP')
    args=p.parse_args()
    app=load('metadata/archive.json')
    if args.zip:
        assert sha(args.zip.read_bytes())==app['sha256']
        with ZipFile(args.zip) as z:
            assert z.testzip() is None and len(z.namelist())==app['members']
            for line in (DATA/'app-files.sha256').read_text().splitlines():
                digest,name=line.split('  ',1)
                assert digest==sha(z.read('InstrumentTuner110_Android/'+name)),name
        print('Application source archive matches.')
    core=load('build.json')['core_sha256']
    reg=load('regression/binary-digests.json')
    assert core==reg['v011']['core.a']==load('protection/run.json')['v011_core']
    assert load('build.json')['binary_sha256']==reg['v011']['jobs']
    for version,code in [('v010','0.0.10'),('v011','0.0.11')]:
        for name,count in [('field',54),('alignment',6)]:
            records=rows(f'{name}/{version}.csv')
            assert len(records)==len({x['trace'] for x in records})==count
            assert {r['play_sha256'] for r in records}=={reg[version]['play']}
        checks=load('decisions/checks.json')[code]['92']
        assert checks['core_sha256']==reg[version]['core.a']
        assert checks['play_sha256']==reg[version]['play']
        assert checks['main_bytes_equal'] and checks['partial_bytes_equal']
    assert len(rows('transitions/trials.csv'))==156
    assert len(rows('treble/transposed.csv'))==180
    assert len(rows('field/piano_pairs.csv'))==219*18
    assert load('metadata/history.json')['versionName']=='0.0.11'
    print('Native builds and result inventories match.')
    with TemporaryDirectory() as tmp:
        target=Path(tmp)
        run('decisions/check.py',DATA/'decisions','--field',DATA/'field')
        run('field/score.py','--src',DATA/'field','--out',target/'scored')
        run('field/verify.py','--src',DATA/'field','--out',target/'scored')
        for f in (target/'scored').glob('*.csv'):
            assert f.read_bytes()==(DATA/'field'/f.name).read_bytes(),f.name
        run('alignment.py','--src',DATA/'alignment','--out',target)
        assert (target/'alignment.csv').read_bytes()==(DATA/'alignment/alignment.csv').read_bytes()
        run('dashboard.py',DATA/'field',target/'index.html')
        assert (target/'index.html').read_bytes()==(DATA/'index.html').read_bytes()
    print('PASS. Paired tables and offline viewer regenerated exactly.')

if __name__=='__main__':
    main()
