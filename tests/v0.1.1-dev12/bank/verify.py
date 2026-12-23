"""Cross-check compact reports without raw audio or external Python packages."""
from pathlib import Path

import sys,csv,gzip,json,math
from collections import Counter,defaultdict
sys.dont_write_bytecode = True

dev=Path(__file__).resolve().parents[3]
old=dev/'validation/v0.1.1-dev10/bank'
prev11=dev/'validation/v0.1.1-dev11/bank'
report=Path(sys.argv[1]) if len(sys.argv)>1 else dev/'validation/v0.1.1-dev12/bank'
def entries(name,folder=report):
    with (folder/name).open(newline='') as f:return list(csv.DictReader(f))
def selected(name,**where):
    result,=[r for r in entries(name) if all(r[k]==v for k,v in where.items())]
    return result
def same(r,columns,expected):
    values=[int(r[k]) for k in columns.split()]
    assert values==expected,(columns,values,expected)
def json_data(path):return json.loads(path.read_text())
def core(path):return json_data(path/'probes/run.json')['core_sha256']
history=json_data(old/'coverage.json')
info=json_data(report/'coverage.json')
assert info['dev9_core']==history['dev9_core']==core(old.parent.parent/'v0.1.1-dev9/bank')
assert info['dev10_core']==history['dev10_core']==core(old)
assert info['dev11_core']==json_data(prev11/'coverage.json')['dev11_core']==core(prev11)
assert info['dev12_core']==core(report)==json_data(report/'acoustic/v018.json')['core']
assert gzip.decompress((report/'inputs.csv.gz').read_bytes())==gzip.decompress((old/'inputs.csv.gz').read_bytes())
same(info,'dev12_native_total dev12_auxiliary_total full_stream_callbacks ocarina_total ocarina_callbacks muted_total muted_callbacks low_register_subset',[69390,24693,4841472,324,23112,864,61584,11520])
assert info['dev12_panels']==dict(native=32470,offset=12160,balanced=24760)
for panel,count in [('paired-hashes.csv',9),('control-hashes.csv',16)]:
    records=entries(panel)
    assert len(records)==count
    for prev,r in zip(entries(panel,prev11),records,strict=True):
        assert prev['table']==r['table'] and prev['dev9']==prev['dev11']==r['dev9']
    for prev,r in zip(entries(panel,old),records,strict=True):
        assert prev['table']==r['table'] and prev['dev9']==prev['dev10']==r['dev9']
        assert int(r['exact'])==int(r['dev9']==r['dev12'])
        if r['table'] in ('summary.csv', 'spectral.csv.gz', 'bass-guides.csv', 'decay.csv'):
            assert int(r['exact']) == 1, r['table']
        if r['table'] == 'runs.csv.gz':
            assert int(r['exact']) == 0
same(selected('summary.csv',panel='all',axis='total',value='all'),'clips upstream trials frames lock empty bad_run oct_run',[3247,2577,69390,3416735,60126,5880,4906,2116])
assert len(entries('families.csv'))==8
groups=[r for r in entries('instrument-pairs.csv') if r['axis']=='instrument']
assert len(groups)==71 and sum(int(r['starts']) for r in groups)==69390
for r in groups:
    same(r,'changed_sequences earlier later lost_lock new_lock',[0]*5)
    for name in r:
        if name.startswith('dev9_'):
            assert r[name] == r[name.replace('dev9_', 'dev12_')], (r['value'],name)
keys = ('panel','id','rate','route','mode','pad')
def identity(r):return tuple(r[k] for k in keys)
changed = {identity(r):r for r in entries('changed-streams.csv')}
assert len(changed) == len(entries('changed-streams.csv')) == info['changed_streams']
assert len(changed) == sum(int(r['edited_streams']) for r in groups)
deltas = entries('changed.csv')
counts = Counter(identity(r) for r in deltas)
assert set(counts)==set(changed)
assert len(deltas) == sum(int(r['pitch_edits']) for r in entries('families.csv'))
assert all(abs(1200*math.log2(float(r['dev12_hz'])/float(r['dev9_hz']))-float(r['delta_cents']))<=.00000501 for r in deltas)
assert len(entries('rings.csv')) == len(entries('three-rings.csv')) == len(changed)
for r,q in zip(entries('rings.csv'),entries('three-rings.csv'),strict=True):
    key = identity(r)
    assert key == identity(q)
    assert int(r['changes']) == counts[key] and r['hops'] == q['hops']
    assert all(r[name] == changed[key][name] for name in ('dev9','dev12'))
    assert q['dev12_rings'] == r['rings_dev12'] == r['rings_dev9'] == q['dev10_rings'] == q['dev11_rings']
    assert q['changed_from_dev10'] == q['changed_from_dev11'] == r['ring_changed'] == '0'
