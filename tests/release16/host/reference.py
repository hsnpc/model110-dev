"""Check the v0.0.15 rerun against the frozen data in the previous release."""
from run import BASE, REF, rows, read, write_csv
from hashlib import sha256
import argparse, gzip, json
from pathlib import Path

def digest(path):
    return sha256(gzip.decompress(path.read_bytes()) if path.suffix=='.gz' else path.read_bytes()).hexdigest()

def verify(run, out):
    core = read(REF/'metadata/host.json')['core_sha256']
    assert read(run/'dynamics/run.json')['core_archive_sha256'] == core
    assert read(run/'ambient/builds.json')['v015']['core_sha256'] == core
    extra=[]
    for name in ['host/trials.csv','host/transitions.csv','host/limits.csv','live-reference.csv',
                 'host/frames.csv','dynamics/trials.csv','dynamics/summary.csv','dynamics/gaps.csv',
                 'dynamics/phase.csv','dynamics/recorded.csv','dynamics/recorded-frames.csv','dynamics/frames.csv.gz']:
        prior,current = BASE/name,run/name
        tab = rows(prior)
        assert tab==rows(current),name
        extra.append(dict(table=name,rows=len(tab),archived_sha256=digest(prior),replayed_sha256=digest(current)))
    old_rates = rows(REF/'host/low-rates.csv')
    new_rates = rows(run/'low-rates.csv')
    assert len(old_rates)==len(new_rates)==96
    for a,b in zip(old_rates,new_rates):
        assert a['v015_sha256']==b['v015_sha256']==b['v016_sha256']
        assert a['v015_over']==b['v015_over']==b['v016_over']
    ambient = [r for r in rows(REF/'ambient/trials.csv') if r['version']=='v015']
    rerun = [r for r in rows(run/'ambient/trials.csv') if r['version']=='v015']
    assert len(ambient)==len(rerun)==116
    assert ambient==rerun
    assert read(run/'ambient/builds.json')['v016']['core_sha256']==core
    baseline = read(BASE/'host/suites/results.json')
    result = read(run/'host/suites/results.json')
    assert result['suites_total']==baseline['suites_total']==20
    assert result['core_lib_sha256']==baseline['core_lib_sha256']==core
    assert result['jni_portable']['passed']
    assert result['optional_fixture_checks_skipped']==19
    tab=[]
    for original,replay in zip(baseline['suites'],result['suites']):
        name=original['suite']
        assert replay['suite']==name
        a=[s for s in original['lines'] if '48 kHz Single-Core CPU Occupancy' not in s]
        b=[s for s in replay['lines'] if '48 kHz Single-Core CPU Occupancy' not in s]
        n=sum(x!=y for x,y in zip(a,b))+abs(len(a)-len(b))
        failures=[s for s in b if s.startswith('[FAIL]')]
        assert not failures,failures
        tab.append(dict(suite=name,passed=replay['active_checks_passed'],skipped=replay['optional_fixture_checks_skipped'],
                        failed=replay['checks_failed'],lines_changed_excluding_benchmark_line=n))
    rates=next(s for test in result['suites'] for s in test['lines'] if '48 kHz Single-Core CPU Occupancy' in s)
    out.mkdir(exist_ok=True,parents=True)
    write_csv(out/'tables.csv',extra)
    write_csv(out/'gemini.csv',tab)
    info=dict(core_sha256=core,ambient_equal_traces=len(rerun),low_rate_equal_traces=len(new_rates),
              active_checks_passed=result['active_checks_passed'],checks_failed=result['checks_failed'],
              skipped=result['optional_fixture_checks_skipped'],benchmark=rates)
    (out/'reference.json').write_text(json.dumps(info,indent=2)+'\n')
    print(json.dumps(info))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    a=parser.parse_args()
    verify(a.run,a.out)
