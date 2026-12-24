"""Use a verified intermediate archive for whole-output matches on field and interference panels."""
import csv, hashlib, os, sys, json, shutil
from pathlib import Path
kit=Path(os.environ['DEV'])
v16=kit/'validation/v0.1.1-dev16/regression'
report=Path('results')
src=Path(os.environ.get('A8_RESULTS',str(kit/'validation/v0.1.1-dev17/regression/screen')))
d=report/'screen'
if not d.exists():shutil.copytree(src,d)
core=dict(line.split()for line in Path(__file__).with_name('cores.txt').read_text().splitlines())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(Path(os.environ['CORE17']))==core['17']
assert json.loads((d/'bank/summary.json').read_text())['dev17']==core['a8']
def load(p):
    with p.open() as h:return list(csv.DictReader(h))
def save(p,rows):
    with p.open('w',newline='')as h:
        w=csv.DictWriter(h,rows[0]);w.writeheader();w.writerows(rows)
def digest(values):
    return hashlib.sha256(''.join(x+'\n'for x in values).encode()).hexdigest()
for name in ('field','safety'):(report/name).mkdir(exist_ok=True)
for group in ('primary','older'):
    f=Path('field')/(group+'.csv')
    rows=[]
    for a,b in zip(load(v16/f),load(d/f),strict=True):
        assert a['trace']==b['trace'] and a['hops']==b['hops']
        assert a['dev15']==a['dev16']==b['dev16']==b['dev17']
        rows.append(dict(b,direct=0,a8_direct=b['direct']))
    save(report/f,rows)
assert load(v16/'field/inputs.csv')==load(d/'field/inputs.csv')
for f in ('inputs.csv','optional-host-checks.csv'):shutil.copyfile(d/'field'/f,report/'field'/f)
u=load(d/'safety/unisons.csv')
assert len(u)==864 and all(x['core']==core['a8']for x in u)
inv=[]
for a,b in zip(load(v16/'safety/inventory.csv'),load(d/'safety/inventory.csv'),strict=True):
    assert a['panel']==b['panel'] and a['pcm']==b['pcm'] and a['streams']==b['streams']
    assert a['dev15']==a['dev16']==b['dev16']==b['dev17']
    if b['panel']=='unisons':
        assert digest(x['pcm']for x in u)==b['pcm']
        assert digest(x['stream']for x in u)==b['dev16']
    inv.append(dict(b,direct=0,retained=b['streams'],a8_direct=b['direct']))
assert sum(int(r['streams'])for r in inv)==9694
save(report/'safety/inventory.csv',inv)
shutil.copyfile(d/'safety/gates.json',report/'safety/gates.json')
print('Retained 93 field and 9694 interference streams. Intermediate evidence is under screen.')
