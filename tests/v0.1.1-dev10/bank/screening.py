"""Pair a discarded trial against the baseline and the final direct replay on common starts."""
from argparse import ArgumentParser
from collections import Counter
import gzip
import json
from pathlib import Path
from reference import CORE, batches, ident, read, rings, write
import limits
import stability
import crossings
import low_partials

INITIAL = '8e210e02f23d56cfffea929c295d972c4f210eff7f5f771e5eed1317e746b2ab'
FINAL = '3fcc3a601e746994f1e99265342880e37a5f792c2303e9b0dbb4ae26538cfba7'


def common(folder):
    """Keep the same 32,470 ordinary starts, regardless of execution order."""
    table = folder/'results/native.csv.gz'
    if not table.exists():
        table = folder/'results/runs.csv.gz'
    return (r for r in read(table) if r['panel']=='native')


def archive(root, digest, name):
    return gzip.decompress((root/'lab/cache'/digest/name).read_bytes()).strip().split(b'\n\n')


def publish_diagnostics(trial, dest):
    low_partials.compare(trial.parent,trial)
    for name in ('limits-streams','limits-summary','low-summary','low-partials'):
        table = [{k.replace('dev10_','initial_'):v for k,v in r.items()}
                 for r in read(trial/(name+'.csv'))]
        write(dest/(name+'.csv'),table)


