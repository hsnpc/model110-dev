#!/usr/bin/env python3
"""Validate release file hashes, test coverage, run identities and trial keys."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

def rows(path):
    with path.open() as fh:
        return list(csv.DictReader(fh))

def load(path):
    return json.loads(path.read_text())

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def check(root,app):
    base=Path(__file__).resolve().parents[2]/'validation'
    cpp=app/'app/src/main/cpp'
    manifest={f[2:]:d for d,f in [line.split('  ',1) for line in (root/'app-files.sha256').read_text().splitlines()]}
    assert len(manifest)==71
    for path,expected in manifest.items():
        assert digest(app/path)==expected,path
    build=load(root/'build.json')
    core=build['core_sha256']
    host=load(root/'host/suites/results.json')
    assert host['core_lib_sha256']==core
    assert host['guarded_cutoff'] and host['suites_total']==20 and host['active_checks_passed']+host['checks_failed']==250
    assert host['optional_fixture_checks_skipped']==19
    for path,item in host['hygiene']['files'].items():
        assert digest(cpp/path)==item['sha256'],path
    cutoff=load(root/'legacy-cutoff/results.json')
    assert cutoff['core_lib_sha256']==core and not cutoff['guarded_cutoff']
    assert cutoff['active_checks_passed']==4 and cutoff['checks_failed']==1
    assert load(root/'edges/run.json')['builds']['v007']['archive']==core
    info=load(root/'dynamics/run.json')
    assert info['core_archive_sha256']==core
    for path,h in info['sources'].items():
        assert digest(cpp/path)==h,path
    for key in ['native','probes']:
        run=load(root/'range'/key/'run.json')
        assert run['core_sha256']==core and run['binary_sha256']==build['binary_sha256']
        assert digest(root/'range'/(key+'.csv'))==digest(base/'range'/(key+'.csv'))==run['plan']
    assert digest(root/'range/catalog.csv')==digest(base/'range/catalog.csv')
    assert load(root/'real/run.json')['manifest_sha256']==load(base/'real/run.json')['manifest_sha256']
    counts={'host/trials':315,'host/transitions':36,'host/limits':24,'live-reference':8,
        'dynamics/trials':288,'dynamics/gaps':22,'dynamics/recorded':56,
        'edges/trials':2864,'real/trials':5256,'real/comparison':5256,'real/handoff':64,
        'range/native/trials':6494,'range/probes/trials':10504,'range/controlled/trials':1020,
        'range/changes':18018,'dynamic-changes':288,'recorded-changes':56,'gaps-changes':22}
    for key,count in counts.items():
        assert len(rows(root/(key+'.csv')))==count,key
    for key in ['real/alignment','real/handoff','real/trials']:
        name=key+'.csv'
        cols={'real/alignment':['extra_silence_ms']}.get(key,[])+['id','stage','mode','rate']
        def ids(p):
            values=[tuple(r[c] for c in cols) for r in rows(p/name)]
            assert len(values)==len(set(values))
            return set(values)
        assert ids(root)==ids(base)
    for k in ['native','probes','controlled']:
        n=counts['range/'+k+'/trials']
        assert n==load(root/'range/integrity.json')[k]['trials']
        assert sum(int(r['n']) for r in rows(root/(k+'-changes.csv')) if r['scope']=='raw' and r['category']=='all')==n
    return dict(source_files=len(manifest),core_sha256=core,translation_units=len(build['core_files']),
        archived_inputs_match=True,counts=counts,edge_counts_include_both_versions=True,
        note='This audit verifies integrity and coverage. See the report for performance and test outcomes.')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',required=True,type=Path)
    ap.add_argument('--app',required=True,type=Path)
    a=ap.parse_args()
    print(json.dumps(check(a.out,a.app),indent=2))
