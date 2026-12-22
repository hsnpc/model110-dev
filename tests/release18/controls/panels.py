"""Individual portable regression panels for the v018 MONO candidate."""
import argparse
import os
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
TEST = DEV / 'tests'
BASE = DEV / 'validation/v017'
LEGACY = TEST / 'release16'
OLD = TEST / 'release17'


def run(script, *args):
    subprocess.run([sys.executable, script, *args], cwd=DEV, check=True)


def replay(a):
    stage = a.stage
    core = a.build / 'core.a'
    out = a.out
    tmp = a.work / stage
    tmp.mkdir(exist_ok=True, parents=True)
    out.mkdir(exist_ok=True, parents=True)
    standard = ['--app', a.app, '--core', core]
    if stage in ('daily', 'dynamics', 'live', 'gemini', 'repeat'):
        try:
            run(LEGACY/'host/run.py', stage, *standard, '--out', out/'host', '--audio', a.audio)
        except subprocess.CalledProcessError:
            if stage!='gemini': raise
            report=json.loads((out/'host/host/suites/results.json').read_text())
            fails=[line for s in report['suites'] for line in s['lines'] if line.startswith('[FAIL]')]
            assert report['core_lib_sha256']==hashlib.sha256(core.read_bytes()).hexdigest()
            assert len(fails)==1 and 'Single-Core CPU Occupancy' in fails[0], fails
            print('Recorded the original failed wall-time check',fails[0])
    elif stage in ('ambient','timing'):
        a.old_app=Path(os.environ['PREV_APP']).resolve()
        a.left=Path(os.environ['PREV_BIN']).resolve()
        a.old_core=a.left/'core.a'
        a.new,a.old,a.right=a.app,a.old_app,a.build
        a.core,a.out=core,out/stage
        a.out.mkdir(exist_ok=True)
        assert hashlib.sha256(a.old_core.read_bytes()).hexdigest()==json.loads((BASE/'controls/identity.json').read_text())['tested']
        if stage=='ambient':
            sys.path.insert(0,str(TEST/'release15/ambient'))
            import run as ambient
            ambient.VERSIONS=('v017','v018')
            ambient.capture(a,a.out)
            ambient.compare(a.out,False)
        else:
            sys.path.insert(0,str(LEGACY/'host'))
            import sidecar
            sidecar.measure(a)
            for f in ('raw.csv','median.csv','builds.json'):
                dest=a.out/f
                dest.write_text(dest.read_text().replace('v015','v017').replace('v016','v018'))
    elif stage == 'neighborhood':
        run(HERE/'neighborhood.py', '--old', Path(os.environ['PREV_BIN']).resolve(),
            '--new', a.build, '--out', out/stage)
    elif stage == 'sweep':
        run(OLD/'motion/holdout.py',*standard,'--out',tmp)
        sys.path.insert(0,str(OLD/'motion'))
        import check_holdout as holdout
        import csv, gzip
        import numpy as np
        from collections import defaultdict
        traces = defaultdict(list)
        with gzip.open(tmp/'probes.csv.gz','rt') as f:
            reader = csv.reader(f)
            next(reader)
            for r in reader:
                traces[tuple(r[:3])].append([float(x) for x in r[3:]])
        dest = out/'sweep'
        dest.mkdir(exist_ok=True)
        trials, rings = [], []
        for row in holdout.read(tmp/'inputs.csv'):
            key=tuple(row[k] for k in ('job','path','mode'))
            metrics, orders = holdout.inspect(row,np.asarray(traces[key]))
            trials.append(dict(version='v018',**row,**metrics))
            rings.extend(dict(version='v018',job=key[0],path=key[1],mode=key[2],**order) for order in orders)
        assert len(trials)==len(traces)==432
        holdout.save(dest/'sweep-trials.csv',trials)
        holdout.save(dest/'ring-trials.csv',rings)
        holdout.summarize(trials,rings,dest)
        (dest/'identity.json').write_bytes((tmp/'identity.json').read_bytes())
    elif stage == 'rates':
        run(LEGACY/'host/run.py', 'low_rates', *standard, '--out', out/'host', '--audio', a.audio)
        import csv
        target = out/'host/low-rates.csv'
        with target.open() as f:
            rows=[{k.replace('v016_', 'v018_'):v for k,v in r.items()
                   if not k.startswith('v015_')}for r in csv.DictReader(f)]
        assert len(rows)==96
        with target.open('w', newline='')as f:
            writer=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    elif stage in ('field', 'retention'):
        sys.path.insert(0, str(LEGACY/'field'))
        import controls
        a.core, a.work, a.out = core, tmp, out/stage
        a.out.mkdir(exist_ok=True)
        if stage == 'field':
            a.tag, a.balanced_only = 'v018', False
            controls.controls(a, controls.compile_drivers(a))
        else:
            import retention
            retention.OLD = BASE/'controls/retention'
            sys.argv = ['retention.py', *map(str, standard), '--work', str(tmp), '--audio', str(a.audio),
                        '--out', str(a.out)]
            retention.main()
            for before, after in (('15', '17'), ('16', '18')):
                (a.out/f'tables/bass{before}.csv').rename(a.out/f'tables/v0{after}-bass.csv')
    elif stage in ('fixtures','acoustic','bounds'):
        sys.path.insert(0, str(OLD/'controls'))
        import replay as legacy
        a.core, a.work, a.out = core, a.work / ('acoustic' if stage=='fixtures' else stage), out/stage
        a.work.mkdir(exist_ok=True,parents=True)
        a.out.mkdir(exist_ok=True)
        a.version = 'v018'
        if stage in ('fixtures','acoustic'):
            sys.path.insert(0, str(LEGACY/'bounds'))
            # Import by absolute path because the wrapper also has the name replay.py.
            import importlib.util
            spec = importlib.util.spec_from_file_location('acoustic', LEGACY/'bounds/replay.py')
            acoustic = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(acoustic)
            if not (a.work/'fixtures.csv').is_file():
                acoustic.generate(a)
            inputs = legacy.read(a.work/'fixtures.csv')
            existing = legacy.read(BASE/'controls/acoustic/v017.csv')
            assert len(inputs) == 570 and len(existing) == 2280
            for i, row in enumerate(inputs):
                assert all(old.keys() >= row.keys() and all(old[k]==v for k,v in row.items())
                           for old in existing[i*4:i*4+4])
            if stage == 'acoustic':
                acoustic.run(a, inputs)
        else:
            legacy.bounds(a)
            for f in a.out.glob('*-v017.csv*'):
                f.rename(f.with_name(f.name.replace('v017','v018')))
    elif stage == 'fourth':
        sys.path.insert(0,str(OLD/'controls'))
        import fourth
        for group, params in (('main',(fourth.SCENES, fourth.PITCH, fourth.CLOCKS, fourth.render)),
                              ('rich',(fourth.EXTRA_SCENES, fourth.EXTRA_PITCH, fourth.EXTRA_CLOCKS, fourth.render_rich))):
            dest = out/'fourth' if group=='main' else out/'fourth/rich'
            dest.mkdir(exist_ok=True,parents=True)
            info, values = fourth.capture(a.build/'jobs', *params)
            fourth.write(dest/'v018.csv', values)
            (dest/'build.json').write_text(json.dumps(info,indent=2)+'\n')
    elif stage == 'fades':
        sys.path.insert(0,str(OLD/'fades'))
        import render, score
        import run as fade_driver
        a.name, a.core, a.build, a.out = 'v018',core,tmp,out/stage
        a.cached = (tmp/'pcm/inputs.csv').is_file()
        fade_driver.run(a)
        assert render.sha(a.out/'inputs.csv') == render.sha(BASE/'fades/inputs.csv')
        score.score(a.out,tmp,a.name)
    elif stage == 'render_fades':
        sys.path.insert(0,str(OLD/'fades'))
        import render
        folder = a.work/'fades/pcm'
        folder.mkdir(exist_ok=True,parents=True)
        render.generate(a.audio,folder)
        assert render.sha(folder/'inputs.csv') == render.sha(BASE/'fades/inputs.csv')
    elif stage in ('probes', 'render_probes'):
        opts = ['--plan',DEV/'validation/v016/range/range/probes.csv','--audio',a.audio,
                '--cache',a.work/'cache','--jobs',str(a.jobs)]
        if stage == 'probes':
            opts += ['--build',a.build,'--out',out/stage]
        run(TEST/'range8/cache.py',*opts)
    elif stage in ('synthetic','overlap','beat-holdout'):
        names = {'synthetic':'run', 'overlap':'overlap','beat-holdout':'beat_holdout'}
        run(TEST/f'motion9/synthetic/{names[stage]}.py','--app-root',a.app,'--core-lib',core,'--out',out/stage)
        if stage=='synthetic':
            run(TEST/'motion9/synthetic/score.py',out/stage)
        if stage=='beat-holdout':
            run(HERE/'stability.py',out/stage)
    elif stage == 'recorded':
        src = TEST/'motion9/recorded'
        run(src/'run.py','--corpus',a.audio,'--play',a.build/'play','--out',out/stage)
        run(src/'compare.py',out/stage)
        run(src/'response.py',out/stage)
    elif stage in ('shapes','duets'):
        run(LEGACY/f'motion/{stage}.py',*standard,'--out',out/stage)
    else:
        raise ValueError(stage)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('work','build','app','out','audio'):
        p.add_argument('--'+key, type=lambda v:Path(v).resolve(), required=True)
    p.add_argument('stage')
    p.add_argument('--jobs',type=int,default=1,choices=(1,2))
    assert __debug__
    os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',
                      PYTHONPATH=str(LEGACY),PYTHONDONTWRITEBYTECODE='1')
    sys.path.insert(0,str(LEGACY))
    replay(p.parse_args())
