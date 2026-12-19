"""Verify the two release archives and optionally rescore without private recordings."""
import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

R = Path(__file__).resolve().parent
DEV = R.parents[1]
V = DEV/'validation/v014'


def inventory(path):
    rows = [x.split('  ',1) for x in path.read_text().splitlines()]
    result = {n:h for h,n in rows}
    assert rows and len(rows)==len(result)
    return result


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def meta(name):
    return json.loads((V/'metadata'/name).read_text())


def verify(archive):
    files=inventory(V/'checksums.sha256')
    for name,h in files.items():
        f=(DEV/name).resolve()
        assert DEV in f.parents and digest(f)==h, name
    source=inventory(V/'app-files.sha256')
    past=inventory(DEV/'validation/v013/app-files.sha256')
    info=meta('archive.json')
    assert len(source)==info['public_files'] and set(source)==set(past)
    assert meta('rebuild.json')['v014']['archive_sha256']==info['sha256']
    assert info['changed_from_v013']==sorted(k for k in source if past[k]!=source[k])
    assert source['README.md']==past['README.md']
    assert not any(k.endswith('.ipp') or k.startswith('tests/') for k in source)
    if archive:
        assert digest(archive)==info['sha256']
        with zipfile.ZipFile(archive) as z:
            prefix='InstrumentTuner110_Android/'
            assert z.testzip() is None and len(z.infolist())==len(source)+1==info['members']
            for name,h in source.items():
                assert sha256(z.read(prefix+name)).hexdigest()==h, name
            assert '/local.properties' in z.read(prefix+'.gitignore').decode().splitlines()
            assert 'sdk.dir=D' in z.read(prefix+'local.properties').decode()
            assert z.getinfo(prefix+'gradlew').external_attr >> 16 & 0o100
    p=meta('project.json')
    assert p['applicationId']=='com.model110.tuner' and p['versionName']=='0.0.14'
    assert p['versionCode']==14 and p['release_entries'][0]=='v0.0.14'
    assert all(source[k]==v for k,v in p['input_sha256'].items())
    assert p['portable']['link']=='pass' and len(p['history']['qt_webengine'])==4
    assert 'PASS instrumented lifecycle' in (V/'metadata/sanitizer.log').read_text()
    assert 'PASS transport objects' in (V/'metadata/device.txt').read_text()
    variants=json.loads((V/'gates/earlier/identity.json').read_text())
    attack='app/src/main/cpp/mono/attack.cpp'
    assert variants['v014_attack_cpp']==source[attack]
    if archive:
        with zipfile.ZipFile(archive) as z:
            tested=z.read(prefix+attack).decode()
            earlier=tested.replace('ref->hz > 4.1 * c.hz','ref->hz > 8.1 * c.hz')
            earlier=earlier.replace('modeLevel >= pk->amplitude &&','modeLevel >= pk->amplitude * 0.55 &&')
            assert sha256(earlier.encode()).hexdigest()==variants['earlier_attack_cpp']
    assert all(r['newest']=='v0.0.14' and r['maxScroll']>0 for r in p['history']['qt_webengine'])
    builds={r['version']:r for r in rows(V/'field/builds.csv')}
    for v,key in [('v013','host13.json'),('v014','host.json')]:
        b=meta(key)
        assert digest(V/'metadata'/key)==meta('rebuild.json')[v]['build.json']
        assert b['core_sha256']==builds[v]['core_sha256']==variants[v]
        assert b['core_sha256']==json.loads((V/'ambient/builds.json').read_text())[v]['core_sha256']
        assert b['core_sha256']==meta('rebuild.json')[v]['core.a']
        if v=='v014':
            for filename in ('2592','2593','2594','2599','2602','2603','stress'):
                drivers={r['play_sha256'] for r in rows(V/('legacy/raw/'+filename+'.csv'))}
                assert drivers=={meta('rebuild.json')[v]['play']}, filename
        assert b['driver_sha256']==digest(DEV/'tests/real/play.cpp')
        assert len(b['core_files'])==p['portable']['sources']
        assert {r['play_sha256']for r in rows(V/('field/'+v+'-primary.csv'))}=={builds[v]['play_sha256']}
        assert json.loads((V/'motion/intervals'/v/'capture.json').read_text())['core_sha256']==b['core_sha256']
    print('Verified',len(files),'development files and',len(source),'public sources. Android ZIP supplied',bool(archive),flush=True)


def rescore():
    def run(*args):
        subprocess.run([sys.executable, *args],check=True,cwd=DEV)
    run(R/'gates/bypass.py','--out',V/'gates','--verify')
    run(R/'gates/audit.py','--out',V/'gates','--verify')
    run(R/'gates/reconcile.py',V)
    run(R/'gates/decision.py',V)
    run(R/'field/verify.py')
    run(R/'consistency.py',V)
    run(R/'metrics.py',V)
    run(R/'motion/check.py',V/'motion')
    for test in ('compare.py','controls.py'):
        run(R/'legacy'/test,V/'legacy','--verify')
    run(R/'ambient/run.py','--out',V/'ambient','--verify')
    run(R/'android/test_alignment.py')
    for folder in (V/'cost',V/'cost/reverse',V/'cost/quiet'):
        with tempfile.TemporaryDirectory() as dest:
            run(R/'cost/run.py','--rescore',folder,'--out',dest)
            assert (Path(dest)/'summary.csv').read_bytes()==(folder/'summary.csv').read_bytes()
    subprocess.run(['bash',R/'regression/replay.sh','verify'],check=True,cwd=DEV)
    print('All requested offline checks passed.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip',type=Path)
    parser.add_argument('--rescore',action='store_true')
    args=parser.parse_args()
    if not __debug__:parser.error('Enable assertions')
    os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    verify(args.zip)
    if args.rescore:rescore()
