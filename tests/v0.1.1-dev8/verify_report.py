"""Cross-check the published figures and source identity without audio or native binaries."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
dev = here.parents[1]
report = dev/'validation/v0.1.1-dev8'
baseline = dev/'validation/v0.1.1-dev7'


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
    assert json.loads((report/'build/primary-dev7.json').read_text())['core']==(baseline/'build/native.sha256').read_text().split()[0]
    assert json.loads((report/'build/offgrid.json').read_text())['core']==h
    assert {r['core'] for r in rows('build/field-driver.csv')}=={h}
    assert {r['trace']:r['sha256_18'] for r in rows('build/field-driver.csv')}=={r['trace']:r['dev8'] for r in rows('controls/field.csv')}
    assert (report/'safety/dev8-native.sha256').read_text().split()[0] == h
    for table in ('transfer/builds.csv', 'transfer/historical/builds.csv', 'transfer/crest-builds.csv',
                  'transfer/levels/builds.csv','transfer/recorders/builds.csv'):
        assert {r['core'] for r in rows(table) if r['version']=='dev8'} == {h}
    for section,key in [('plateau','build'),('sources','tag')]:
        assert {r['core'] for r in rows(f'transfer/{section}/builds.csv') if r[key]=='dev8'}=={h}
    content = (report/'build/dev8.sha256').read_text().splitlines()
    earlier = (baseline/'build/dev7.sha256').read_text().splitlines()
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



def tuning():
    primary = rows('response/primary.csv')
    assert len(primary) == 1440 and len({r['family'] for r in primary}) == 8
    assert len({r['id'] for r in primary}) == 96
    differences = [r for r in primary if r['dev7_departed'] != r['dev8_departed']]
    assert len(differences) == 3 and all(r['dev7_departed']=='1' for r in differences)
    assert len({r['id'] for r in differences}) == 1
    assert all(r['dev7_arrival_ms']==r['dev8_arrival_ms'] for r in primary)
    assert len(rows('baseline/observer.csv.gz'))==6673
    fields = 'arrived eligible_after departed over1_run over5_run hold terminal3'
    for ver,expected in [
        ('dev6',(856,811,102,50,5,242,742)), ('dev7',(856,811,94,42,5,242,742)),
        ('dev8',(856,811,91,39,5,244,750))]:
        row = select('response/primary-summary.csv',build=ver,family='All')
        counts(row,fields,expected)
        assert tuple(sum(int(r[ver+'_'+k]) for r in primary) for k in fields.split()) == expected
        if ver!='dev6':
            counts(select('real/summary.csv',version=ver,family='Recorded',guide='fixed'),fields,expected)
    stream = rows('real/streams.csv')
    assert len(stream)==2772 and all(r[k]=='0' for r in stream for k in ('target','detection','phase'))
    assert len(rows('real/departure-ledger.csv'))==94
    for run,expected in enumerate([(811,147,147),(811,94,91),(805,77,77),(787,67,67)],2):
        counts(select('real/sensitivity.csv',tolerance='strict',consecutive=str(run)), 'eligible dev7 dev8',expected)
    frames = rows('real/frames.csv')
    assert len(frames)==32 and all(float(r['delta_fixed'])<0 for r in frames)
    reset = rows('real/reset.csv')
    assert len(reset)==32 and all(r['clean']==r['replay'] for r in reset)
    times = rows('real/endpoints.csv')
    assert len(times)==12 and all(int(r['dev7_departed'])>int(r['dev8_departed']) for r in times)
    counts(select('real/endpoints.csv',end_ms='610'),'dev7_terminal3 dev8_terminal3',(741,741))
    print('Arrivals, departures, terminal windows, reset and validity verified.')


def response():
    for i,ver in enumerate(['dev6','dev7','dev8']):
        path = 'safety/focus/'+ver+'-groups.csv'
        harp=select(path,id='orch_harp_065_mf_db27eb',guide='control',cohort='nearby')
        counts(harp,'moving_n moving_over5',(462,[374,375,374][i]))
        all_harp=select(path,id=harp['id'],guide='control',cohort='all')
        counts(all_harp,'moving_n moving_over5',(1500,[1213,1214,1213][i]))
        sax=select(path,id='iop_sopsax_novib_pp_c5b5_077',guide='control',cohort='all')
        counts(sax,'early_n early_over5',(678,[614,556,556][i]))
    for group,target in [('original',(1755,1503,1511,1503)),('extra',(3513,3030,3052,3030))]:
        r=select('transfer/crest-summary.csv',id='plk_oca_081_009',group=group,path='vib')
        counts(r,'shared dev6_over5 dev7_over5 dev8_over5',target)
    counts(select('response/offset-summary.csv',panel='oca',mode='all'),
           'n dev6_over dev7_over dev8_over',(54,42,40,40))
    m=select('transfer/mirrored-summary.csv',group='All')
    counts(m,'n dev7_fixed_eligible_after dev8_fixed_eligible_after dev7_fixed_departed dev8_fixed_departed',
           (1440,818,818,178,178))
    coverage=rows('transfer/coverage.csv')
    assert tuple(sum(int(r[k]) for r in coverage) for k in ('streams','matched','changed'))==(10584,10561,23)
    counts(select('transfer/coverage.csv',panel='harp and ocarina sources'),'streams changed',(792,0))
    for metric,value in [('early_bad',10472),('early_pairs',15270),('arrival',1948)]:
        r=select('safety/reversals/summary.csv',by='all',value='all',metric=metric)
        counts(r,'n dev7 dev8',(4956,value,value))
    counts(select('safety/short/error-summary.csv', guide='fixed'),'n dev7_over5 dev8_over5',(19115,6995,6995))
    for field,target in [('hit3',400),('held',91),('later_loss',42)]:
        counts(select('safety/short/summary.csv',by='all',value='all',metric=field),
               'n dev7 dev8',(738,target,target))
    for build, expected in [('dev7',(81,224,1576)),('dev8-rc1',(81,290,1651)),('dev8',(81,224,1576))]:
        table=select('safety/diagnostic/harmonica-summary.csv',mode='all',guide='fixed',build=build)
        counts(table,'n first_over5 total_over5',expected)
    phase = rows('safety/diagnostic/harmonica-trials.csv')
    def take(v):
        return {(r['pad'],r['mode']):(r['pcm'],r['stream']) for r in phase if r['build']==v and r['guide']=='fixed'}
    assert len(take('dev8'))==81 and take('dev8')==take('dev7')
    for v in ('dev7','dev8'):
        q=select('transfer/recorders/summary.csv',instrument='All',guide='fixed',version=v)
        counts(q,'trials arrived eligible_after departed terminal3 hold',(510,360,340,85,248,58))
    levels=rows('transfer/levels/streams.csv')
    assert len(levels)==144 and all(r['dev7']==r['dev8'] for r in levels)
    assert len(rows('response/other-reeds.csv'))==378
    counts(select('response/other-reeds-summary.csv',path='turns'),
           'streams changed dev7_all_valid dev7_all_over5 dev8_all_over5',(252,1,8859,5139,5140))
    extra=rows('response/reed-phases-trials.csv')
    def delays(ver):
        return {(r['id'],r['mode'],r['pad']):float(r['midpoint_delay_ms'])
                for r in extra if r['guide']=='fixed' and r['build']==ver}
    a,b=delays('dev7'),delays('dev8')
    assert len(a)==len(b)==162 and sum(b[k]>a[k] for k in a)==10
    assert all(b[k]>=a[k] for k in a)
    print('Response, reversals, harmonica and transfer totals verified.')


def controls():
    for f,n in [('controls/field.csv',81),('offgrid/paired.csv',2688),('controls/bass.csv',216),('controls/swells.csv',144)]:
        data=rows(f)
        assert len(data)==n and all(r['dev7']==r['dev8'] for r in data)
    assert sum(int(r['hops']) for r in rows('controls/field.csv'))==405906
    assert sum(int(r['met']) for r in rows('controls/field-protections.csv'))==51
    assert all(r['rows_changed']=='0' for r in rows('controls/control-audit.csv'))
    counts(select('safety/beats/adjacent.csv',window='all',group='all'),'streams frames changed',(2640,207120,0))
    counts(select('safety/beats/minima.csv',half_ms='48'),'changed over1_dev7 over1_dev8 over5_dev7 over5_dev8',(0,835,835,162,162))

    for panel,group,total in [('beats','complete',2640),('expanded-full','all',1152),
                              ('reversals','complete',6354),('limit','all',992)]:
        record=select('safety/identity.csv',panel=panel,group=group)
        counts(record,'n changed',(total,0))
        assert record['dev7']==record['dev8']
    assert all(r['changed']=='0' and r['dev7']==r['dev8'] for r in rows('safety/extra-identity.csv'))
    print('Field, off-grid, strobe, beat and expiry comparisons agree.')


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
    assert all(r['ring_changed']=='0' and r['rings_dev7']==r['rings_dev8'] for r in rings)
    groups=rows('bank/instrument-pairs.csv')
    assert sum(r['axis']=='instrument' for r in groups)==71
    assert len(rows('bank/families.csv'))==8
    checks=rows('bank/control-hashes.csv')
    assert len(checks)==16 and all(r['exact']=='1' for r in checks)
    aux=rows('bank/controls.csv')
    assert sum({r['test']:int(r['trials']) for r in aux}.values())==24693
    assert all(r['changed_sequences']=='0' for r in aux)

    counts(select('bank/muted-summary.csv',axis='all',value='all'),
           'streams dev7_over1 dev8_over1',(864,209,203))
    assert sum(int(r['hops']) for r in rings)==1637 and len(rings)==23
    assert len(rows('bank/changed.csv'))==26
    raw=select('bank/stability.csv',axis='total',value='all')
    counts(raw,'triples dev6_excursion_1 dev7_excursion_1 dev8_excursion_1',(2350058,16487,16498,16493))
    for instrument,expected in [('Harp',(702,64,64,64)),('Ocarina',(288,33,40,40))]:
        counts(select('bank/stability.csv',axis='instrument',value=instrument),
               'starts dev6_excursion_1 dev7_excursion_1 dev8_excursion_1',expected)
    counts(select('bank/all-starts.csv',axis='total',value='All'),
           'ticks changed closer farther dev7_within_1 dev8_within_1',(493614,3,2,1,157796,157797))
    print('Detection, treble, muted trumpet and auxiliary results verified.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable Python assertions to run this check.')
    core()
    tuning()
    response()
    controls()
    legacy()
    detection()
