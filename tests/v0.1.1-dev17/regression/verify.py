"""Audit the shipped regression report and its historical evidence without private media."""
import csv
import gzip
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

if not __debug__:
    raise RuntimeError('Enable Python assertions when verifying the regression results.')
if len(sys.argv)!=3 and not (len(sys.argv)==4 and sys.argv[3]=='A8'):
    raise SystemExit('Usage: verify.py DEV RESULTS')
kit,report=map(Path,sys.argv[1:3])
old=kit/'validation/v0.1.1-dev16/regression'
core=dict(line.split() for line in Path(__file__).with_name('cores.txt').read_text().splitlines())
if len(sys.argv)==4:core['17']=core['a8']
if (report/'screen').is_dir():
    import subprocess
    subprocess.run([sys.executable,__file__,kit,report/'screen','A8'],check=True)
def read(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open())as handle:
        yield from csv.DictReader(handle)
def rows(name):
    return list(read(report/(name+'.csv')))
def prior(name):
    return list(read(old/(name+'.csv')))
def info(name):
    return json.loads((report/(name+'.json')).read_text())
def check(rows,keys):
    data={tuple(r[k]for k in keys):r for r in rows}
    assert len(data)==len(rows)
    return data
def same(a,b,keys):
    assert all(a[k]==b[k] for k in keys),(a,b)
def digest(values):
    return hashlib.sha256(''.join(s+'\n'for s in values).encode()).hexdigest()
def count(rows,k):
    return sum(int(r[k])for r in rows)
refs=rows('references')
assert len(refs)>40
for r in refs:
    f=(kit/r['path']).resolve()
    assert f.is_relative_to(kit.resolve())
    assert hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256'],r['path']
coverage={r['panel']:r for r in rows('coverage')}
def panel(name,n,fresh):
    r=coverage[name]
    assert int(r['comparisons'])==n and int(r['direct'])==fresh and int(r['retained'])==n-fresh,name
keys='panel id rate route mode pad'.split()
ident=lambda r:tuple(r[k]for k in keys)
fresh=check(rows('bank/replays'),keys)
before=kit/'validation/v0.1.1-dev15/bank/strobes.csv.gz'
after=old/'bank/strobes.csv.gz'
catalog={r['id']:r for r in read(kit/'validation/v016/range/range/catalog.csv')}
edited=set()
changed=set()
groups=set()
n=0;frames=0
for x,y in zip(read(before),read(after),strict=True):
    same(x,y,[*keys,'rings','hops'])
    k=ident(x)
    if x['mono']!=y['mono']:edited.add(k)
    if k in fresh:
        z=fresh[k]
        same(y,z,[*keys,'rings','hops'])
        assert z['dev16']==y['mono']
        if z['dev17']!=z['dev16']:changed.add(k)
        groups.add(catalog[z['id']]['instrument'])
    n+=1;frames+=int(y['hops'])
assert changed<=edited<=fresh.keys() and len(edited)==178
assert len(groups)==71 and len(catalog)==3247 and n==69390 and frames==4841472
base=info('bank/summary')
assert base['dev16']==core['16'] and base['dev17']==core['17']
assert len(fresh)==base['direct'] and len(changed)==base['changed']
panel('bank',n,len(fresh))
edits=rows('bank/edits')
assert {ident(r)for r in edits}==changed
assert len(check(edits,keys+['sample']))==base['frames']
for r in edits:
    assert int(r['sample'])%{44100:1050,48000:1144}[int(r['rate'])]==0
    delta=1200*math.log2(float(r['dev17_hz'])/float(r['dev16_hz']))
    assert abs(delta-float(r['delta_c']))<1e-9
assert max((abs(float(r['delta_c'])) for r in edits),default=0)==base['peak_cent']
for r in rows('bank/coverage'):
    assert int(r['direct'])+int(r['retained'])==int(r['starts'])
    assert all(int(r[k])==0 for k in ('track','target','class_changes','onsets','rings'))
assert [r for r in rows('bank/acquisition')if r['build']=='dev17']==[dict(r,build='dev17') for r in prior('bank/acquisition') if r['build']=='dev16']
steps=Counter()
for r in rows('bank/excursions'):
    cut=float(r['limit'])
    delta=int(float(r['dev17'])>cut)-int(float(r['dev16'])>cut)
    assert delta==int(r['delta']) and ident(r) in changed
    steps[cut]+=delta