def gather(a):
    import os
    os.environ['APP10'] = str(a.initial_app)
    assert rings.sha((a.initial/'native/core.a').read_bytes())==INITIAL
    assert rings.sha((a.final/'native/core.a').read_bytes())==FINAL
    dest = a.final/'compact/screening'
    dest.mkdir(parents=True,exist_ok=True)
    trial = a.initial/'screen'
    trial.mkdir(exist_ok=True)
    tabs = [iter(common(q)) for q in (a.initial,a.final)]
    active = {}
    for row in read(a.final/'base/bank/runs.csv.gz'):
        if row['panel']!='native':
            continue
        left,right = (next(t) for t in tabs)
        assert ident(left)==ident(row)==ident(right)
        if row['sha']!=left['sha'] or row['sha']!=right['sha']:
            active[ident(row)] = (row,left,right)
    assert all(next(t,None) is None for t in tabs)
    players = [rings.player(app,core,a.initial/('view-'+version)) for app,core,version in
               [(a.base_app,a.initial.parent/'base/native/core.a','dev9'),
                (a.initial_app,a.initial/'native/core.a','initial')]]
    statuses, edits, comparison, deltas = [],[],[],[]
    allstreams = []
    n = 0
    for name, rows in batches(a.final/'base/bank/runs.csv.gz'):
        if rows[0]['panel']!='native':
            continue
        n += len(rows)
        x = archive(a.initial, INITIAL, name)
        y = archive(a.final, FINAL, name)
        for row,old,final in zip(rows,x,y,strict=True):
            key = ident(row)
            if key not in active:
                assert rings.sha(old)==rings.sha(final)==row['sha']
                continue
            r,left,right = active.pop(key)
            assert rings.sha(old)==left['sha'] and rings.sha(final)==right['sha']
            rec = {k:row[k] for k in (*rings.KEY,'family','instrument','note')}
            rec.update(dev9=r['sha'],initial=left['sha'],dev10=right['sha'])
            if old != final or r['sha']!=left['sha']:
                if r['sha']!=left['sha']:
                    status, diffs = rings.check((r,left['sha'],a.initial/'lab/pcm',players))
                    assert status['ring_changed']==0
                    statuses.append({**rec,'dev10':left['sha'],'band':row['band']})
                else:
                    diffs=[]
                lines = old.splitlines()
                original = []
                corrections = {int(d['sample']):d for d in diffs}
                for i,(a9,b10) in enumerate(zip(lines,final.splitlines(),strict=True)):
                    if i==0:
                        assert a9==b10
                        original.append(a9)
                        continue
                    u,v = a9.split(b','),b10.split(b',')
                    assert u[:2]==v[:2] and u[3:]==v[3:]
                    callback = int(u[0])
                    d = corrections.pop(callback,None)
                    if d:
                        assert float(u[2])==d['dev2_hz']
                        d.update(dev9_hz=d.pop('dev1_hz'),dev10_hz=d.pop('dev2_hz'))
                        edits.append(d)
                        u[2] = format(d['dev9_hz'],'.17g').encode()
                    original.append(b','.join(u))
                    if d or original[-1]!=b10:
                        comparison.append({k:rec[k]for k in (*rings.KEY,'instrument','note')} |
                            dict(sample=callback,dev9_hz=float(u[2]),initial_hz=float(a9.split(b',')[2]),
                                 dev10_hz=float(v[2]),target_hz=float(v[3])))
                assert not corrections
                raw = b'\n'.join(original)
                assert rings.sha(raw)==r['sha']
                for z in stability.transitions(r,(raw,old,final)):
                    info = {k:z[k] for k in (*rings.KEY,'instrument','note','sample','ms','kind','threshold')}
                    info.update(dev9_c=z['dev8_c'],initial_c=z['dev9_c'],dev10_c=z['dev10_c'],
                                initial_change=z['dev9_change'],final_recovery=z['dev10_change'],net=z['net'])
                    deltas.append(info)
            allstreams.append(rec)
    assert n==32470 and not active
    write(trial/'rings.csv',statuses)
    write(trial/'changed.csv',edits)
    limits.assess(a.initial,trial,a.jobs)
    publish_diagnostics(trial,dest)
    checked = {(ident(r),int(r['sample'])):r for r in read(trial/'limits-frames.csv')}
    branches=Counter()
    for r in comparison:
        check=checked.pop((ident(r),r['sample']),None)
        r['initial_branch']=check['branch'] if check else ''
        if check:
            branches[r['initial_branch']] += 1
    assert not checked
    # Reproduce the source-guide audit for the discarded one-cent reversals.
    crossings0 = [dict(r, dev10_change=r['initial_change'], dev10_c=r['initial_c']) for r in deltas
                  if r['initial_change']>0 and r['kind']=='excursion' and r['threshold']==1]
    write(trial/'stability-deltas.csv',crossings0)
    crossings.compare(a.initial,trial)
    additions = [{('initial_c' if k=='dev10_c' else k):v for k,v in r.items()}
                 for r in read(trial/'crossings.csv')]
    write(dest/'added-excursions.csv',additions)
    write(dest/'streams.csv', allstreams)
    write(dest/'frames.csv', comparison)
    write(dest/'crossings.csv', deltas)
    metadata = dict(dev9_core=CORE,initial_core=INITIAL,dev10_core=FINAL,
                    ordinary_starts=n,initial_changed=len(statuses),initial_edits=len(edits),
                    final_changed=sum(r['dev9']!=r['dev10'] for r in allstreams),
                    final_edits=sum(r['dev9_hz']!=r['dev10_hz'] for r in comparison),
                    initial_branch_counts=dict(branches))
    for field in ['step','excursion']:
        for threshold in [1,3,5]:
            examples = [r for r in deltas if r['kind']==field and r['threshold']==threshold]
            for v,k in [('initial','initial_change'),('final','net')]:
                metadata[f'{v}_{field}_{threshold}_net'] = sum(r[k]for r in examples)
    muted = []
    for i,(x,y) in enumerate(zip(read(a.initial/'compact/muted-streams.csv'),
                                 read(a.final/'compact/muted-streams.csv'),strict=True)):
        keys = ['id','rate','mode','align','pad','pcm','strobe','frames','supported','dev9_mono','dev9_over1','dev9_over3']
        assert all(x[k]==y[k] for k in keys)
        if x['changed']=='1' or y['changed']=='1':
            info={k:x[k]for k in keys}
            for s in ['mono','over1','over3']:
                info['initial_'+s]=x['dev10_'+s]
                info['dev10_'+s]=y['dev10_'+s]
            muted.append(info)
    assert i+1==864
    write(dest/'muted.csv',muted)
    metadata['muted_starts']=864
    metadata['muted_initial_changed']=sum(r['dev9_mono']!=r['initial_mono']for r in muted)
    metadata['muted_final_changed']=sum(r['dev9_mono']!=r['dev10_mono']for r in muted)
    for v,k in [('initial','initial'),('final','dev10')]:
        metadata['muted_'+v+'_one_cent_net'] = sum(int(r[k+'_over1'])-int(r['dev9_over1']) for r in muted)
    print(metadata,flush=True)
    (dest/'summary.json').write_text(json.dumps(metadata,indent=2)+'\n')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for k in ['initial','initial-app','base-app','final']:
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    gather(p.parse_args())
