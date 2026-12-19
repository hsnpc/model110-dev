#!/usr/bin/env python3
"""Replay protected MONO panels and pair native outputs with release 13."""
import argparse
import csv
import hashlib
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

for variable in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[variable] = '1'

from report import DEV, OLD, R11, V11, V12, V13, HERE, check, load, read, rows, sha, summary, verify_reference

prior = load(R11/'protection/run.py')
m, R10, save = prior.m, prior.R10, prior.save
PANELS = ('motion','field89','transitions','treble','thirds','beat3','bass','output')


def motion_setup(a):
    """Check the trial and PCM manifests and restore all 18 six-clip v013 streams."""
    verify_reference()
    work = a.work/'motion'
    work.mkdir(exist_ok=True)
    config = argparse.Namespace(app=a.app, build=a.build, work=work, out=a.out/'motion',
                                old_build=None, audio=a.audio, pcm=a.pcm, jobs=a.jobs)
    prior.baseline(a, config)
    reference = m.OLD
    source = reference/'replay/009'
    for version in (V11,V12,V13):
        archived = version/'protection/motion'
        frozen = read(archived/'summary.json')['field']
        check(len(frozen['candidate_streams']) == 18, source)
        for name, info in frozen['candidate_streams'].items():
            prior.apply_delta(source/name, archived/'field/changed-frames'/name, source/name, info)
    save(reference/'final-summary.json', frozen)
    if not a.score_motion:
        check(not any(work.iterdir()), 'Use a new work folder for native replay')
        save(work/'candidate.json', dict(core_sha256=sha(a.build/'core.a'),
                                        play_sha256=sha(a.build/'play'),
                                        driver_sha256=sha(DEV/'tests/real/play.cpp')))
    return config


def motion_finish(c):
    fields = ('id','mode','path','sr','pcm_sha256')
    for x,y in zip(rows(m.MOTION/'recorded009/trials.csv'),rows(c.work/'recorded/trials.csv'),strict=True):
        check(all(x[k] == y[k] for k in fields), x['id'])
    # Keep the v009 trial inputs but supply the v013 instrument estimates.
    proxy = c.work.parent/'motion-reference'
    proxy.mkdir(exist_ok=True)
    for name in m.PANELS:
        key = name+'009'
        if name == 'recorded':
            shutil.copytree(m.MOTION/key,proxy/key,dirs_exist_ok=True)
            for filename in ('frames.csv.gz','run.json','response.csv','response-summary.csv'):
                shutil.copyfile(OLD/'motion/recorded'/filename,proxy/key/filename)
            shutil.copyfile(HERE/'v013-recorded-trials.csv',proxy/key/'trials.csv')
        elif not (proxy/key).exists():
            (proxy/key).symlink_to(m.MOTION/key)
    m.MOTION = proxy
    m.score(c)
    # Always archive the warped output, including exact repeats of v013.
    for name in ('trials.csv','frames.csv.gz'):
        shutil.copyfile(c.work/'recorded'/name,c.out/'recorded'/name)
    review = load(R10/'motion/field_changes.py')
    review.OLD = m.OLD
    review.review(argparse.Namespace(pcm=c.pcm, candidate=c.work/'field',
                                    out=c.out/'field/changed-intervals.csv'))
    for name in ('synthetic','beat-holdout'):
        for file in ('trials.csv','rings.csv'):
            shutil.copyfile(c.work/name/file, c.out/name/file)
    shutil.copyfile(c.work/'recorded/response.csv', c.out/'recorded/response.csv')


def field89(a, dest):
    """Replay the complete seventh recording, preserving continuous tracking state."""
    f = load(R10/'field/field89.py')
    original = prior.V10/'field'
    meta = f.verify(original)
    for line in (original/'final.sha256').read_text().splitlines():
        digest, name = line.split()
        check(sha(original/name) == digest, name)
    proxy = a.work/'reference89'
    (proxy/'replay').mkdir(parents=True)
    for name, src in [('anchors.csv',original/'anchors.csv'), ('baseline_build.json',V13/'build.json'),
                      ('replay/89.ui.csv',original/'replay/89.ui.csv')]:
        (proxy/name).symlink_to(src)
    def capture(app, build, out):
        config = argparse.Namespace(root=proxy, out=out, pcm=a.pcm89, build=build,
                                    cpp=app/'app/src/main/cpp', jobs=1)
        return config, f.capture(config, meta)
    old = a.cache89
    if not old:
        old_dir = a.work/'baseline89'
        old_dir.mkdir()
        _, old = capture(a.old_app, a.old_build, old_dir)
    digests = read(OLD/'field89/streams.json')
    check(len(digests)==4 and all(sha(old/name) == val for name,val in digests.items()), 'v013 clip 89')
    (proxy/'replay/009').symlink_to(old)
    config, replay = capture(a.app, a.build, dest)
    f.compare(config, meta, replay)
    for name in ('windows.csv','bands.csv'):
        data = rows(dest/name)
        for r in data:
            r['version'] = {'009':'013', 'evaluated':'014'}[r['version']]
        f.write(dest/name,data)
    for x,y in zip(rows(OLD/'field89/roles.csv'),rows(dest/'roles.csv'),strict=True):
        check(x['mode']==y['mode'] and x['role']==y['role'], y)
        check(all(x['new_'+k]==y['old_'+k] for k in ('near','off','missing')), y)
    save(dest/'streams.json', {name:sha(replay/name) for name in digests})
    shutil.move(str(replay), a.work/'replay89')


