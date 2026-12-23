"""Cross-check the published figures and source identity without audio or native binaries."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
dev = here.parents[1]
report = dev/'validation/v0.1.1-dev9'
baseline = dev/'validation/v0.1.1-dev8'


def rows(name, root=report):
    p = root/name
    with (gzip.open(p,'rt') if p.suffix == '.gz' else p.open()) as f:
        return list(csv.DictReader(f))


def select(name, **match):
    candidates = [r for r in rows(name) if all(r[k]==v for k,v in match.items())]
    assert len(candidates) == 1, (name, match)
    return candidates[0]


def counts(row, fields, expected):
    result = tuple(int(float(row[k])) for k in fields.split())
    assert result == tuple(expected), (fields,result,expected)


def core():
    h = (report/'build/native.sha256').read_text().split()[0]
    assert json.loads((report/'build/build.json').read_text())['core_sha256'] == h
    assert json.loads((report/'build/primary.json').read_text())['core']==h
    assert json.loads((report/'build/primary-dev8.json').read_text())['core']==(baseline/'build/native.sha256').read_text().split()[0]
    assert json.loads((report/'build/offgrid.json').read_text())['core']==h
    assert {r['core'] for r in rows('build/field-driver.csv')}=={h}
    assert {r['trace']:r['sha256_18'] for r in rows('build/field-driver.csv')}=={r['trace']:r['dev9'] for r in rows('controls/field.csv')}
    assert (report/'safety/dev9-native.sha256').read_text().split()[0] == h
    for table in ('transfer/builds.csv', 'transfer/historical/builds.csv', 'transfer/crest-builds.csv',
                  'transfer/levels/builds.csv','transfer/recorders/builds.csv'):
        assert {r['core'] for r in rows(table) if r['version']=='dev9'} == {h}
    for section,key in [('plateau','build'),('sources','tag')]:
        assert {r['core'] for r in rows(f'transfer/{section}/builds.csv') if r[key]=='dev9'}=={h}
    content = (report/'build/dev9.sha256').read_text().splitlines()
    earlier = (baseline/'build/dev8.sha256').read_text().splitlines()
    assert len(content)==len(earlier)==95
    assert sum(a!=b for a,b in zip(content,earlier))==3
    if len(sys.argv)>1:
        import zipfile
        app = Path(sys.argv[1])
        assert hashlib.sha256(app.read_bytes()).hexdigest() == (report/'build/AppOnly.sha256').read_text().split()[0]
        with zipfile.ZipFile(app) as z:
            assert z.testzip() is None
            assert len([f for f in z.infolist() if not f.is_dir()]) == 95
            for line in content:
                digest,name=line.split('  ./')
                assert hashlib.sha256(z.read('InstrumentTuner110_Android/'+name)).hexdigest()==digest
    print('Source and build records agree',h)

def legacy():
    summary = json.loads((report/'build/results.json').read_text())
    assert summary['core_lib_sha256']==(report/'build/native.sha256').read_text().split()[0]
    counts(summary,'suites_total suites_passed active_checks_passed checks_failed optional_fixture_checks_skipped',
           (20,20,250,0,19))
    missing=rows('build/optional-inputs.csv')
    assert len(missing)==13 and sum(int(x['skipped_checks']) for x in missing)==19
    print('Portable suite counts and optional inputs agree.')


def detection():
    for root in (baseline,report):
        bank=rows('bank/summary.csv',root)
        total=next(r for r in bank if r['panel']=='all' and r['axis']=='total')
        counts(total,'clips upstream trials frames lock empty bad_run oct_run',
               (3247,2577,69390,3416735,60126,5880,4906,2116))
        high=[r for r in bank if r['panel']=='all' and r['axis']=='band' and r['value'] in ('C6-B6','C7-C8')]
        assert len(high)==2
        assert [sum(int(r[k]) for r in high) for k in ('trials','lock','empty','bad_run','oct_run')]==[10944,9090,1427,558,198]
    labels=select('bank/bank-pairs.csv',panel='all',axis='total',value='all')
    counts(labels,'runs changed_labels changed_onsets new_blank new_wrong',(69390,0,0,0,0))
    rings=rows('bank/rings.csv')
    assert len(rings)==int(labels['changed_streams'])
    assert all(r['ring_changed']=='0' and r['rings_dev8']==r['rings_dev9'] for r in rings)
    groups=rows('bank/instrument-pairs.csv')
    assert sum(r['axis']=='instrument' for r in groups)==71
    assert len(rows('bank/families.csv'))==8
    checks=rows('bank/control-hashes.csv')
    assert len(checks)==16 and all(r['exact']=='1' for r in checks)
    aux=rows('bank/controls.csv')
    assert sum({r['test']:int(r['trials']) for r in aux}.values())==24693
    assert all(r['changed_sequences']=='0' for r in aux)
    counts(select('bank/stability.csv',axis='total',value='all'),
           'triples dev8_excursion_1 dev9_excursion_1 dev8_excursion_3 dev9_excursion_3 dev8_excursion_5 dev9_excursion_5',
           (2350058,16493,16486,3153,3153,973,973))
    counts(select('bank/low-summary.csv',id='all',guide='upper',delay_hops='0',windows='100/160'),
           'edits closer farther',(43,28,15))
    assert len(rows('bank/changed.csv'))==sum(int(x['changes']) for x in rings)==48
    assert sum(int(x['hops']) for x in rings)==2416
    counts(select('bank/muted-summary.csv',axis='all',value='all'),'streams changed',(864,0))
    receipt=json.loads((report/'bank/coverage.json').read_text())
    for v,root in [('dev9',report),('dev8',baseline)]:
        assert receipt[v+'_core']==(root/'build/native.sha256').read_text().split()[0]
        hashes={x[1]:x[0] for x in (line.split('  ./') for line in (root/('build/'+v+'.sha256')).read_text().splitlines())}
        assert receipt[v+'_settling']==hashes['app/src/main/cpp/mono/settling.cpp']
    counts(receipt,'dev9_native_total dev9_auxiliary_total ocarina_total muted_total',(69390,24693,324,864))
    assert receipt['dev9_first_pass']+receipt['dev9_deferred']==69390
    assert receipt.get('deferred_mismatches',0)==0
    print('Native bank, register, onset, strobe and auxiliary comparisons verified.')


def settling():
    p=rows('response/primary.csv')
    assert len(p)==1440 and len({r['id'] for r in p})==96
    from collections import Counter
    assert list(Counter(r['family'] for r in p).values())==[180]*8
    assert all(r['dev8_arrival_ms']==r['dev9_arrival_ms']==r['dev7_arrival_ms'] for r in p)
    for tag,departures,over1,hold,tail in [('dev7',94,42,242,742),('dev8',91,39,244,750),('dev9',88,36,244,750)]:
        expected=(856,811,departures,over1,5,hold,tail)
        keys='arrived eligible_after departed over1_run over5_run hold terminal3'
        grp=select('response/primary-summary.csv',build=tag,family='All')
        counts(grp,keys,expected)
        assert abs(float(grp['arrival_median_ms'])-266.66355)<.001
        assert tuple(sum(int(r[tag+'_'+k]) for r in p) for k in keys.split())==expected
        if tag!='dev7':
            counts(select('real/summary.csv',version=tag,guide='fixed',family='Recorded'),keys,expected)
            counts(select('real/persistence.csv',version=tag,cohort='all'),'priority final hold',(23,750,244))
    ledger=rows('real/departure-ledger.csv')
    assert Counter(r['status'] for r in ledger)==dict(avoided=3,persistent=88)
    assert {r['id']for r in ledger if r['status']=='avoided'}=={'orch_contrabasssusnv_030_v3_a6e1d3'}
    assert len(rows('real/fixed-time.csv'))==811
    assert len(rows('real/remaining.csv'))==88
    counts(select('real/remaining-summary.csv',group='all'),'n sources movements inside outside mixed unavailable',(88,27,47,10,17,43,18))
    assert all(int(r['dev8_departed'])-int(r['dev9_departed'])==3 and r['departed_increased']=='0' for r in rows('real/endpoints.csv'))
    controls=rows('baseline/paths.csv')
    assert len(controls)==91 and all(r['before_dep']=='1' for r in controls)
    assert sum(r['postflag']=='True' for r in controls)==12
    assert len(rows('baseline/observer.csv.gz'))==6483
    raw=rows('real/streams.csv')
    assert len(raw)==2772 and sum(r['dev8']!=r['dev9'] for r in raw)==3
    assert sum(int(r['pitch']) for r in raw)==6
    assert all(int(r[k])==0 for r in raw for k in ('detection','target','phase'))
    assert all(float(r[k])<0 for r in rows('real/frames.csv') for k in ('delta_fixed','delta_spectrum'))
    x=rows('real/reset.csv')
    assert len(x)==77 and sum(int(r['frames']) for r in x)==5162
    assert all(r['clean']==r['replay'] for r in x)
    a=rows('response/alignment.csv')
    assert len(a)==378 and sum(r['dev8']!=r['dev9'] for r in a)==3
    assert all(r['dev8_arrival_ms']==r['dev9_arrival_ms'] for r in a)
    print('All paired arrivals, residual cases, callback alignment and reset checks verified.')


def focus():
    for v,total,high,low in [('dev6',24,10,14),('dev8',54,30,24),('dev9',26,10,16)]:
        counts(select('bank/ocarina-summary.csv',axis='all',value='all',version=v),
               'trials triples excursion_1 excursion_3 missing',(324,2988,total,0,0))
        for sr,val in [('48000',high),('44100',low)]:
            counts(select('bank/ocarina-summary.csv',axis='rate',value=sr,version=v),'excursion_1',[val])
    x=rows('bank/ocarina-frames.csv.gz')
    assert len(x)==2988
    for v,n in [('dev6',24),('dev8',54),('dev9',26)]:
        assert sum(float(r[v+'_excursion'])>1 for r in x)==n
    affected=rows('bank/ocarina-flagged.csv')
    assert len(affected)==7 and all(float(r['dev9_excursion'])<=1<float(r['dev8_excursion']) for r in affected)
    reeds=rows('focus/reeds.csv')
    assert len(reeds)==729
    key=lambda r:(r['id'],r['mode'],r['pad'])
    v7,v8,v9=[{key(r):r for r in reeds if r['build']==v}for v in ('dev7','dev8','dev9')]
    assert len(v9)==243 and v7.keys()==v8.keys()==v9.keys()
    earlier=[]
    for k,r in v9.items():
        assert r['pcm']==v8[k]['pcm']==v7[k]['pcm']
        for m in ('first_ms','back_ms'):
            assert r[m]==v7[k][m]
        assert r['back_ms']==v8[k]['back_ms'] and int(r['late'])==0
        change=float(v8[k]['first_ms'])-float(r['first_ms'])
        if change:
            assert v8[k]['late']=='1' and abs(change-23.80952)<.001
            earlier.append(k)
    assert len(earlier)==10 and {k[0] for k in earlier}=={'ext_chromaticharmonica_084_198e6c53'}
    extra=rows('response/other-reeds.csv')
    assert len(extra)==378 and sum(int(r['changed']) for r in extra)==1
    print('Independent ocarina excursion counts and paired harmonica crossings agree.')


def controls():
    for n,path in [(81,'controls/field.csv'),(2688,'offgrid/paired.csv')]:
        items=rows(path)
        assert len(items)==n and all(r['dev8']==r['dev9'] for r in items)
    assert sum(int(r['hops']) for r in rows('controls/field.csv'))==405906
    assert sum(int(r['met']) for r in rows('controls/field-protections.csv'))==51
    assert [int(r['rows_changed'])for r in rows('controls/control-audit.csv')]==[14,0,0,0,0]
    for f,n,worse in [('synthetic-edits',14,0),('bass-frames',82,0),('weak-edits',70,3)]:
        events=rows(f'controls/{f}.csv')
        assert len(events)==n and sum(float(r['delta_abs'])>0 for r in events)==worse
    for f,n in [('bass',216),('weak',360),('swells',144)]:
        events=rows(f'controls/{f}.csv')
        assert len(events)==n
        for r in events:
            if f=='swells':assert int(r['changed'])==0
            for k in r:
                if 'dev8_' in k and not (k.endswith(('_abs','_abs_c')) or (f=='weak' and k.endswith('_over1'))):
                    assert r[k]==r[k.replace('dev8','dev9')],(k,r)
    for f in ('mixtures','sweep-pairs'):
        assert all(r['changed']=='0' for r in rows(f'controls/{f}.csv'))
    print('Field, detuned input, weak fundamental, companion and partial controls verified.')


def generalization():
    coverage=rows('transfer/coverage.csv')
    assert sum(int(r['streams']) for r in coverage)==12456
    assert all(r['streams']==r['matched'] for r in coverage)
    assert sum(int(r['verified_clips']) for r in rows('build/catalog-counts.csv'))==3247
    print('Transfer replay coverage and source hashes verified.')


if __name__=='__main__':
    import subprocess
    core()
    settling()
    focus()
    controls()
    generalization()
    subprocess.run([sys.executable,here/'safety/verify.py',report/'safety'],check=True)
    detection()
    legacy()
    subprocess.run(['node',here/'check_viewer.cjs',report/'index.html'],check=True)
    print('All report integrity checks passed.')
