"""Audit direct A9 captures. All input evidence comes from the stored digests."""
import argparse,csv,hashlib,json
from pathlib import Path
if not __debug__:raise RuntimeError('Enable assertions for verification.')
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('kit',type=Path)
p.add_argument('results',type=Path)
p.add_argument('--checkpoint',action='store_true',help='write the summary after checking all available captures')
p.add_argument('--complete',action='store_true',help='require all 864 unison and 93 field traces')
args=p.parse_args()
base=args.kit/'validation/v0.1.1-dev16/regression'
a8=args.kit/'validation/v0.1.1-dev17/regression/screen'
result=args.results
archive='a55163830000e9531473c89f033cd5d3b4f97c6a9f244e8e449b5029d44dd9a2'
def load(path):
    with path.open()as f:return list(csv.DictReader(f))
def digest(items):
    return hashlib.sha256(''.join(i+'\n' for i in items).encode()).hexdigest()
def total(data,col):return sum(int(r[col]) for r in data)
reference,=[r for r in load(base/'safety/inventory.csv')if r['panel']=='unisons']
unisons=load(result/'unisons.csv')
assert 0<len(unisons)<=864 and len(unisons)%9==0
prior=load(a8/'safety/unisons.csv')
assert len(prior)==864
for tag in ('pcm','stream'):
    expected=reference['dev16' if tag=='stream' else 'pcm']
    assert digest(r[tag] for r in prior)==expected
    if len(unisons)==864:assert digest(r[tag] for r in unisons)==expected
for x,y in zip(unisons,prior):
    assert x['core']==archive
    assert y['core']=='d448c42d685276e68531caf8b8937559813c09201db2984362522422eefadf6f'
    assert x==dict(y,core=archive),(x['scene'],x['shape'],x['mode'])
fixed=[r for r in unisons if r['shape']=='fixed']
stats=dict(fixed=len(fixed),late_step1=total(fixed,'late_step1'),dip_step1=total(fixed,'dip_step1'))
if len(unisons)==864:assert stats==dict(fixed=288,late_step1=524,dip_step1=533)
observed=load(result/'field.csv') if (result/'field.csv').is_file() else []
source=load(base/'field/inputs.csv')
primary=load(base/'field/primary.csv')
older=load(base/'field/older.csv')
catalog={r['trace']:r for r in primary+older}
assert len(catalog)==93 and len(source)==15
if observed:assert load(result/'inputs.csv')==source
assert len(observed)==len({r['trace']for r in observed})
for r in observed:
    expected=catalog[r['trace']]
    assert r['core']==archive and r['hops']==expected['hops']
    assert r['dev17']==r['dev16']==expected['dev16'],r['trace']
having={r['trace'] for r in observed}
summary={
    'core_sha256':archive,
    'unisons':dict(direct=len(unisons),expected=864,callbacks=total(unisons,'frames'),
                   mismatches=0,**stats),
    'field':dict(direct=len(observed),expected=93,callbacks=total(observed,'hops'),
                 recordings=len({t.split('-')[0] for t in having}),
                 primary=sum(r['trace']in having for r in primary),older=sum(r['trace']in having for r in older),
                 mismatches=0)
}
if args.complete:
    assert len(unisons)==864 and len(observed)==93 and total(observed,'hops')==492077
path=result/'summary.json'
if args.checkpoint:
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(summary,indent=2)+'\n')
    temp.replace(path)
else:assert json.loads(path.read_text())==summary
print(json.dumps(summary,indent=2))
