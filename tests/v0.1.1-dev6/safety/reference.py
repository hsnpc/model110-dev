"""Verify direct dev5 captures against the shipped dev5 measurements."""
import csv, gzip, hashlib, json, sys
from pathlib import Path

BASE, OUT = map(Path,sys.argv[1:3])
ARCH = Path(__file__).resolve().parents[3]/'validation/v0.1.1-dev5'
OUT.mkdir(exist_ok=True,parents=True)
def read(p):
    with p.open(newline='') as f: return list(csv.DictReader(f))
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(rows):
    return hashlib.sha256(''.join(x+'\n' for x in rows).encode()).hexdigest()
def save(r):
    with (OUT/'baseline.csv').open('w') as f:
        w=csv.DictWriter(f,list(r[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(r)
def check_rows(panel,values,pub):
    assert len(values)==len(pub)>0 and values==pub,panel
    result.append(dict(panel=panel,rows=len(values),criterion='ordered output digests',sha256=digest(values)))

result=[]
core=sha(BASE/'native/core.a')
for row in (ARCH/'build/native.sha256').read_text().splitlines():
    expected,name=row.split()
    assert sha(BASE/'native'/name)==expected
r4=BASE/'results'
assert json.loads((r4/'beats/identity.json').read_text())['core']==core
assert json.loads((r4/'short/run.json').read_text())['play_sha256']==sha(BASE/'native/play')
for folder,path,col in [('beats','beats/manifest.csv','stream_sha256'),('continuity','continuity/candidate.csv','stream')]:
    check_rows(folder,[r[col] for r in read(r4/path)],[q['dev5'] for q in read(ARCH/'safety'/folder/'streams.csv')])
for row in read(ARCH/'safety/continuity/controls.csv'):
    p=r4/'continuity'/row['file']
    assert sha(p)==row['dev5'] and len(read(p))==int(row['rows'])
    result.append(dict(panel=row['file'],rows=row['rows'],criterion='control file',sha256=sha(p)))
revs=[]
for sub in ('','transfer','confirm','confirm/transfer'):
    assert read(BASE/'reversals/new'/sub/'build.csv')[0]['core']==core
    revs.extend(r['dev2'] for r in read(BASE/'reversals/comparison'/sub/'streams.csv'))
check_rows('reversals',revs,[q['dev5'] for q in read(ARCH/'safety/reversals/streams.csv')])
p=r4/'fixed-short/paired.csv'
short=read(p)
assert len(short)==738
for a,b in zip(short,read(ARCH/'safety/short/paired.csv'),strict=True):
    for k in b:
        if k.endswith('_dev4'):continue
        assert a[k.replace('_dev5','_2')]==b[k],k
result.append(dict(panel='short',rows=len(short),criterion='all published dev5 comparison columns',sha256=sha(p)))
m=BASE/'motion/dev5'
o=m/'observed'
refs=read(ARCH/'safety/motion/identity.csv')
paths=[m/'long/inputs.csv',o/'travel/hashes.csv',o/'field/native/streams.csv',
       o/'controls/shapes/trials.csv',o/'controls/sweep/sweep-trials.csv',
       o/'controls/synthetic/frames.csv.gz',o/'controls/beat-holdout/frames.csv.gz']
for r,p in zip(refs,paths,strict=True):
    key=r['panel']
    if key=='field':
        assert all(v['core']==core for v in read(p))
    elif p.suffix=='.gz':
        assert json.loads((p.parent/'run.json').read_text())['core_sha256']==core
    else:
        assert json.loads((p.parent/'identity.json').read_text())['core']==core
    val=sha(p) if p.suffix=='.csv' else hashlib.sha256(gzip.decompress(p.read_bytes())).hexdigest()
    assert val==r['dev5_sha256'],key
    result.append(dict(panel=key,rows=r['streams'],criterion='manifest or decoded frames',sha256=val))
save(result)
print('Frozen dev5 measurements verified:',len(result),'checks, core',core)