def transitions(a, dest):
    """Reuse v013 collision responses only after matching each generated waveform."""
    tool = load(R11/'transitions/check.py')
    prior_rows = iter(rows(OLD/'transitions/trials.csv'))
    pairs = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'input.f32'
        for case in tool.fixtures():
            kind,root,stiffness,order,line,_ = case
            y,step = tool.render(case)
            y.tofile(path)
            digest = sha(path)
            want = root if kind=='swell' else line
            for mode in ('standard','strong'):
                reference = next(prior_rows)
                row = dict(kind=kind,root=root,B=stiffness,order=order,mode=mode,
                           guide=round(want,4),onset=step,pcm_sha256=digest)
                check(all(str(value)==reference[key] for key,value in row.items()), row)
                result = subprocess.check_output([a.build/'play','48000',mode,path,'mic'])
                for key in ('ms','off','blank','near'):
                    val = reference['new_'+key]
                    row['old_'+key] = (float(val) if val else None) if key=='ms' else int(val)
                row['old_sha256'] = reference['new_sha256']
                for key,val in zip(('ms','off','blank','near'),tool.measure(result,step,want),strict=True):
                    row['new_'+key] = val
                row['new_sha256'] = hashlib.sha256(result).hexdigest()
                row['different'] = row['old_sha256']!=row['new_sha256']
                pairs.append(row)
    check(len(pairs)==156 and next(prior_rows,None) is None, 'collision count')
    tool.archive(pairs,dest)


def treble(a, dest):
    tool = load(R11/'treble/check.py')
    with tempfile.TemporaryDirectory() as tmp:
        trials,jobs = tool.prepare(a.pcm94,Path(tmp))
        tool.evaluate(a.old_build/'jobs',jobs,trials,'v013')
        for before,current in zip(rows(OLD/'treble/transposed.csv'),trials,strict=True):
            check(all(str(value)==before[key] for key,value in current.items()), current)
        tool.evaluate(a.build/'jobs',jobs,trials,'v014')
    groups = []
    for control in tool.EFFECTS:
        group = [r for r in trials if r['control']==control]
        row = dict(control=control,n=len(group))
        for ver in ('v013','v014'):
            row[ver+'_stable'] = sum(r[ver+'_stable'] for r in group)
            row[ver+'_any'] = sum(r[ver+'_near']>0 for r in group)
            if control=='lower_root':
                row[ver+'_lower_stable'] = sum(r[ver+'_lower_stable'] for r in group)
        row['gained'] = sum(r['v014_stable']>r['v013_stable'] for r in group)
        row['lost'] = sum(r['v014_stable']<r['v013_stable'] for r in group)
        groups.append(row)
    tool.save(dest/'transposed.csv',trials)
    with (dest/'summary.csv').open('w',newline='') as stream:
        writer = csv.DictWriter(stream, list(groups[-1]))
        writer.writeheader()
        writer.writerows(groups)


def thirds(a,dest):
    for label,script in [('main','thirds.py'),('holdout','holdout.py')]:
        prior.run('thirds/'+script, '--play', a.build/'play', '--out', dest/label,
                  '--baseline', OLD/'thirds'/label/'trials.csv', '--jobs', 1)


def beat3(a,dest):
    prior.run('beat3/check.py', '--manifest', R10/'beat3/manifest.json',
              '--play', a.build/'play', '--output', dest/'v014.csv')
    tool = load(R10/'beat3/compare.py')
    data = tool.compare(tool.load(OLD/'beat3/v013.csv'),tool.load(dest/'v014.csv'))
    for group in data.values():
        group['v013'] = group.pop('v009')
        group['v014'] = group.pop('candidate')
    save(dest/'comparison.json', data)


def bass(a,dest):
    for prefix,script in [('', 'compare.py'),('entry-', 'entry.py')]:
        target = dest/(prefix+'v014.csv')
        with (dest/(prefix+'v014-summary.csv')).open('w') as fd:
            prior.run('bass/'+script, '--play',a.build/'play', '--out',target, stdout=fd)
        old = [r for r in rows(OLD/'bass'/(prefix+'v013.csv')) if r['scene']!='field89']
        for x,y in zip(old,rows(target),strict=True):
            check(all(x[k]==y[k] for k in ('scene','low_hz','mode','rate','target')), x)


