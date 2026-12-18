"""Read-only integrity check for the delivered v0.0.8 kit and companion sources."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

DEV=Path(__file__).resolve().parents[2]
OUT=DEV/'validation/v008'
OLD=DEV/'validation/v007'

def load(path):
    return json.loads(path.read_text())

def rows(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))

def digest(data):
    return hashlib.sha256(data).hexdigest()

def check_files(manifest,root):
    count=0
    for line in manifest.read_text().splitlines():
        sha,name=line.split('  ',1)
        assert Path(name).is_absolute() is False and '..' not in Path(name).parts
        assert digest((root/name).read_bytes())==sha, name
        count+=1
    return count

def check(args):
    if not __debug__:
        raise RuntimeError('Enable assertions')
    checked=check_files(OUT/'app-files.sha256',args.app)
    assert checked==71
    assert '/local.properties' in (args.app/'.gitignore').read_text().splitlines()
    if args.zip:
        assert digest(args.zip.read_bytes())==(OUT/'app-archive.sha256').read_text().split()[0]
        with ZipFile(args.zip) as archive:
            assert archive.testzip() is None
            assert len(archive.namelist())==72 and len(set(archive.namelist()))==72
            assert 'InstrumentTuner110_Android/local.properties' in archive.namelist()
            for line in (OUT/'app-files.sha256').read_text().splitlines():
                sha,name=line.split('  ',1)
                assert digest(archive.read('InstrumentTuner110_Android/'+str(Path(name))))==sha
    build=load(OUT/'build.json')
    sha=build['core_sha256']
    guards=load(OUT/'guard-summary.json')['v008']
    assert guards['core_sha256']==sha and guards['functional_failed']==0
    assert guards['daily_failed']==0 and guards['transition_guard_passed']
    assert guards['range_and_poly_passed']==24 and guards['live_reference_passed']==8
    assert guards['live_out_of_grid']==0
    for group,total in [('native',6494),('probes',10504),('controlled',1020)]:
        data=rows(OUT/'range'/group/'paired-runs.csv')
        assert len(data)==len({(r['case'],r['mode']) for r in data})==total
        if group!='controlled':
            info=load(OUT/'range'/group/'run.json')
            assert info['core_sha256']==sha and info['binary_sha256']==build['binary_sha256']
    assert load(OUT/'quick/run.json')['archive']==sha
    assert load(OUT/'diagnostics/run.json')['core']==sha
    stocks={(r['id'],r['mode']):r for r in rows(OLD/'range/native/trials.csv')}
    direct={(r['id'],r['mode']):r for r in rows(OUT/'range/native/trials.csv')}
    assert stocks.keys()==direct.keys()
    quick=rows(OUT/'quick/paired.csv')
    assert len(quick)==251 and sum(int(r['gained_007']) for r in quick)==168
    for row in quick:
        k=row['id'],row['mode']
        assert stocks[k]['track']==row['base_track'] and direct[k]['track']==row['new_track']
        assert not int(row['lost']) and not int(row['silenced'])
    for version in ('trace7','trace8'):
        checks=load(OUT/version/'checks.json')
        assert len(checks)==22 and all(item['identical'] for item in checks)
    pairs=rows(OUT/'handoff/pairs.csv')
    assert len(pairs)==len({(r['stage'],r['mode'],r['rate'],r['id']) for r in pairs})==160
    assert not any(int(r['control_high']) for r in pairs)
    assert len(rows(OUT/'strikes.csv'))==108
    assert len(rows(OUT/'overtones008.csv'))==128
    counts=check_files(OUT/'checksums.sha256',OUT)
    print('PASS',checked,'public app files,',counts,'validation files,',sha)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--app',type=Path,default=DEV.parent/'InstrumentTuner110_Android')
    p.add_argument('--zip',type=Path,help='Original private Android source archive')
    check(p.parse_args())
