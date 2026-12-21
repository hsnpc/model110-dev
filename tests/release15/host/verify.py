"""Check numerical equivalence and metadata without a recording bank or native compiler."""
from pathlib import Path
import json
import csv
import hashlib
import gzip

dev=Path(__file__).resolve().parents[3]
out=dev/'validation/v015'
prior=dev/'validation/v014/regression'
ship=out/'host/release'

def read(p):
    return json.loads(p.read_text())

def table(p):
    with p.open() as f:
        return list(csv.DictReader(f))

def sha(p):
    b=p.read_bytes()
    return hashlib.sha256(gzip.decompress(b) if p.suffix=='.gz' else b).hexdigest()

assert __debug__
old=read(out/'metadata/host14.json')['core_sha256']
core=read(out/'metadata/host.json')['core_sha256']
assert old!=core
assert read(ship/'dynamics/run.json')['core_archive_sha256']==core
for p in ('neighbors.json','descending.json'):
    assert read(out/'range'/p.split('.')[0]/'v015.json')['core']==core
assert read(out/'ambient/builds.json')['v015']['core_sha256']==core
tab=table(out/'piano/streams.csv')
assert len(tab)==36
for r in tab:
    assert sha(out/'piano/raw'/('v015-'+r['mode']+'-'+r['pad']+'.csv.gz'))==r['sha256']
for p in ['host/trials.csv','host/limits.csv','host/transitions.csv','live-reference.csv',
          'dynamics/trials.csv','dynamics/gaps.csv','dynamics/recorded.csv','dynamics/summary.csv','dynamics/phase.csv']:
    assert table(ship/p)==table(prior/p),p
for p,row in read(prior/'dynamics/exact.json').items():
    assert sha(ship/'dynamics'/p)==row['v014']
results=read(ship/'host/suites/results.json')
assert results['core_lib_sha256']==core
assert results['suites_passed']==20 and results['active_checks_passed']==250 and results['checks_failed']==0
assert results['optional_fixture_checks_skipped']==len(table(out/'host/skipped-checks.csv'))==19
assert results['jni_portable']['passed']
assert len(table(ship/'host/frames.csv'))==6439
assert len(table(ship/'host/trials.csv'))==315
assert len(table(ship/'dynamics/trials.csv'))==288
for note in ['sanitize.log']:
    assert 'PASS instrumented lifecycle' in (ship/note).read_text()
print('Checked 36 piano streams, host builds, Gemini checks, daily controls and dynamics.')
early=read(out/'host/concurrent/results.json')
assert early['core_lib_sha256']==core
assert early['checks_failed']==1 and early['active_checks_passed']==249
assert '[FAIL] 6. 48 kHz Single-Core CPU Occupancy' in (out/'host/concurrent/test_v005_treble_sidecar_48k.txt').read_text()
for path, value in read(ship/'dynamics/run.json')['sources'].items():
    digest=next(line.split()[0] for line in (out/'app-files.sha256').read_text().splitlines()
                if line.endswith('  app/src/main/cpp/'+path))
    assert digest==value,path
print('Matched native source hashes and verified the earlier timing failure on the same release core.')