for a,b in zip(prior('bank/span'),rows('bank/span'),strict=True):
    same(a,b,['kind','axis','value','limit','hops'])
    assert (a['dev16_valid'],a['dev16_count'])==(b['valid'],b['dev16'])
    assert int(b['dev17'])-int(b['dev16'])==int(b['delta'])
    if b['axis']=='total' and b['kind']=='retreat' and b['hops']=='1':
        assert int(b['valid'])==2350058 and steps[float(b['limit'])]==int(b['delta'])
print('Verified natural bank and paired threshold totals.')
for tag,event,streams,conditions in [('series','half_ms',1728,1152),('reversal','correct',576,288)]:
    pairs=rows('transfer/'+tag)
    ref=prior('transfer/'+('series16' if tag=='series' else 'holds16'))
    record=info('transfer/'+tag)
    assert len(pairs)==conditions==record['conditions']
    hits=0
    for a,b in zip(ref,pairs,strict=True):
        same(a,b,['id','mode','family','scheduled'])
        assert a[event]==b['dev16_ms'] and a['valid'if tag=='series'else 'supported']==b['supported']
        assert b['dev16_ms']==b['dev17_ms']
        hits+=bool(b['dev17_ms'])
    assert hits==record['matched']==record['dev16']==record['dev17']
    assert sum(record[k]for k in ('lost','gained','slower','faster'))==0
    assert len(rows('transfer/'+tag+'-streams'))==streams
for tag,source,key in [('series','series-streams16','stream'),('hold','hold-streams16','output')]:
    for a,b in zip(prior('transfer/'+source),rows('transfer/'+tag+'-streams'),strict=True):
        same(a,b,['id','mode','pcm'])
        assert b['dev16']==a[key]
num=count(rows('transfer/reversal-streams'),'direct')
for kind in ('reversals','holds'):panel(kind,576,num)
panel('continuous',1728,len(rows('transfer/fresh')) if (report/'transfer/fresh.csv').exists() else 1728)
grid=rows('offgrid/streams')
assert len(grid)==2688
for a,b in zip(prior('offgrid/streams'),grid,strict=True):
    same(a,b,['id','path','route','pcm','dev16'])
    assert b['dev16']==b['dev17']
panel('offgrid',2688,len(rows('offgrid/fresh')) if (report/'offgrid/fresh.csv').exists() else 2688)
print('Verified reversal, continuous and off-grid comparisons.')
for a,b in zip(prior('safety/inventory'),rows('safety/inventory'),strict=True):
    same(a,b,['panel','streams','pcm','dev16'])
    assert int(b['streams'])==int(b['direct'])+int(b['retained'])
    assert a['dev15']==a['dev16']==b['dev17']
    if b['panel']=='unisons':
        retained=int(b['direct'])==0
        q=rows('screen/safety/unisons' if retained else 'safety/unisons')
        assert len(q)==864 and all(x['core']==core['a8' if retained else '17']for x in q)
        for key in ('stream','pcm'):assert digest(x[key]for x in q)==b['dev17' if key=='stream' else 'pcm']
        fixed=[x for x in q if x['shape']=='fixed']
        assert len(fixed)==288 and count(fixed,'late_step1')==524 and count(fixed,'dip_step1')==533
inv=rows('safety/inventory')
assert len(inv)==12 and count(inv,'streams')==9694
panel('interference',9694,count(inv,'direct'))
aux=rows('auxiliary/coverage')
assert len(aux)==15 and count(aux,'trials')==24693
panel('auxiliary',24693,count(aux,'direct'))
for a,b in zip(prior('auxiliary/digests'),rows('auxiliary/digests'),strict=True):
    same(a,b,['table','dev15','dev16'])
    assert b['dev16']==b['dev17'],b['table']