assert len(entries('limits-frames.csv')) == len(deltas)
assert len(entries('piano-fit.csv')) == 2*sum(r['family']=='Piano' for r in deltas)
assert len(entries('local.csv')) == len(deltas)
assert len(entries('all-partials.csv')) == 4*len(deltas)
clips = entries('changed-clips.csv')
assert len(clips) == len({r['id'] for r in deltas}) == 11
assert len(deltas) == 25 and len(changed) == 17
same(selected('all-starts.csv',axis='total',value='All'),'starts ticks missing changed closer farther dev9_within_1 dev12_within_1 dev9_within_5 dev12_within_5',
     [69390,493614,72651,7,2,5,157800,157798,322505,322505])
ticks = entries('all-starts-changes.csv')
losses = [r for r in ticks if abs(float(r['dev9_c']))<=1<abs(float(r['dev12_c']))]
assert len(ticks) == 7 and len(losses) == 2
assert {r['instrument'] for r in losses} == {'BassTrombone'} and len({r['id'] for r in losses}) == 1
for row in entries('all-starts-timing.csv'):
    same(row,'earlier later lost new',[0,0,0,0])
    assert all(row[k]==row[k.replace('dev9_', 'dev12_')] for k in row if k.startswith('dev9_'))
assert not entries('bass-grid-changes.csv')
assert len(entries('guide-changes.csv')) == 3
assert sum(int(r['hops']) for r in entries('three-rings.csv')) == 1209
assert [(r['table']) for r in entries('paired-hashes.csv') if r['exact']=='0'] == ['runs.csv.gz','errors.csv.gz']
for r in clips:
    assert int(r['frames']) == sum(u['id']==r['id'] for u in deltas)
    assert int(r['changed_starts']) == sum(key[1]==r['id'] for key in counts)
    assert r['branches'] and float(r['max_c']) == max(abs(float(u['delta_cents'])) for u in deltas if u['id']==r['id'])
for r in entries('piano-fit.csv'):
    if r['method']=='supported':
        assert len(r['orders'].split()) >= 4
        assert 0 <= float(r['stiffness']) <= .01
        assert float(r['rms']) <= 1.5 and float(r['sensitivity']) <= 1.5
        for tag in ('dev9','dev12'):
            assert abs(1200*math.log2(float(r[tag+'_hz'])/float(r['first']))-float(r[tag+'_error'])) < 1e-6
    else:
        assert r['dev9_error']==r['dev12_error']==''
assert all(float(r['dev12_hz'])>0 and float(r['dev9_hz'])>0 for r in deltas)
for r in entries('local.csv'):
    for guide in ('long','short','center_long','center_short'):
        if r[guide+'_hz']:
            for tag in ('dev9','dev12'):
                delta = 1200*math.log2(float(r[tag+'_hz'])/float(r[guide+'_hz']))
                assert abs(delta-float(r[guide+'_'+tag])) < 1e-5
assert sum({r['test']:int(r['trials'])for r in entries('controls.csv')}.values())==24693
assert all(r['changed_sequences']=='0' for r in entries('controls.csv'))
assert all(r['dev9']==r['dev12'] for r in entries('controls.csv'))
control_deltas = entries('control-differences.csv')
assert {r['table'] for r in control_deltas} == {r['table'] for r in entries('control-hashes.csv') if r['exact']=='0'}
for r in entries('control-hashes.csv'):
    assert int(r['changed_rows']) == len({u['row'] for u in control_deltas if u['table']==r['table']})
assert [(r['table'],r['row'],r['column']) for r in control_deltas] == [('field/pairs/v018.csv','8','stream_sha256')]
pairs = entries('pair-edits.csv')
assert {r['row'] for r in pairs} == {r['row'] for r in control_deltas if r['table']=='field/pairs/v018.csv'}
assert len(pairs) == 1 and pairs[0]['hit']=='1' and pairs[0]['case']=='FluteVibrato-0'
assert abs(float(pairs[0]['delta_cents'])-.534537)<.000001
assert not entries('changed-arrivals.csv') and not entries('changed-labels.csv')
treble=[r for r in entries('summary.csv') if r['panel']=='all' and r['axis']=='band' and r['value'] in ('C6-B6','C7-C8')]
assert [sum(int(r[k])for r in treble) for k in ('trials','lock','empty','bad_run','oct_run')]==[10944,9090,1427,558,198]
neighbors = defaultdict(Counter)
for r in entries('neighbors.csv'):
    for group in [('total', 'all'), ('family', r['family']), ('instrument',r['instrument'])]:
        neighbor = neighbors[group]
        for kind in ('step','excursion'):
            before = r['dev9_'+kind+'_c']
            after = r['dev12_'+kind+'_c']
            assert bool(before)==bool(after)
            if before:
                for threshold, name in [(.05,'005'), (.1,'01'), (.25,'025'), (1,'1'), (3,'3'), (5,'5')]:
                    k = kind+'_'+name
                    neighbor[k+'_added'] += int(float(before)<=threshold<float(after))
                    neighbor[k+'_avoided'] += int(float(after)<=threshold<float(before))
