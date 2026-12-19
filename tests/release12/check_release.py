"""Verify the v0.0.12 Dev release, optional AppOnly ZIP and numerical replays."""
import argparse, csv, hashlib, json, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REF = ROOT/'validation/v012'
MANIFEST = REF/'checksums.sha256'
os.environ.update(PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def table(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def read(name):
    return json.loads((REF/name).read_text())


def digests(p):
    return dict(line.split('  ',1)[::-1] for line in p.read_text().splitlines())


def check(archive):
    manifest = digests(MANIFEST)
    for path,digest in manifest.items():
        assert sha(ROOT/path)==digest, path
    print('Dev files verified',len(manifest),flush=True)
    app = digests(REF/'app-files.sha256')
    info = read('metadata/archive.json')
    history = read('metadata/history.json')
    assert history['versionName']=='0.0.12' and history['versionCode']==12
    assert all(app[name]==value for name,value in history['input_sha256'].items())
    assert history['portable']['link']=='pass' and len(history['history']['qt_webengine'])==4
    assert len((REF/'metadata/dashboard.txt').read_text().splitlines())==4
    assert all(x.startswith('PASS ') for x in (REF/'metadata/dashboard.txt').read_text().splitlines())
    assert len(app)==info['public_files']==75
    previous = digests(ROOT/'validation/v011/app-files.sha256')
    assert sorted(set(app)-set(previous))==info['added'] and not set(previous)-set(app)
    assert sorted(n for n,h in previous.items() if app[n]!=h)==info['changed_from_v011']
    assert previous['README.md']==app['README.md']
    if archive:
        assert sha(archive)==info['sha256']
        prefix='InstrumentTuner110_Android/'
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None and len(z.namelist())==info['members']
            assert {prefix+n for n in set(app)|{'local.properties'}}==set(z.namelist())
            for name,digest in app.items():
                assert hashlib.sha256(z.read(prefix+name)).hexdigest()==digest,name
            assert b'/local.properties' in z.read(prefix+'.gitignore').splitlines()
            assert z.getinfo(prefix+'gradlew').external_attr>>16 & 0o100
        print('AppOnly ZIP verified',info['members'],flush=True)
    bins=read('metadata/binary-digests.json')
    assert bins==read('regression/binary-digests.json')
    product=read('build.json')
    assert product['core_sha256']==bins['v012']['core.a']
    assert product['binary_sha256']==bins['v012']['jobs']
    motion=read('protection/run.json')
    for name,b in bins.items():
        for unit in ('jobs','play','core'):
            assert motion[name+'_'+unit]==b['core.a' if unit=='core' else unit]
        assert read('octave/'+name+'.json')['play_sha256']==b['play']
        for subset in ('','supplement/'):
            which = 'candidate' if name=='v012' else 'baseline'
            cap=read('attacks/'+subset+which+'/capture.json')
            assert cap['play_sha256']==b['play'] and cap['core_sha256']==b['core.a']
        for suffix,count in (('',18),('_extra',4)):
            f=(HERE if name=='v011' else REF)/'kalimba'/(name+suffix+'.csv')
            rows=table(f)
            assert len(rows)==count and {r['play_sha256'] for r in rows}=={b['play']}
    field=table(REF/'field/v012.csv')
    assert len(field)==54 and {r['play_sha256'] for r in field}=={bins['v012']['play']}
    print('Host binaries and acquisition panels verified',flush=True)


def rescore(tmp):
    def run(script,*args):
        print('Checking',script,flush=True)
        result=subprocess.run([sys.executable,'-B',HERE/script,*args],cwd=ROOT,stdout=subprocess.PIPE)
        if result.returncode:
            print(result.stdout.decode(errors='replace'))
            result.check_returncode()
        return result.stdout
    kal=REF/'kalimba'
    run('kalimba/check_metrics.py')
    for script in ['score','verify']:
        run('kalimba/'+script+'.py','--src',kal,'--out',tmp/'kalimba')
    run('dashboard.py',kal,tmp/'index.html')
    assert sha(tmp/'index.html')==sha(REF/'index.html')
    run('attacks/check.py',REF/'attacks')
    run('decisions/run.py','--out',REF/'decisions')
    run('field/verify.py','--release',REF/'field')
    assert run('protection/report.py',REF/'protection')==(REF/'protection/summary.json').read_bytes()
    shutil.copytree(REF/'octave',tmp/'octave')
    run('octave/check.py','--out',tmp/'octave')
    assert sha(tmp/'octave/summary.csv')==sha(REF/'octave/summary.csv')
    run('cost/run.py','--rescore',REF/'cost','--out',tmp/'cost')
    assert sha(tmp/'cost/summary.csv')==sha(REF/'cost/summary.csv')
    run("cost/run.py","--rescore",REF/"cost/reversed","--out",tmp/"reverse")
    assert sha(tmp/"reverse/summary.csv")==sha(REF/"cost/reversed/summary.csv")
    run('../release10/regression/storage.py','--archive',REF/'regression','--restore',tmp/'restored')
    print('PASS archived scoring and restoration')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip',type=Path)
    parser.add_argument('--rescore',action='store_true')
    args=parser.parse_args()
    if not __debug__:
        parser.error('Enable Python assertions.')
    check(args.zip)
    if args.rescore:
        with tempfile.TemporaryDirectory() as temp:
            rescore(Path(temp))
