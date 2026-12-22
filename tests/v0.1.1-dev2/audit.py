"""Cross-check the published dev2 comparison, without external recordings."""
from pathlib import Path
import csv
import json
import re
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1]
OUT = KIT / 'validation/v0.1.1-dev2'
PREV = OUT.parent / 'v0.1.1-dev1'

def rows(name):
    with (OUT/name).open(newline='') as f:
        return list(csv.DictReader(f))

def count(data, *keys):
    return tuple(sum(int(z[k]) for z in data) for k in keys)

def read(name):
    return json.loads((OUT/name).read_text())

def links():
    checked = 0
    for root in (OUT, HERE, KIT/'docs/v0.1.1-dev2'):
        for filename in root.rglob('*.md'):
            for value in re.findall(r'\]\(([^)]+)\)',filename.read_text()):
                if '://' in value or value.startswith('#'):
                    continue
                target = filename.parent/unquote(value.partition('#')[0])
                assert target.exists(),(filename, value)
                checked+=1
    print(checked,'relative document links resolved.')

def short():
    data=rows('short/paired.csv')
    assert len(data)==738 and len({x['id'] for x in data})==82
    assert len({(x['id'],x['mode'],x['path']) for x in data})==len(data)
    assert count(data,'hit3_1','hit3_2','held_1','held_2','held_5_1','held_5_2') == (394,400,82,91,211,220)
    assert count(data,'end_over5_1','end_over5_2','new_over5','new_back5','changed_controls') == (1787,1712,0,0,0)
    shifts=[float(z['delay_ms']) for z in data if z['delay_ms']]
    assert len(shifts)==394 and max(shifts)==0 and sum(s<0 for s in shifts)==17
    for k in ('held','held_1','held_5','hit3'):
        assert all(z[k+'_2']>=z[k+'_1'] for z in data)
    for k,now in [('held',1),('held_5',3)]:
        losses=[z for z in data if z[k+'_17']=='1' and z[k+'_1']=='0']
        assert len(losses)==4 and count(losses,k+'_2')==(now,)
    print('Verified short-turn matches and historical exceptions.')

def motion(core):
    manifests=rows('motion/provenance.csv')
    assert count(manifests,'streams','fresh','shared')==(6939,42,6897)
    assert all(z['core']==core for z in manifests)
    assert count(rows('motion/identity.csv'),'streams','changed')==(6939,39)
    guards=rows('motion/guards.csv')
    assert len(guards)==51 and count(guards,'passed')==(51,)
    field=rows('motion/field-streams.csv')
    assert len(field)==81
    assert count(field,'hops','hz_changed','detection_changed','target_changed','harmonics_changed')==(405906,0,0,0,0)
    overview={(z['panel'],z['metric']):z for z in rows('motion/overview.csv') if z['axis']=='all'}
    for panel,n,a,b,c,d in [('long-recorded-legacy',1440,231,235,874,877),
            ('long-generated-legacy',540,340,341,514,514),('travel-regular-fixed',1536,198,198,608,609),
            ('travel-late-fixed',384,38,38,103,103)]:
        keys=('held','held_5') if panel.startswith('long') else ('strict','hold5')
        for k,left,right in zip(keys,(a,c),(b,d),strict=True):
            z=overview[panel,k]
            assert int(z['trials'])==n and float(z['dev1'])==left and float(z['dev2'])==right
            assert z['decreased']=='0' and z['dropped']=='0'
    print('Verified long and off-grid controls and native field coverage.')

def reversals(core):
    fixed=[]
    for k in ('','transfer/','confirm/','confirm/transfer/'):
        prefix='reversals/'+k
        assert rows(prefix+'builds.csv')[-1]['core']==core
        fixed.extend(z for z in rows(prefix+'summary.csv') if z['axis']=='all' and z['comparison']=='fixed')
    assert sorted(int(z['n']) for z in fixed)==[96,108,384,720,768,2880]
    assert count(fixed,'n','earlier','later','arrival_drop','strict_drop','hold5_drop','back5_add')==(4956,107,0,0,0,0,0)
    print('Verified six fixed-guide reversal panels.')