def output(a,dest):
    checker = load(R10/'output/check.py')
    work = a.work/'probes'
    work.mkdir()
    old,x = checker.probe(a.old_app, a.old_build, work)
    new,y = checker.probe(a.app, a.build, work)
    check(x==read(OLD/'output/comparison.json')['v013'], 'v013 output probe')
    check(old.keys()==new.keys() and x['reset_equal']==y['reset_equal'], 'reset or frame count')
    checks = {}
    for mode in ('live','locked','preset','pickup'):
        keys = [k for k in new if k[1]==mode]
        changed = [k for k in keys if old[k]!=new[k]]
        checks[mode] = dict(frames=len(keys), changed=len(changed),
                            references_changed=sorted({int(new[k][1]) for k in changed}))
    save(dest/'comparison.json',dict(v013=x, v014=y, checks=checks, old_core_sha256=sha(a.old_build/'core.a')))


def identity(a):
    old = read(OLD/'run.json')
    driver = sha(DEV/'tests/real/play.cpp')
    check(old['driver']==driver, 'driver changed')
    info = dict(driver=driver, panels=a.panels)
    for version,folder in [('v013',a.old_build),('v014',a.build)]:
        meta = read(folder/'build.json')
        core,play = sha(folder/'core.a'),sha(folder/'play')
        check((core,driver)==(meta['core_sha256'],meta['driver_sha256']), folder)
        if version=='v013':
            check((core,play)==(old['v013_core'],old['v013_play']), 'v013 baseline')
        info[version+'_core'], info[version+'_play'] = core,play
        if 'treble' in a.panels:
            info[version+'_jobs'] = sha(folder/'jobs')
            check(meta['binary_sha256']==info[version+'_jobs'], folder)
    for name,digest in read(OLD/'motion/synthetic/run.json')['sources'].items():
        check(sha(a.old_app/'app/src/main/cpp'/name)==digest, name)
    return info


def execute(a):
    info = identity(a)
    for name in a.panels:
        (a.out/name).mkdir()
    tasks = []
    if 'motion' in a.panels:
        c = motion_setup(a)
        if not a.score_motion:
            for label,script in [('synthetic','run.py'), ('beat-holdout','beat_holdout.py'), ('overlap','overlap.py')]:
                tasks.append((label,m.run,m.SYN/script,'--app-root',a.app,'--core-lib',a.build/'core.a',
                             '--out',c.work/label))
            tasks.insert(1, ('recorded',m.run,m.REC/'run.py','--corpus',a.audio,'--play',a.build/'play',
                             '--out',c.work/'recorded'))
            for i,clips in enumerate(((85,41), (88,), (86,87), (84,))):
                tasks.insert(2+i, ('field '+str(clips),m.play_field,c,clips,a.build,a.app,c.work/'field'))
    for name in ('field89','transitions','treble','thirds','beat3','bass','output'):
        if name in a.panels:
            tasks.append((name, globals()[name],a,a.out/name))
    def work(label,func,*args):
        start = time.monotonic()
        print('Running',label,flush=True)
        func(*args)
        print('Done',label,round(time.monotonic()-start,1),'s',flush=True)
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        for future in as_completed([pool.submit(work,*task) for task in tasks]):
            future.result()
    if 'motion' in a.panels:
        work('motion scoring',motion_finish,c)
    check(info==identity(a), 'build changed')
    save(a.out/'run.json',info)
    save(a.out/'summary.json',summary(a.out))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('app','build','old-app','old-build','work','out','audio','pcm','pcm89','pcm94','cache89'):
        p.add_argument('--'+key,type=lambda path:Path(path).resolve(),
                       required=key in ('app','build','old-app','old-build','work','out'))
    p.add_argument('--jobs',type=int,choices=range(1,9),default=2)
    p.add_argument('--panels',nargs='+',choices=PANELS,default=list(PANELS))
    p.add_argument('--score-motion',action='store_true',help='Re-score an existing motion capture')
    a = p.parse_args()
    if not __debug__:
        p.error('Enable Python assertion checks.')
    for name,inputs in [('motion',('audio','pcm')),('field89',('pcm89',)),('treble',('pcm94',))]:
        if name in a.panels and not all(getattr(a,k) for k in inputs):
            p.error(f'{name} requires {inputs}')
    for d in (a.work,a.out):
        d.mkdir(parents=True,exist_ok=True)
    check(not any(a.out.iterdir()), 'Choose an empty result directory')
    execute(a)


if __name__=='__main__':
    main()
