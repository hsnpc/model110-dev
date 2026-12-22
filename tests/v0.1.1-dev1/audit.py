"""Check the frozen dev1 baseline offline. Run from any folder with Python 3.10+."""
import csv,gzip,hashlib,json,re
from collections import Counter,defaultdict
from pathlib import Path
root=Path(__file__).resolve().parents[2]
v=root/'validation/v0.1.1-dev1'
def reader(p):
    with (gzip.open(p,'rt') if p.name.endswith('.gz') else p.open()) as f:
        yield from csv.DictReader(f)
def read(p):return list(reader(v/p))
def total(g,*ks):return [sum(int(r[k]) for r in g)for k in ks]
def digest(p,raw=False):
    h=hashlib.sha256()
    with (gzip.open(p,'rb') if p.name.endswith('.gz') and not raw else p.open('rb')) as z:
        for chunk in iter(lambda:z.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def inventory(f):
    return {p.removeprefix('./'):h for h,p in (r.split('  ',1)for r in (v/f).read_text().splitlines())}
assert __debug__, 'Disable Python optimization.'
app=inventory('build/dev1.sha256')
old=inventory('build/release-r3.sha256')
assert len(app)==93 and set(app)==set(old)
assert {p for p in app if app[p]!=old[p]}=={'app/build.gradle','app/src/main/assets/index.html'}
assert json.loads((v/'build/build.json').read_text())['core_sha256']=='0eef0f26be0658481cb8a3680c008d98c85930f0f3df6e5b5e9626a2f0dde4b9'
receipt=read('build/replay.csv')
assert len(receipt)==36
assert {r['panel']for r in receipt if r['match']=='0'}=={'controls/probes/frames.csv.gz','controls/probes/trials.csv'}
for r in receipt:
    assert digest(v.parent/r['reference'])==r['reference_sha']
    if not r['panel'].startswith('motion/'):assert digest(v/r['panel'])==r['sha']
    assert (r['sha']==r['reference_sha'])==(r['match']=='1')
diff=Counter(k for a,b in zip(read('controls/probes/trials.csv'),read('../v018/controls/probes/trials.csv'),strict=True)for k in a if a[k]!=b[k])
assert diff=={'late_resid_c':19}
key=lambda r:tuple(r[k]for k in ('id','rate','route','mode','pad'))
rs=read('bank/runs.csv.gz')
keys={key(r)for r in rs}
assert len(rs)==len(keys)==69390 and len({r['upstream']for r in rs})==2577
assert sum(r['release_check']=='1'for r in rs)==6494
assert total(rs,'labels_changed','stream_changed')==[0,367]
groups=defaultdict(Counter)
hashes={}
for r in rs:
    seq=r['early']+r['late']+r['end']
    assert set(seq)<=set('-+uUdDx')
    assert bool(r['first_ms'])==('+++'in seq)
    assert r['panel']!='native' or r['pad']=='0'
    if r['panel']=='native' and r['rate']=='48000' and r['route']=='mic':
        hashes[r['id'],r['mode']]=r['sha']
    for p in ('all',r['panel']):
        groups[p].update(trials=1,frames=len(seq),on=seq.count('+'),blank=seq.count('-'),off=len(seq)-seq.count('+')-seq.count('-'),
            lock=int('+++'in seq),empty=int(not seq.strip('-')),bad_run=int(bool(re.search('[uUdDx]{3}',seq))),
            oct_run=int(bool(re.search('[uUdD]{3}',seq))))
assert groups['all']['frames']==3416735 and groups['native']['lock']==28309
for z in read('bank/summary.csv'):
    if z['axis']=='total' and z['panel'] in groups:
        assert all(int(z[k])==n for k,n in groups[z['panel']].items())
extra=read('bank/extra.csv')
assert len({key(r)for r in extra}-keys)==1512 and total(extra,'same_output','same_label')==[1512,1512]
assert len(read('bank/starts.csv'))==4615
assert len(read('bank/misses.csv'))==4161
assert total(read('bank/late-blanks.csv'),'supported')==[306]
up=[r for r in read('bank/late-upper.csv')if int(r['order'])]
assert len(up)==330 and total(up,'independent_checks','matched_order_hops')==[37,4996]
lev=read('bank/levels.csv')
assert len(lev)==6240 and sum(r['db']=='-42' for r in lev)==1560
for r in lev:
    if r['db']=='-42':assert hashes[r['id'],r['mode']]==r['stream']
for z in read('bank/level-evidence.csv'):
    assert sum(int(z[k])for k in ('near','blank','wrong'))==int(z['ticks'])
for prefix,expected in [('',229790),('bass-',6500)]:
    assert sum(1 for _ in reader(v/f'bank/{prefix}errors.csv.gz'))==expected
assert total(read('tails/v0100-runs.csv'),'hops','upper','persistent')==[776,439,42]
assert len(read('travel/hashes.csv'))==2688
plan=read('travel/plan.csv')
assert len(set(z['upstream']for z in plan))==192
assert set(Counter((z['split'],z['family']) for z in plan).values())=={12}
trials=read('travel/trials.csv')
for late,expected in [(False,[1034,198,298,608]),(True,[181,38,70,103])]:
    g=[r for r in trials if (r['path']=='late')==late]
    assert len(g)==(384 if late else 1536)
    assert total(g,'supported','strict','hold1','hold5')==expected
    assert all(r['strict']<=r['hold1']<=r['hold5']<=r['supported']for r in g)
assert total([r for r in read('field/long-paired.csv') if r['family']!='Generated'],'hit3','held','held_5')==[856,231,874]
assert total(read('field/short-paired.csv'),'hit3','held','held_5')==[394,82,211]
assert len(read('beats/trials.csv'))==2640
stationary=[r for r in read('beats/stationary.csv') if r['eligible']=='1']
assert len(stationary)==655 and total(stationary,'out_run')==[30]
assert total(read('trace/streams.csv')+read('trace/2608/streams.csv'),'hops')==[71897]
if (v/'checksums.sha256').exists():
    for path,value in inventory('checksums.sha256').items():
        assert digest(root/path,True)==value,path
print('Verified input identity, archived comparisons, full bank, movement, beat, trace and decay totals.')