for r in rows('auxiliary/controls'):assert r['dev16']==r['dev17']
print('Verified 12 interference panels and 16 auxiliary digests.')
for name,n,hops in [('primary',81,405906),('older',12,86171)]:
    q=rows('field/'+name)
    assert len(q)==n and count(q,'hops')==hops
    for a,b in zip(prior('field/'+name),q,strict=True):
        same(a,b,['trace','hops','dev16'])
        assert b['dev16']==b['dev17']
    panel(name+' field',n,count(q,'direct'))
assert rows('field/inputs')==prior('field/inputs')
skips=rows('field/optional-host-checks')
assert len(skips)==19 and len({r['fixture']for r in skips})==13 and all(r['outcome']=='skipped' for r in skips)
assert Counter(r['same_as_recording_panel']for r in skips)=={'no':17,'unknown':2}
gates=rows('gates')
assert len(check(gates,['metric']))==21
for g in gates:
    before=float(g['dev16']);after=float(g['dev17'])
    assert g['goal'] in ('same','at_most') and int(g['met'])==1
    assert before==after if g['goal']=='same' else after<=before
motions=rows('bank/motion')
different=[r for r in motions if r['new']!=r['old']]
assert len(different)==4 and all(r['id']=='plk_han_072_042' and r['lag_hops']=='0' and
                                 r['old']=='correct' and r['new']=='flat' for r in different)
hold=[r for r in rows('transfer/hold-edits') if r['dev16']!=r['dev17']]
assert len(hold)==43 and len({r['id']for r in hold})==2
assert max(abs(1200*math.log2(float(r['dev17'])/float(r['dev16']))) for r in hold) < .589
print('Verified 93 field trace digests. The 19 optional host checks remain separate.')
if (report/'screen').is_dir():
    from arm_comparison import compare
    paired=rows('arm-comparison')
    assert paired==list(compare(report))
    assert len(paired)==9 and all(int(r['changed_digests'])==0 for r in paired)
    print('Verified paired A8 and A9 evidence for all nine panels.')
# Independently check direct selection and all published response input manifests.
anchor={(r['id'],r['mode'],float(r['amount']),int(r['pad'])):r
        for r in read(old.parent/'history-legacy.csv.gz') if r['path']=='reverse'}
assert len(anchor)==576
chosen=set()
for r in rows('transfer/reversal-streams'):
    key=(r['id'],r['mode'],float(r['amount']),int(r['pad']))
    saved=anchor.pop(key)
    same(r,saved,['aux','pcm'])
    assert saved['stream16']==r['dev16']==r['dev17']
    if int(r['direct']):chosen.add(r['id'])
    else:assert saved['stream15']==saved['stream16']
assert not anchor and 6*len(chosen)==num
for r in rows('transfer/hold-streams'):
    if r['id'] not in chosen:assert r['dev15']==r['dev16']==r['dev17']
for tag,cases,identity in [('transfer','transfer/series-streams',['key','mode','sign']),
                           ('offgrid','offgrid/streams',['id','path','route','pcm'])]:
    if not (report/tag/'fresh.csv').is_file():continue
    data=check(rows(cases),identity)
    for key,record in check(rows(tag+'/fresh'),identity).items():
        paired=data[key]
        same(record,paired,['id','pcm'])
        assert record['stream']==paired['dev17']
        if tag=='transfer':same(record,paired,['detection','rings','frames'])
for table in ('controls','control-groups','pitch-edits'):
    for r in rows('auxiliary/'+table):assert r['dev16']==r['dev17']
if (report/'auxiliary/tail-screen.csv').is_file():
    assert count(aux,'direct')==2967
    bytest={r['test']:int(r['direct'])for r in aux}
    assert bytest['range']==2*len(check(rows('auxiliary/range-cases'),['case']))==386
    extra=rows('auxiliary/extra-rechecks')
    assert bytest['extra']==len(extra)==23
    for r in extra:assert r['dev16']==r['dev17']
    assert sum(bytest[t] for t in ('neighbors','balanced','phase','energy','synthetic','descending','pairs'))==2558
    markers=rows('auxiliary/tail-screen')
    assert count(markers,'rows')==1599 and count(markers,'publications')==0
    frozen={r['table']:r['dev16'] for r in prior('auxiliary/digests')}
    for r in markers:assert frozen['tails/dev2-'+r['table']+'.csv']==r['sha256']
print('Verified selected streams, auxiliary controls and scoped tail evidence.')