for r in entries('neighbor-summary.csv'):
    if r['axis'] in ('total','family','instrument'):
        actual = neighbors[(r['axis'],r['value'])]
        assert all(int(r[k])==count for k,count in actual.items())
for col in clips[0]:
    if col.startswith('net_'):
        key = col[4:]
        c = neighbors['total','all']
        assert sum(int(r[col]) for r in clips) == c[key+'_added'] - c[key+'_avoided']
for r in entries('stability.csv'):
    if r['axis'] in ('total','family','instrument'):
        c = neighbors[r['axis'],r['value']]
        for k in ('step_1','step_3','step_5','excursion_1','excursion_3','excursion_5'):
            assert int(r['dev12_'+k])-int(r['dev9_'+k]) == c[k+'_added']-c[k+'_avoided']
for name,col,count in [('ocarina','sha',324),('muted','mono',864)]:
    panel=name+'-streams.csv'
    cases=entries(panel)
    assert len(cases)==count
    for a,b in zip(entries(panel,prev11),cases,strict=True):
        assert a['dev11_'+col]==a['dev9_'+col]==b['dev9_'+col]
        assert all(a[k]==b[k] for k in ('pcm','rate','mode','pad','frames','align','strobe'))
    for a,b in zip(entries(panel,old),cases,strict=True):
        assert a['dev10_'+col]==a['dev9_'+col]==b['dev9_'+col]
        if name=='ocarina':
            assert b['dev9_'+col]==b['dev12_'+col]
        else:
            assert int(b['changed'])==int(b['dev9_'+col]!=b['dev12_'+col])
        assert all(a[k]==b[k] for k in ('pcm','rate','mode','pad','frames','align','strobe'))
same(selected('ocarina-summary.csv',axis='all',value='all',version='dev12'),'trials triples excursion_1 excursion_3 missing',[324,2988,26,0,0])
same(selected('muted-summary.csv',axis='all',value='all'),'streams changed supported callbacks dev12_over1 dev12_over3',[864,1,32651,61584,203,9])
assert not entries('muted-changes.csv')
tail, = entries('muted-full-edits.csv')
assert abs(float(tail['delta_cents'])-.52861) < .000001 and float(tail['ms']) >= 1100
altered, = [r for r in entries('muted-streams.csv') if int(r['changed'])]
assert all(tail[k] == altered[k] for k in ('rate','id','mode','align','pad'))
same(selected('boundary-steps.csv',axis='all',kind='same'),'starts edge_starts edge_readings pairs edited baseline_over1 baseline_over5',[69390,2412,21750,22008,0,4254,1802])
same(selected('boundary-steps.csv',axis='all',kind='adjacent'),'pairs edited',[666,0])
for a,b in zip(entries('boundary-baseline.csv'),entries('boundary-steps.csv'),strict=True):
    assert all(b[k]==v for k,v in a.items())
    for threshold in ('1','3','5'):
        assert b['baseline_over'+threshold]==b['dev12_over'+threshold]
assert not entries('boundary-edits.csv')
from three_versions import table
assert entries("three-versions.csv") == table(report)
steps = entries('microsteps.csv')
assert len(steps) == 80
for a, b in zip(steps, entries("three-versions.csv"), strict=True):
    assert all(a[key] == b[key] for key in ('axis', 'family', 'value', 'starts', 'pairs', 'triples'))
    for tag in ('dev10','dev11','dev12'):
        for kind in ('step','excursion'):
            measures = [a[tag+'_'+kind+'_'+threshold] for threshold in ('005','01','025','1')]
            assert measures[-1] == b[tag+'_'+kind+'_1']
            assert all(int(x) >= int(y) for x,y in zip(measures,measures[1:]))
    for name in a:
        if name.startswith('dev10_'):
            assert a[name] == a[name.replace('dev10_', 'dev11_')]
            c = neighbors[a['axis'],a['value']]
            assert int(a[name.replace('dev10_', 'dev12_')])-int(a[name]) == c[name[6:]+'_added']-c[name[6:]+'_avoided']
for key in steps[0]:
    if key.startswith('dev') or key in ('pairs','triples','starts'):
        for category in ('family','instrument'):
            assert int(steps[0][key]) == sum(int(r[key]) for r in steps if r['axis'] == category)
same(steps[0], 'dev11_step_005 dev11_step_01 dev11_step_025 dev11_excursion_005 dev11_excursion_01 dev11_excursion_025',
     [1428735,1174670,796966,189566,142251,81533])
print(len(changed),'edited starts and',len(deltas),'frequency updates. Full optional strobe checks passed.')
print('Bank report verified. 69,390 starts, 24,693 controls, 324 ocarina starts, 864 muted trumpet starts and 22,008 same-target boundary pairs.')
