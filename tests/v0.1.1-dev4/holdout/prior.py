"""Reconstruct the dev3 reserve panel and compare against the same protocol."""
import argparse
import io
from collections import defaultdict
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np

from pair import savegz
from trials import DEV, PROFILES, read, save, sha
import capture
import center
import holdout_pair as hp
import score
import troughs

STORED = DEV/'validation/v0.1.1-dev3/holdout'


def reconstruct(work,check=None):
    work.mkdir(parents=True,exist_ok=True)
    obs=score.load(STORED)
    assert len(obs)==2646
    for row in read(STORED/'changed-frames.csv'):
        index=int(row['idx'])
        y=obs['_'.join(row[k] for k in ['key','mode','path'])]
        for i,k3 in [(1,'dev3'),(2,'target3'),(7,'rms3')]:
            y[i,index] = float(row[k3] or 'nan')
    np.savez_compressed(work/'traces.npz',**obs)
    for file in ('streams.csv','build.csv'):
        shutil.copyfile(STORED/('dev3-'+file),work/file)
    shutil.copyfile(STORED/'plan.csv',work/'plan.csv')
    if check:
        for name in ('plan.csv','streams.csv','build.csv'):
            assert (work/name).read_bytes()==(check/name).read_bytes()
        direct=score.load(check)
        for key in obs:
            np.testing.assert_array_equal(obs[key],direct[key])
    assert sha(Path(capture.__file__).read_bytes()) == read(work/'build.csv')[0]['generator']
    print('Verified',len(obs),'stored dev3 streams')


def pilot(args):
    # Exercise only the 18 affected oscillator-on-recording inputs.
    args.work.mkdir(parents=True,exist_ok=True)
    exe=args.work/'player'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(args.app/'app/src/main/cpp'),
                    DEV/'tests/v0.1.1-dev2/reversals/jobs.cpp',args.core,'-pthread','-o',exe],check=True)
    seen=defaultdict(set)
    for r in read(STORED/'changed-frames.csv'):
        seen[int(r['key'])].add((r['mode'],r['path']))
    hashes={(int(x['key']),x['mode'],x['path']):x for x in read(STORED/'dev3-streams.csv')}
    plan,catalog=capture.schedule(args.audio)
    scores=[]
    with np.load(args.base/'traces.npz') as obs:
        for idx,subset in seen.items():
            row=plan[idx]
            cases,_,_=capture.render(row,catalog[row['id']],args.audio)
            for mode,path in sorted(subset):
                spec=hashes[idx,mode,path]
                pad=int(spec['pad'])
                rate=row['rate']
                data=bytes(4*pad)+cases[path][0].tobytes()
                assert sha(data)==spec['pcm_sha']
                file=args.work/'sample.f32'
                file.write_bytes(data)
                job=f"{rate} {row['ref']} {mode} mic\t{file}\n"
                raw=subprocess.check_output([exe],input=job.encode()).strip()
                file.unlink()
                a=np.loadtxt(io.BytesIO(raw),delimiter=',',skiprows=1)
                prefix=f'{idx}_{mode}_'
                x=obs[prefix+path]
                y=x.copy()
                y[1,:]=np.nan
                ok=a[:,1]==1
                y[1,ok]=1200*np.log2(a[ok,2]/row['grid'])
                y[2]=a[:,3]
                y[7]=a[:,5]
                np.testing.assert_array_equal(x[0],(a[:,0]-pad)/rate-capture.LEAD)
                dry=obs[prefix+'dry']
                changed=~hp.same(x[1],y[1])
                assert not changed.any() or sha(raw)!=spec['raw_sha']
                ref=score.dry_reference(dry,x[5])
                z=dict(key=idx,id=row['id'],mode=mode,path=path,changed=changed.sum(),
                       prior=spec['raw_sha'],candidate=sha(raw),core=sha(args.core.read_bytes()))
                for name,stream in [('3',x),('4',y)]:
                    m=score.score(stream,ref,row['amp'],path)
                    n=score.score(stream,x[6],row['amp'],path)
                    z['partial'+name]=n['abs_sum']
                    for k in ('pairs','abs_sum','opposed','step5','hold5'):
                        z[k+name]=m[k]
                scores.append(z)
    save(args.work/'pilot.csv',scores)
    for idx in seen:
        items=[r for r in scores if r['key']==idx]
        print(idx,items[0]['id'],'changes',sum(r['changed'] for r in items),
              'deltas',[(k,round(sum(r[k+'4']-r[k+'3'] for r in items),3))
                       for k in ['pairs','abs_sum','partial','opposed','step5','hold5']])


def versioned(row):
    def field(k):
        return k[:-1]+{'2':'3','3':'4'}[k[-1]] if k[-1] in '23' else k
    return {field(k):v for k,v in row.items()}


def compare(base,new,out):
    out.mkdir(parents=True,exist_ok=True)
    a,b=score.load(base),score.load(new)
    plan=read(base/'plan.csv')
    streams=list(hp.check_inputs(base,new))
    assert list(a)==list(b)
    old=score.evaluate(plan,a,a)
    cur=score.evaluate(plan,b,a)
    paired=[hp.keyed(x,y) for x,y in zip(old,cur,strict=True)]
    changes,diffs=[],[]
    for z in streams:
        r=plan[int(z['key'])]
        prefix=z['key']+'_'+z['mode']+'_'
        key=prefix+z['path']
        diff,edits=hp.frame_comparison(r,z,a[key],b[key],a[prefix+'dry'])
        diffs.append(diff)
        changes.extend(edits)
    def export(file,rows):
        (savegz if file.endswith('.gz') else save)(out/file,[versioned(r) for r in rows])
    if changes:
        export('changes.csv',changes)
    elif (out/'changes.csv').exists():
        (out/'changes.csv').unlink()
    report=hp.stats(paired,diffs)
    export('comparison.csv',report)
    export('streams.csv.gz',streams)
    export('frames.csv.gz',diffs)
    savegz(out/'paired.csv.gz',paired)
    for version,items in [('dev3',old),('dev4',cur)]:
        save(out/(version+'-summary.csv'),score.summary(items))
        savegz(out/(version+'.csv.gz'),items)
    centers=center.paired(center.evaluate(plan,a,a),center.evaluate(plan,b,a))
    export('centers.csv.gz',centers)
    export('center-summary.csv',center.summarize(centers))
    dips=troughs.evaluate(plan,a,b)
    export('minima.csv.gz',dips)
    export('minimum-summary.csv',troughs.summarize(dips))
    save(out/'builds.csv',[dict(version=v,**read(p/'build.csv')[0]) for v,p in [('dev3',base),('dev4',new)]])
    for row in report:
        if row['family']=='ALL':
            print(*(row[k] for k in ('panel path streams_changed changed target lost gained shared_mae2 '
                                     'shared_mae3 loss_strict loss_hold5 loss_excursions').split()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('step',choices=['restore','pilot','compare'])
    p.add_argument('--base',type=Path,required=True)
    for option in ('new','out','work','app','core','audio','check'):
        p.add_argument('--'+option,type=Path)
    q=p.parse_args()
    if q.step=='restore':
        reconstruct(q.base,q.check)
    elif q.step=='pilot':
        pilot(q)
    else:
        compare(q.base,q.new,q.out)
