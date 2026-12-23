"""Cross-check the published figures and source identity without audio or native binaries."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
dev = here.parents[1]
report = dev/'validation/v0.1.1-dev10'
baseline = dev/'validation/v0.1.1-dev9'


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
    assert json.loads((report/'build/primary-dev9.json').read_text())['core']==(baseline/'build/native.sha256').read_text().split()[0]
    assert json.loads((report/'build/offgrid.json').read_text())['core']==h
    assert {r['core'] for r in rows('build/field-driver.csv')}=={h}
    assert {r['trace']:r['sha256_18'] for r in rows('build/field-driver.csv')}=={r['trace']:r['dev10'] for r in rows('controls/field.csv')}
    for table in ('transfer/builds.csv', 'transfer/historical/builds.csv', 'transfer/crest-builds.csv',
                  'transfer/levels/builds.csv','transfer/recorders/builds.csv'):
        assert {r['core'] for r in rows(table) if r['version']=='dev10'} == {h}
    for section,key in [('plateau','build'),('sources','tag'),('relative','build')]:
        assert {r['core'] for r in rows(f'transfer/{section}/builds.csv') if r[key]=='dev10'}=={h}
    content = (report/'build/dev10.sha256').read_text().splitlines()
    earlier = (baseline/'build/dev9.sha256').read_text().splitlines()
    assert len(content)==len(earlier)==95
    assert sum(a!=b for a,b in zip(content,earlier))==5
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


def total(group,field):
    return sum(int(r[field]) for r in group)

def score():
    all_rows=rows('real/cases.csv')
    recorded=[r for r in all_rows if r['guide']=='fixed' and r['family']!='Generated']
    key=lambda r:(r['id'],r['mode'],r['path'])
    base,current=({key(r):r for r in recorded if r['version']==v}for v in ['dev9','dev10'])
    assert len(all_rows)==10800 and len(base)==len(current)==1440 and base.keys()==current.keys()
    assert all(base[k]['arrival_ms']==current[k]['arrival_ms'] for k in base)
    assert len({r['id'] for r in recorded})==96 and len({r['family'] for r in recorded})==8
    for v,exp in [('dev9',[856,811,88,36,5,750,244,25504]),('dev10',[856,811,84,32,5,753,247,25504])]:
        fields='arrived eligible_after departed over1_run over5_run terminal3 hold valid'
        tests=[r for r in recorded if r['version']==v]
        assert [total(tests,f) for f in fields.split()]==exp
        counts(select('real/summary.csv',version=v,family='Recorded',guide='fixed'),fields,exp)
        counts(select('real/summary.csv',version=v,family='Generated',guide='fixed'),'n arrived departed',(540,531,1))
        t=select('response/primary-summary.csv',build=v,family='All')
        assert '266.66355' in t.values()
    assert len(rows('real/endpoints.csv'))==12
    assert all(int(r['dev9_departed'])-int(r['dev10_departed'])==4 and r['departed_increased']=='0' for r in rows('real/endpoints.csv'))
    assert all(r['added']=='0' for r in rows('real/sensitivity.csv'))
    assert sum(int(base[k]['departed'])<int(current[k]['departed']) for k in base)==0
    ledger=rows('real/departure-ledger.csv')
    assert len(ledger)==88 and sum(x['status']=='avoided' for x in ledger)==4
    assert len({x['id']for x in ledger if x['status']=='avoided'})==2
    remaining=rows('real/remaining.csv')
    assert len(remaining)==84 and len({r['id'] for r in remaining})==25
    assert sum(r['ending']=='persistent' for r in remaining)==36
    assert sum(r['severity']=='over5' for r in remaining)==5
    counts(select('real/remaining-summary.csv',group='all'),'n sources movements inside outside mixed unavailable',[84,25,45,10,13,43,18])
    assert sum(r['status']=='new' for r in ledger)==0
    assert len(rows('real/fixed-time.csv'))==811
    captures=rows('real/streams.csv')
    assert len(captures)==2772 and sum(r['dev9']!=r['dev10'] for r in captures)==5
    assert [total(captures,f) for f in ('pitch','detection','target','phase')]==[56,0,0,0]
    old,new=rows('build/panel-dev9.csv.gz'),rows('build/panel-inputs.csv.gz')
    assert len(old)==len(new)==2772
    lookup={key(r):r for r in captures}
    for a,b in zip(old,new,strict=True):
        assert a.keys()==b.keys()
        assert all(a[k]==b[k] for k in a if k!='stream_sha256')
        assert a['stream_sha256']==lookup[key(a)]['dev9'] and b['stream_sha256']==lookup[key(b)]['dev10']
    obs1,obs2=rows('baseline/observer.csv.gz'),rows('real/observer.csv.gz')
    assert len(obs1)==len(obs2)==5128
    assert sum(a['public']!=b['public'] for a,b in zip(obs1,obs2))==52
    assert all(all(a[k]==b[k] for k in a if k!='public') for a,b in zip(obs1,obs2))
    assert len(rows('real/stage-cases.csv'))==120
    counts(select('real/stage-summary.csv',version='dev9',stage='pre',group='departure'),'n arrived_then_lost',[88,88])
    f=rows('real/frames.csv')
    assert len(f)==56 and all(float(r['delta_fixed'])<0 for r in f)
    assert sum(float(r['delta_spectrum'])<0 for r in f if r['delta_spectrum'])==47
    assert sum(r['delta_spectrum']=='' for r in f)==3
    assert len(rows('real/acoustic.csv'))==336
    seen=rows('real/reset.csv')
    assert len(seen)==20 and total(seen,'frames')==1280
    assert all(r['clean']==r['replay']for r in seen)
    print('Verified 1440 recorded movements, 540 generated controls, 2772 streams, 5128 observer callbacks and 84 residual departures.')

def reactions():
    a,b=rows('baseline/offsets.csv'),rows('real/offsets.csv')
    assert len(a)==len(b)==324
    assert all(x['pcm']==y['pcm']for x,y in zip(a,b))
    assert sum(x['stream']!=y['stream'] for x,y in zip(a,b))==14
    assert all(x['paired_departed']>=y['paired_departed']for x,y in zip(a,b))
    for trial,exp in [(a,[204,193,99,83,17,108]),(b,[207,196,92,76,17,111])]:
        assert [total(trial,'paired_'+f)for f in 'arrived eligible_after departed over1_run over5_run terminal3'.split()]==exp
    for name in ['alignment','other-reeds']:
        records=rows('response/'+name+'.csv')
        assert len(records)==378 and all(r['dev9']==r['dev10'] for r in records)
    reeds=rows('focus/reeds.csv')
    group=lambda v:{(r['id'],r['mode'],r['pad']):r for r in reeds if r['build']==v}
    x,y,z=map(group,('dev7','dev9','dev10'))
    assert len(x)==len(y)==len(z)==243 and x.keys()==y.keys()==z.keys()
    assert all(y[k]['stream']==z[k]['stream'] and x[k]['first_ms']==z[k]['first_ms'] for k in x)
    assert len(rows('response/second.csv'))==135 and len(rows('response/second-audio.csv'))==2808
    assert sum(total(rows('response/second-summary.csv'),q) for q in ['later','earlier','own_later','own_earlier'])==0
    ext=rows('response/extensions.csv')
    assert len(ext)==15 and total(ext,'target_change')==0 and total(ext,'after_end')==3
    assert len(rows('response/paired-inputs.csv'))==432 and len(rows('response/paired-turns.csv'))==432
    print('Verified start offsets, second-turn tests, continuations, harmonic comparisons and early timing.')

def controls():
    for n,path in [(81,'controls/field.csv'),(2688,'offgrid/paired.csv'),(216,'controls/bass.csv'),
                   (360,'controls/weak.csv'),(144,'controls/swells.csv')]:
        items=rows(path)
        assert len(items)==n and all(r['dev9']==r['dev10']for r in items)
    assert total(rows('controls/field.csv'),'hops')==405906
    assert total(rows('controls/field-protections.csv'),'met')==51
    assert [int(r['rows_changed']) for r in rows('controls/control-audit.csv')]==[0]*5
    for f in ['mixtures','sweep-pairs','swells-extended']:
        assert all(r['changed']=='0' for r in rows(f'controls/{f}.csv'))
    print('Verified field recordings, detuned recordings, low tones, stationary mixtures, harmonic swells and motion controls.')

def transfer():
    coverage=rows('transfer/coverage.csv')
    assert total(coverage,'streams')==14472 and all(r['streams']==r['matched'] and r['changed']=='0' for r in coverage)
    clips=rows('build/catalog-counts.csv')
    assert total(clips,'verified_clips')==3247 and len({r['instrument'] for r in clips})==71
    plan=rows('transfer/relative/plan.csv')
    assert len(plan)==len({r['upstream'] for r in plan})==96
    assert not {r['upstream'] for r in plan}&{r['upstream'] for r in rows('build/roster.csv')}
    ramps=rows('transfer/relative/streams.csv.gz')
    assert len(ramps)==2016 and all(r['dev9']==r['dev10']for r in ramps)
    print('Verified transfer and independent signed-ramp tests.')

def safety():
    import subprocess
    h=(report/'build/native.sha256').read_text().split()[0]
    assert (report/'safety/dev10-native.sha256').read_text().split()[0]==h
    counts(select('safety/identity.csv',panel='beats',group='complete'),'n changed',(2640,0))
    counts(select('safety/identity.csv',panel='expanded-full',group='all'),'n changed',(1152,1))
    assert len(rows('safety/expanded-events.csv'))==1
    runs=rows('build/sanitized-paths.csv')
    assert len(runs)==30 and total(runs,'frames')==1920
    assert all(r['dev9']==r['sanitized10']for r in runs if r['route'] in ['pickup','preset','locked'])
    post=rows('transfer/reflected-offsets/streams.csv.gz')
    assert len(post)==648 and all(r['dev9']==r['dev10']for r in post)
    cases=rows('response/paired-summary.csv')
    assert len(cases)==8 and all(r['scheduled']==r['shared'] for r in cases)
    for size,above,step in [('2',15,(4,4)),('5.0',18,(125,140))]:
        r=select('response/paired-summary.csv',id='plk_acc_064_009',interval='late',size=size)
        counts(r,'n worse dev9_over5 dev10_over5',(54,above,*step))
    counts(select('real/offset-summary.csv',axis='roster',value='additional',guide='paired'),
           'n dev9_departed dev10_departed',(288,76,73))
    assert sum(float(r['dev10_max_exit']or 0)>5 for r in rows('response/extensions.csv'))==8
    subprocess.run([sys.executable,here/'safety/verify.py',report/'safety'],check=True)
    print('Beat, repeat-turn and continuity diagnostics checked.')

def detection():
    evidence=json.loads((report/'bank/coverage.json').read_text())
    assert evidence['dev10_core']==(report/'build/native.sha256').read_text().split()[0]
    counts(evidence,'full_stream_callbacks dev10_auxiliary_total low_register_subset',(4841472,24693,11520))
    assert len(rows('bank/paired-hashes.csv'))==9 and all(r['exact']=='1'for r in rows('bank/paired-hashes.csv'))
    for root in (baseline,report):
        bank=rows('bank/summary.csv',root)
        rec=next(r for r in bank if r['panel']=='all' and r['axis']=='total')
        counts(rec,'clips upstream trials frames lock empty bad_run oct_run',(3247,2577,69390,3416735,60126,5880,4906,2116))
        high=[r for r in bank if r['panel']=='all' and r['axis']=='band' and r['value'] in ('C6-B6','C7-C8')]
        assert len(high)==2
        assert [total(high,k) for k in ('trials','lock','empty','bad_run','oct_run')]==[10944,9090,1427,558,198]
    labels=select('bank/bank-pairs.csv',panel='all',axis='total',value='all')
    counts(labels,'runs changed_streams changed_labels changed_onsets new_blank new_wrong',(69390,0,0,0,0,0))
    counts(select("bank/stability.csv",axis="total",value="all"),"triples dev9_excursion_1 dev10_excursion_1 dev9_excursion_3 dev10_excursion_3",(2350058,16486,16486,3153,3153))
    assert sum(r['axis']=='instrument' for r in rows('bank/instrument-pairs.csv'))==71
    assert len(rows('bank/families.csv'))==8
    checks=rows('bank/control-hashes.csv')
    assert len(checks)==16 and all(r['exact']=='1' for r in checks)
    aux=rows('bank/controls.csv')
    assert sum({r['test']:int(r['trials']) for r in aux}.values())==24693
    assert all(r['changed_sequences']=='0'for r in aux)
    counts(select('bank/muted-summary.csv',axis='all',value='all'),'streams changed',(864,0))
    for v in ('dev9','dev10'):
        counts(select('bank/ocarina-summary.csv',axis='all',value='all',version=v),
               'trials triples excursion_1 excursion_3 missing',(324,2988,26,0,0))
    assert all(r['dev9_sha']==r['dev10_sha'] for r in rows('bank/ocarina-streams.csv'))
    print('Verified 69390 starts, 24693 auxiliary tests, C6-C8, ocarina and muted trumpet controls.')

def performance():
    x=json.loads((report/'build/parallel/results.json').read_text())
    counts(x,'suites_total suites_passed active_checks_passed checks_failed optional_fixture_checks_skipped',(20,19,249,1,19))
    assert 'failures: 0' in (report/'build/sidecar.log').read_text()
    for loc in ('','repeat/'):
        from statistics import median
        runs=rows('build/'+loc+'benchmark.csv')
        table=rows('build/'+loc+'timing.csv')
        assert len(table)==7 and len(runs)==84
        for row in table:
            for arm in ['dev9','dev10']:
                s=[r for r in runs if r['scene']==row['scene'] and r['build']==arm]
                assert len(s)==6 and len({r['checksum']for r in s})==1
                assert abs(float(row[arm+'_median_pct'])-median(float(r['thread_percent'])for r in s))<.00001
    print('Two matched CPU runs, original loaded comparison and isolated sidecar results checked.')

if __name__=='__main__':
    import subprocess
    core()
    score()
    reactions()
    controls()
    transfer()
    safety()
    detection()
    legacy()
    performance()
    subprocess.run(['node',here/'check_viewer.cjs',report/'index.html'],check=True)
    print('All report integrity checks passed.')
