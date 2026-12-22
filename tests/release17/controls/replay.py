"""Run the portable v0.0.17 controls with unchanged legacy stimuli and scorers."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys

TEST = Path(__file__).resolve().parents[2]
REF = TEST.parent / 'validation/v016'
OLD = TEST / 'release16'
os.environ.update(PYTHONPATH=str(OLD), OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                  PYTHONDONTWRITEBYTECODE='1')
sys.path.insert(0, str(OLD))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    with p.open(newline='') as stream:
        return list(csv.DictReader(stream))


def call(script, *args, allow_fail=False):
    print('Starting', script.name, flush=True)
    return subprocess.run([sys.executable, script, *args], check=not allow_fail).returncode


def host(a):
    out = a.out/'host'
    args = ['--app', a.app, '--audio', a.audio, '--core', a.core, '--out', out]
    rc = call(OLD/'host/run.py', a.stage, *args, allow_fail=a.stage=='gemini')
    if a.stage=='gemini':
        meta = json.loads((out/'host/suites/results.json').read_text())
        assert meta['core_lib_sha256']==sha(a.core)
        assert meta['active_checks_passed'] + meta['checks_failed']==250
        if rc:
            fails = [s for suite in meta['suites'] for s in suite['lines'] if s.startswith('[FAIL]')]
            assert len(fails)==1 and 'Single-Core CPU Occupancy' in fails[0], fails
            print('Original wall-time result retained', fails[0], flush=True)
        else:
            assert meta['suites_passed']==20 and not meta['checks_failed']
    if a.stage=='low_rates':
        p=out/'low-rates.csv'
        previous=read(REF/'host/low-rates.csv')
        candidate=read(p)
        rows=[]
        for a16,a17 in zip(previous,candidate,strict=True):
            assert list(a16.values())[:7]==list(a17.values())[:7]
            row={k:v for k,v in a16.items() if not k.startswith('v015_')}
            row.update(v017_over=a17['v016_over'],v017_sha256=a17['v016_sha256'])
            rows.append(row)
        with p.open('w',newline='') as stream:
            writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)


def field(a):
    sys.path.insert(0, str(OLD/'field'))
    import controls
    controls.controls(a, controls.compile_drivers(a))


def retention(a):
    sys.path.insert(0, str(OLD/'field'))
    import retention as panel
    panel.OLD = REF/'field/retention'
    sys.argv = ['retention.py','--app',str(a.app),'--core',str(a.core),'--work',str(a.work),
                '--audio',str(a.audio),'--out',str(a.out)]
    panel.main()
    for version in (15,16):
        (a.out/f'tables/bass{version}.csv').rename(a.out/f'tables/v0{version+1}-bass.csv')


def fixtures(a):
    sys.path.insert(0, str(OLD/'bounds'))
    import replay as bank
    bank.generate(a)
    rows = read(a.work/'fixtures.csv')
    baseline = read(REF/'bounds/v016.csv')
    assert len(rows)==570 and len(baseline)==2280
    for i, r in enumerate(rows):
        for b in baseline[4*i:4*i+4]:
            assert all(b[k]==v for k,v in r.items()),(i,r,b)
    print('All 570 route/fixture hashes and guides match v016.')


def bounds(a):
    for test,name in [('contract','contracts'),('counterexamples','guards'),
                      ('partners','partners'),('recorded','recorded'),('shifted','shifted')]:
        # These frozen CLIs only accept their historical tag. The v015 tag
        # disables their hard-coded v015 comparison and leaves all probes off.
        original = a.work/name
        original.mkdir(exist_ok=True)
        opts = ['--app',a.app,'--core',a.core,'--work',original,'--out',original,'--version','v015']
        if test in ('recorded','shifted'):
            opts += ['--audio',a.audio]
        call(OLD/f'bounds/{test}.py',*opts)
        suffix = '.csv.gz' if test=='contract' else '.csv'
        shutil.copyfile(original/(name+'-v015'+suffix), a.out/(name+'-v017'+suffix))


def acoustic(a):
    sys.path.insert(0, str(OLD/'bounds'))
    import replay as bank
    if not (a.work/'fixtures.csv').is_file():
        fixtures(a)
    bank.run(a, bank.read(a.work/'fixtures.csv'))


def ambient(a):
    sys.path.insert(0, str(TEST/'release15/ambient'))
    import run as ambient_test
    ambient_test.VERSIONS=('v016','v017')
    for key, core in [('left',a.old_core),('right',a.core)]:
        folder=a.work/key
        folder.mkdir(exist_ok=True)
        shutil.copyfile(core,folder/'core.a')
        (folder/'build.json').write_text(json.dumps(dict(core_sha256=sha(core))))
        setattr(a,key,folder)
    a.old,a.new=a.old_app,a.app
    ambient_test.capture(a,a.out)
    ambient_test.compare(a.out,False)
    x = [r for r in read(REF/'host/ambient/trials.csv') if r['version']=='v016']
    y = [r for r in read(a.out/'trials.csv') if r['version']=='v016']
    assert len(x)==len(y)==116
    for u,v in zip(x,y,strict=True):
        assert all(u[k]==v[k] for k in u if k!='changed_hops')


def timing(a):
    """Reuse the two-clock probe with current release names in its output."""
    sys.path.insert(0, str(OLD/'host'))
    import sidecar
    sidecar.measure(a)
    for file in ('raw.csv', 'median.csv','builds.json'):
        path=a.out/file
        path.write_text(path.read_text().replace('v016','v017').replace('v015','v016'))
    tags=json.loads((a.out/'builds.json').read_text())
    assert tags['v016']==sha(a.old_core) and tags['v017']==sha(a.core)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    stages=dict.fromkeys(['daily','live','gemini','dynamics','low_rates','repeat'],host)
    stages.update(field=field,retention=retention,bounds=bounds,acoustic=acoustic,
                  fixtures=fixtures,ambient=ambient,timing=timing)
    p.add_argument('stage',choices=stages)
    for key in ('app','core','old_app','old_core','work','audio','out'):
        p.add_argument('--'+key.replace('_','-'),required=True,type=lambda x:Path(x).resolve())
    p.add_argument('--jobs',type=int,default=1,choices=(1,2))
    args=p.parse_args()
    assert __debug__
    assert sha(args.old_core)==json.loads((REF/'range/binary-digests.json').read_text())['v016']['core.a']
    assert not (args.out==REF or REF in args.out.parents)
    args.tag=args.version='v017'
    args.balanced_only=False
    if stages[args.stage]!=host:
        group = 'acoustic' if args.stage=='fixtures' else args.stage
        args.work=args.work/group
        args.out=args.out/group
    for d in args.work,args.out:
        d.mkdir(exist_ok=True,parents=True)
    stages[args.stage](args)
