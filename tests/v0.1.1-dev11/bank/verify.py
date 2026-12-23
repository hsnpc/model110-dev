"""Cross-check compact reports without raw audio or external Python packages."""
from pathlib import Path

import sys,csv,gzip,json

dev=Path(__file__).resolve().parents[3]
old=dev/'validation/v0.1.1-dev10/bank'
report=Path(sys.argv[1]) if len(sys.argv)>1 else dev/'validation/v0.1.1-dev11/bank'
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
assert info['dev11_core']==core(report)==json_data(report/'acoustic/v018.json')['core']
assert gzip.decompress((report/'inputs.csv.gz').read_bytes())==gzip.decompress((old/'inputs.csv.gz').read_bytes())
same(info,'dev11_native_total dev11_auxiliary_total full_stream_callbacks ocarina_total ocarina_callbacks muted_total muted_callbacks low_register_subset',[69390,24693,4841472,324,23112,864,61584,11520])
assert info['dev11_panels']==dict(native=32470,offset=12160,balanced=24760)
for panel,count in [('paired-hashes.csv',9),('control-hashes.csv',16)]:
    records=entries(panel)
    assert len(records)==count
    for prev,r in zip(entries(panel,old),records,strict=True):
        assert prev['table']==r['table'] and prev['dev9']==prev['dev10']==r['dev9']
        assert int(r['exact'])==int(r['dev9']==r['dev11'])
        assert int(r['exact'])==1, r['table']
same(selected('summary.csv',panel='all',axis='total',value='all'),'clips upstream trials frames lock empty bad_run oct_run',[3247,2577,69390,3416735,60126,5880,4906,2116])
assert len(entries('families.csv'))==8
groups=[r for r in entries('instrument-pairs.csv') if r['axis']=='instrument']
assert len(groups)==71 and sum(int(r['starts']) for r in groups)==69390
for r in groups:
    same(r,'edited_streams changed_sequences earlier later lost_lock new_lock',[0]*6)
assert sum({r['test']:int(r['trials'])for r in entries('controls.csv')}.values())==24693
assert all(r['changed_sequences']=='0' for r in entries('controls.csv'))
assert not entries('changed-streams.csv') and not entries('control-differences.csv')
assert not entries('changed-arrivals.csv') and not entries('changed-labels.csv')
treble=[r for r in entries('summary.csv') if r['panel']=='all' and r['axis']=='band' and r['value'] in ('C6-B6','C7-C8')]
assert [sum(int(r[k])for r in treble) for k in ('trials','lock','empty','bad_run','oct_run')]==[10944,9090,1427,558,198]
for k in ('step_1','step_3','step_5','excursion_1','excursion_3','excursion_5'):
    r=selected('stability.csv',axis='total',value='all')
    assert r['dev9_'+k]==r['dev11_'+k]
for name,col,count in [('ocarina','sha',324),('muted','mono',864)]:
    panel=name+'-streams.csv'
    cases=entries(panel)
    assert len(cases)==count
    for a,b in zip(entries(panel,old),cases,strict=True):
        assert a['dev10_'+col]==a['dev9_'+col]==b['dev9_'+col]==b['dev11_'+col]
        assert all(a[k]==b[k] for k in ('pcm','rate','mode','pad','frames','align','strobe'))
same(selected('ocarina-summary.csv',axis='all',value='all',version='dev11'),'trials triples excursion_1 excursion_3 missing',[324,2988,26,0,0])
same(selected('muted-summary.csv',axis='all',value='all'),'streams changed supported callbacks dev11_over1 dev11_over3',[864,0,32651,61584,203,9])
same(selected('boundary-steps.csv',axis='all',kind='same'),'starts edge_starts edge_readings pairs edited baseline_over1 baseline_over5',[69390,2412,21750,22008,0,4254,1802])
same(selected('boundary-steps.csv',axis='all',kind='adjacent'),'pairs edited',[666,0])
for a,b in zip(entries('boundary-baseline.csv'),entries('boundary-steps.csv'),strict=True):
    assert all(b[k]==v for k,v in a.items())
    for threshold in ('1','3','5'):
        assert b['baseline_over'+threshold]==b['dev11_over'+threshold]
assert not entries('boundary-edits.csv')
p=selected('prepass.csv',axis='total')
assert sum(int(r['starts']) for r in entries('prepass-batches.csv'))==int(p['starts'])
from three_versions import table
assert entries("three-versions.csv") == table(report)
print('Bank report verified. 69,390 starts, 24,693 controls, 324 ocarina starts, 864 muted trumpet starts and 22,008 same-target boundary pairs.')
