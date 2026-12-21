"""Check the archived v0.0.15 range tables without the original audio."""
import csv
import hashlib
import json
import statistics
from pathlib import Path
import sys
from collections import defaultdict, Counter

DEV = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(DEV / 'tests/release10/regression'))
from storage import verify

OUT = Path(sys.argv[1]) if len(sys.argv)>1 else DEV / 'validation/v015/range'


def table(name):
    with (OUT/name).open(newline='') as f:
        return list(csv.DictReader(f))


def metadata(name):
    return json.loads((OUT/name).read_text())


def verify_neighbors():
    groups = defaultdict(list)
    digests = metadata('binary-digests.json')
    for tag in ['v014', 'v015']:
        info = metadata('neighbors/'+tag+'.json')
        assert info['script'] == hashlib.sha256(Path(__file__).with_name('neighbors.py').read_bytes()).hexdigest()
        assert info['core'] == digests[tag]['core.a']
        assert info['sequences'] == 60 and info['transitions'] == 1062
        records = table('neighbors/'+tag+'.csv')
        assert len(records) == 1062
        assert len(set(r['pcm_sha256'] for r in records)) == 60
        assert len(set(r['id'] for r in records)) == 69
        for r in records:
            track = r['track']
            assert 8 <= len(track) <= 9
            assert int(r['acquired']) == int('+++' in track) == bool(r['stable_ms'])
            assert all(c in '+P-DUX' for c in track)
            assert int(r['correct']) + int(r['blank']) + int(r['prior']) + int(r['other']) == len(track)
            assert abs(float(r['stop']) - float(r['attack']) - .21*float(r['rate'])) < 1e-6
            groups[tag,r['mode']].append(r)
    frames = {(r['mode'],r['before'],r['after']):int(r['frames'])
              for r in table('neighbors/frame-pairs.csv')}
    audited = Counter()
    records = [r for r in table('neighbors/summary.csv') if r['group']=='all']
    times = {r['mode']:r for r in table('neighbors/paired-timing.csv')}
    assert len(records) == len(times) == 3
    for r in records:
        a,b=(groups[tag,r['mode']] for tag in ['v014','v015'])
        assert len(a)==len(b)==int(r['n'])==354
        assert all(all(x[k]==y[k] for k in ('id','attack','mode','pcm_sha256','guide_hz','prior_hz'))
                   for x,y in zip(a,b,strict=True))
        for tag, data in [('014',a),('015',b)]:
            for col in ('acquired','correct','prior','blank','other','sustained_other','sustained_octave'):
                assert int(r[col+'_'+tag]) == sum(int(row[col]) for row in data)
        for old,new in zip(a,b,strict=True):
            audited.update((r['mode'],i,j) for i,j in zip(old['track'],new['track'],strict=True))
        time = times[r['mode']]
        common = [(float(x['stable_ms']),float(y['stable_ms'])) for x,y in zip(a,b,strict=True)
                  if x['stable_ms'] and y['stable_ms']]
        assert len(common)==int(time['common'])==int(r['common'])
        for idx,tag in enumerate(('014','015')):
            median = round(statistics.median(pair[idx] for pair in common),4)
            assert median==float(time['p50_ms_'+tag])
        assert sum(l<e for e,l in common)==int(r['earlier'])==int(time['earlier'])
        assert sum(l>e for e,l in common)==int(r['later'])==int(time['later'])
        print('Neighbors',r['mode'],r['acquired_014'],r['acquired_015'])
    assert frames==dict(audited)
    print('Verified',sum(frames.values()),'paired note-transition frames')


def verify_descending():
    summary = table('descending/summary.csv')[0]
    assert summary['group'] == 'all' and int(summary['n']) == 108
    left, right = [table('descending/v'+tag+'.csv') for tag in ['014','015']]
    assert len(left) == len(right) == 108
    for a,b in zip(left, right, strict=True):
        assert all(a[k]==b[k] for k in ('mode','pcm','turn','root','recipe','rate','gap_c'))
    for tag, values in [('014',left),('015',right)]:
        info = metadata('descending/v'+tag+'.json')
        assert info['core'] == metadata('binary-digests.json')['v'+tag]['core.a']
        assert info['script'] == hashlib.sha256(Path(__file__).with_name('descending.py').read_bytes()).hexdigest()
        assert sum('+++' in r['track'] for r in values) == int(summary['acquired_'+tag])
    print('Descending',summary['acquired_014'],summary['acquired_015'])


def verify_tables():
    refs = {'native':('screened',3191), 'probes':('raw',5252), 'controlled':('raw',510)}
    checks = metadata('range/integrity.json')
    assert checks['clips'] == 3247 and checks['screened'] == 3191
    assert sum(checks[p]['trials'] for p in refs) == 18018
    assert sum(checks[p]['frames'] for p in refs) == 378268
    for panel, (label,n) in refs.items():
        sel = [r for r in table(panel+'-summary.csv') if r['group']==label]
        assert {r['mode'] for r in sel}=={'standard','strong'}
        for r in sel:
            assert int(r['n']) == n
            for flag in ('stable','clean','octave','any_wrong','no_output','oct3'):
                assert int(r[flag+'_015'])-int(r[flag+'_014'])==int(r[flag+'_added'])-int(r[flag+'_removed'])
            for tag in ['014','015']:
                assert int(r['frames_'+tag]) == sum(int(r[c+'_'+tag]) for c in ['missing','wrong','correct'])
            print(panel,r['mode'],r['stable_014'],r['stable_015'])
    assert sum(int(x['trials']) for x in table('pro-mic/summary.csv')) == 948
    assert metadata('real/run.json')['trials'] == 5256
    assert metadata('real/run.json')['driver_binary_sha256'] == metadata('binary-digests.json')['v015']['play']
    legacy=metadata('real/isolated-replay.json')
    assert legacy['v014'].keys() == legacy['v015'].keys()
    for group in legacy.values():
        for report in group.values():
            assert report['trials.csv']['all_fields_match'] and report['frames.csv.gz']['all_fields_match']
    changes=metadata('changed-input-replay.json')
    for item in changes.values():
        for label in ('v014','v015'):
            assert item[label]['all_fields_match'] and item[label]['trials']==item['cases']*2
    assert sum(int(x['frames']) for x in table('real/windows.csv')) == 212520
    assert metadata('edges/run.json')['trials'] == 2864
    assert metadata('edges/run.json')['builds']['v015']['archive'] == metadata('binary-digests.json')['v015']['core.a']
    poly = metadata('poly/summary.json')
    assert poly['poly_rows_before'] == poly['poly_rows_after'] == 232
    assert poly['passed'] and not poly['different_rows']
    assert poly['v015']['archive_sha256'] == metadata('binary-digests.json')['v015']['core.a']
    strikes = table('strikes.csv')
    assert len(strikes)==108
    print('Strike tracks changed',sum(s['base_track']!=s['candidate_track'] for s in strikes))
    print('All panel identities checked.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    if OUT.resolve()==(DEV/'validation/v015/range').resolve():
        release=json.loads((OUT.parent/'metadata/host.json').read_text())
        measured=metadata('binary-digests.json')['v015']
        assert release['core_sha256']==measured['core.a']
        assert release['binary_sha256']==measured['jobs']
    if (OUT/'replay-files.json').exists():
        verify(OUT)
    verify_neighbors()
    verify_descending()
    verify_tables()
