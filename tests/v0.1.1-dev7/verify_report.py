"""Cross-check the published figures and source identity without audio or native binaries."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
dev = here.parents[1]
report = dev/'validation/v0.1.1-dev7'
baseline = dev/'validation/v0.1.1-dev6'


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
    assert (report/'safety/dev7-native.sha256').read_text().split()[0] == h
    for table in ('transfer/builds.csv', 'transfer/historical/builds.csv'):
        assert {r['core'] for r in rows(table) if r['version']=='dev7'} == {h}
    content = (report/'build/dev7.sha256').read_text().splitlines()
    earlier = (baseline/'build/dev6.sha256').read_text().splitlines()
    assert len(content)==len(earlier)==95
    assert sum(a!=b for a,b in zip(content,earlier))==4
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
    assert sum(int(r['dev6_departed'])>int(r['dev7_departed']) for r in primary)==8
    assert all(r['dev6_departed']>=r['dev7_departed'] for r in primary)
    assert all(r['dev6_arrival_ms']==r['dev7_arrival_ms'] and r['dev6_terminal3']==r['dev7_terminal3'] for r in primary)
    for i,ver in enumerate(('dev5','dev6','dev7')):
        row = select('response/primary-summary.csv',build=ver,family='All')
        fields = 'arrived eligible_after departed over1_run over5_run hold terminal3'
        expected = [(856,811,107,55,8,237,739),(856,811,102,50,5,242,742),(856,811,94,42,5,242,742)][i]
        counts(row,fields,expected)
        assert tuple(sum(int(r[ver+'_'+k]) for r in primary) for k in fields.split()) == expected
        if ver!='dev5':
            counts(select('real/summary.csv',version=ver,family='Recorded',guide='fixed'),fields,expected)
    assert len(rows('real/streams.csv'))==2772
    assert all(sum(int(r[k]) for r in rows('real/streams.csv'))==0 for k in ('target','detection','phase'))
    assert len(rows('real/departure-ledger.csv'))==102
    for n,expected in enumerate([(811,150,147),(811,102,94),(805,77,77),(787,67,67)],2):
        counts(select('real/sensitivity.csv',tolerance='strict',consecutive=str(n)), 'eligible dev6 dev7',expected)
    changes=rows('real/frames.csv')
    assert len(changes)==11 and len({r['id'] for r in changes})==2
    assert len(rows('real/tail-checks.csv'))==11
    synthetic=rows('real/continuations.csv')
    assert len(synthetic)==75 and all(r['dev6']==r['dev7'] for r in synthetic)
    print('Primary measurements, persistence and follow-up agree.')


def response():
    keys='dev5 dev6 dev7'
    for metric,expected in [('early_bad',(10472,10473,10472)),('early_pairs',(15270,)*3),
                            ('arrival',(1947,1948,1948)),('hold5',(1706,)*3),('all_legs',(698,700,700))]:
        r=select('safety/reversals/dev5-dev6-dev7.csv',by='all',value='all',metric=metric)
        assert int(r['trials'])==4956
        counts(r,keys,expected)
    counts(select('response/offset-summary.csv',panel='sax',mode='all'),
           'n dev5_over dev6_over dev7_over',(228,184,205,184))
    counts(select('response/offset-summary.csv',panel='oca',mode='all'),
           'n dev5_over dev6_over dev7_over',(54,44,42,40))
    x=rows('response/alignment.csv')
    assert len(x)==270 and tuple(sum(int(r[k]) for r in x) for k in ('dev6_departed','dev7_departed'))==(82,74)
    m=select('transfer/mirrored-summary.csv',group='All')
    counts(m,'n dev6_fixed_eligible_after dev7_fixed_eligible_after dev6_fixed_departed dev7_fixed_departed',(1440,818,818,178,178))
    t=rows('transfer/streams.csv.gz')
    assert len(t)==3072 and all(r['raw6']==r['raw7'] for r in t)
    counts(select('transfer/crest-summary.csv',id='plk_oca_081_009',path='vib'),
           'shared dev6_over5 dev7_over5',(1755,1503,1511))
    assert len(rows('safety/reversals/nearby-frames.csv'))==2
    print('Reversal, holdout and shifted timing checks agree.')


def controls():
    for f,n in [('controls/field.csv',81),('offgrid/paired.csv',2688),('controls/bass.csv',216),('controls/swells.csv',144)]:
        data=rows(f)
        assert len(data)==n and all(r['dev6']==r['dev7'] for r in data)
    assert sum(int(r['hops']) for r in rows('controls/field.csv'))==405906
    assert sum(int(r['met']) for r in rows('controls/field-protections.csv'))==51
    assert all(r['rows_changed']=='0' for r in rows('controls/control-audit.csv'))
    counts(select('safety/beats/adjacent.csv',window='all',group='all'),'streams frames changed',(2640,207120,0))
    counts(select('safety/beats/minima.csv',half_ms='48'),'changed over1_dev6 over1_dev7 over5_dev6 over5_dev7',(0,835,835,162,162))
    identity={r['panel']:r['ordered_sha256'] for r in rows('safety/identity.csv')}
    assert identity['beats']==identity['beats-dev7']
    assert identity['expanded-dev6']==identity['expanded-dev7']
    counts(select('safety/summary.csv',panel='expanded-full',group='all',metric='missing'),
           'trials changed_streams',(1152,0))
    print('Field and off-grid hashes, mixtures and minima agree.')



def short_and_sustained():
    q = select('safety/short/error-summary.csv', guide='fixed')
    counts(q,'n dev6_over5 dev7_over5',(19115,7001,6995))
    for field, target in [('hit3',400),('held',91),('later_loss',42)]:
        counts(select('safety/short/summary.csv',by='all',value='all',metric=field),
               'n dev6 dev7',(738,target,target))
    long = rows('safety/long-note.csv')
    assert len(long)==112 and all(r['stream_dev6']==r['stream_dev7'] for r in long)
    plateau = rows('transfer/plateau/streams.csv')
    assert len(plateau)==48 and all(r['dev6']==r['dev7'] for r in plateau)
    print('Short-turn, long-note and plateau totals agree.')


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
    groups=rows('bank/instrument-pairs.csv')
    assert sum(r['axis']=='instrument' for r in groups)==71
    assert len(rows('bank/families.csv'))==8
    rings=rows('bank/rings.csv')
    assert len(rings)==20 and all(r['ring_changed']=='0' for r in rings)
    assert sum(int(r['hops']) for r in rings)==1421
    assert len(rows('bank/changed.csv'))==27
    checks=rows('bank/control-hashes.csv')
    assert len(checks)==16 and all(r['exact']=='1' for r in checks)
    aux=rows('bank/controls.csv')
    assert sum({r['test']:int(r['trials']) for r in aux}.values())==24693
    assert all(r['changed_sequences']=='0' for r in aux)
    counts(select('bank/all-starts.csv',axis='total',value='All'),
           'ticks changed closer farther dev6_within_1 dev7_within_1',(493614,7,7,0,157793,157796))
    print('Detection and treble totals agree.')


def legacy():
    summary = json.loads((report/'build/results.json').read_text())
    assert summary['core_lib_sha256']==(report/'build/native.sha256').read_text().split()[0]
    counts(summary,'suites_total suites_passed active_checks_passed checks_failed optional_fixture_checks_skipped',
           (20,20,250,0,19))
    missing=rows('build/optional-inputs.csv')
    assert len(missing)==13 and sum(int(x['skipped_checks']) for x in missing)==19
    print('Portable suite counts and optional inputs agree.')


if __name__=='__main__':
    core()
    tuning()
    response()
    controls()
    short_and_sustained()
    legacy()
    detection()