def beats(core):
    assert read('beats/identity.json')['core']==core==rows('pilots/limits.csv')[-1]['core']
    for name in ('stationary.csv','strobe.csv','strobe-summary.csv'):
        assert (PREV/'beats'/name).read_bytes()==(OUT/'beats'/name).read_bytes()
    assert count(rows('beats/audit.csv'),'streams','frames','fixed_streams','changed_fixed','changed_other_fields')==(2640,207120,792,0,0)
    stable=[z for z in rows('beats/stationary.csv') if int(z['eligible'])]
    assert len(stable)==655 and count(stable,'new_out_run','new_blank_run')==(30,0)
    assert count(rows('beats/strobe-js.csv'),'changed_first')==(0,)
    print('Verified stationary beat and phase controls.')

def continuity():
    scenes=rows('continuity/summary.csv')
    assert count(scenes,'n','frames','changed','changed_frames')==(612,46512,62,305)
    assert len(rows('continuity/changed.csv'))==305
    for z in scenes:
        if z['scene']!='waver':
            assert z['after_impact']=='0'
    assert rows('continuity/reset-dev1.csv')==rows('continuity/reset-dev2.csv')
    assert count(rows('continuity/reset-dev2.csv'),'changed')==(4,)
    interrupt=rows('continuity/interrupt.csv')
    assert len(interrupt)==144 and sum(not z['dev2_ms'] for z in interrupt)==3
    for z in interrupt:
        for key in ('ms','miss','outside5'):
            assert z['dev1_'+key]==z['dev2_'+key]
    assert count(interrupt,'post_changed','late_changed','dev2_miss')==(119,3,41)
    print('Verified modulation, reset, interruption and route coverage.')

def bank(core):
    header=next(z for z in rows('bank/bank-pairs.csv') if z['panel']=='all' and z['axis']=='total')
    assert count([header],'runs','frames','changed_streams','changed_labels','changed_onsets','changed_ticks')==(69390,3416735,65,0,0,0)
    assert not rows('bank/changed-labels.csv') and not rows('bank/changed-arrivals.csv')
    assert len(rows('bank/changed-streams.csv'))==65
    assert len(rows('bank/changed.csv'))==229
    assert count(rows('bank/rings.csv'),'hops','ring_changed','changes')==(4580,0,229)
    assert all(z['rings1']==z['rings2'] for z in rows('bank/rings.csv'))
    main=next(z for z in rows('bank/summary.csv') if z['panel']=='native' and z['axis']=='total')
    assert count([main],'clips','trials','lock','empty','bad_run','oct_run')==(3247,32470,28309,2761,2099,857)
    extra=rows('bank/control-hashes.csv')
    assert len(extra)==16 and all(z['exact']=='1' and z['dev1']==z['dev2'] for z in extra)
    amend=rows('bank/amendment.csv')
    assert len(amend)==68 and sum(z['dev1']!=z['P13'] for z in amend)==65
    assert all(z['P10']!=z['dev1'] for z in amend)
    assert next(z['core'] for z in rows('bank/amendment-hashes.csv') if z['build']=='P13')==core
    assert read('bank/probes/run.json')['core_sha256']==core
    print('Verified bank, native labels, changed traces, harmonic observations and auxiliary receipts.')

def builds():
    results=read('build/suites.json')
    assert results['optional_fixture_checks_skipped']==19
    assert results['jni_portable']['passed'] and results['suites_total']==20
    assert results['checks_failed']==0 and results['active_checks_passed']==250
    for path in ('limits.csv','transitions.csv','trials.csv','frames.csv'):
        assert (PREV/'build'/path).read_bytes()==(OUT/'build'/path).read_bytes()
    assert len(rows('build/transitions.csv'))==36
    assert 'Checked 2736 published frames' in (OUT/'build/sanitize.log').read_text()
    print('Verified native transition, daily and sanitizer records.')

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with Python assertions enabled.')
    core=read('build/build.json')['core_sha256']
    assert len(core)==64
    binaries={name:sha for sha,name in (line.split('  ',1) for line in (OUT/'build/native.sha256').read_text().splitlines())}
    assert binaries['play']==read('short/run.json')['play_sha256']
    assert binaries['core.a']==core and binaries['jobs']==read('build/build.json')['binary_sha256']
    short()
    motion(core)
    reversals(core)
    continuity()
    beats(core)
    bank(core)
    builds()
    links()
