#!/usr/bin/env python3
"""Paired MONO motion, amplitude and interval checks, v0.0.14 to v0.0.15."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

import numpy as np

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
sys.path.insert(0, str(DEV/'tests/release14/motion'))
import report
import intervals
import harp
from report import check, read, rows, sha, load
from weak import compare as weak_compare
import ab
R10 = DEV/'tests/release10'
V = DEV/'validation/v014/motion'
PROTECTED = V/'protection'
EXPECTED = read(PROTECTED/'motion/summary.json')
M = load(R10/'motion/motion.py')
HISTORICAL = load(DEV/'tests/release14/motion/run.py')
HISTORICAL.OLD = PROTECTED
VERSIONS = ('v014','v015')


def copy_files(src, dst, files):
    dst.mkdir(parents=True,exist_ok=True)
    for f in files:
        shutil.copyfile(src/f,dst/f)


def ref(name):
    if name=='recorded':
        return PROTECTED/'motion/recorded'
    return M.MOTION/(name+'009')


def source_hashes(app):
    return {str(p.relative_to(app)):sha(p) for p in sorted((app/'app/src/main/cpp').rglob('*'))
            if p.suffix in ('.hpp','.cpp','.cmake')}


def identity(app, build):
    return dict(core_sha256=sha(build/'core.a'),play_sha256=sha(build/'play'),
                driver_sha256=sha(DEV/'tests/real/play.cpp'),sources=source_hashes(app))


def verify_reference(args):
    run=read(PROTECTED/'run.json')
    old=identity(args.old_app,args.old_build)
    check((old['core_sha256'],old['play_sha256'],old['driver_sha256'])==
          (run['v014_core'],run['v014_play'],run['driver']),'Rebuild the frozen v014 host driver')
    for name,digest in read(PROTECTED/'motion/synthetic/run.json')['sources'].items():
        check(sha(args.old_app/'app/src/main/cpp'/name)==digest,name)
    for name in M.PANELS:
        report.legacy.check_trace(ref(name)/'frames.csv.gz',EXPECTED['motion'][name])
        if name in ('synthetic','beat-holdout'):
            for key in ('trials.csv','rings.csv'):
                check(sha(ref(name)/key)==sha(PROTECTED/'motion'/name/key),key)
    return old


def batch_driver(build, jobs, app, work):
    dst=work/'jobs'
    dst.mkdir()
    for name in ('core.a','play'):
        (dst/name).symlink_to(build/name)
    copy_files(jobs.parent,dst,['jobs.cpp'])
    subprocess.run([os.getenv('CXX','g++'),'-O3','-std=c++17','-Wall','-Wextra','-Werror',
                    '-I'+str(app/'app/src/main/cpp'),dst/'jobs.cpp',dst/'core.a','-pthread',
                    '-o',dst/'jobs'],check=True)
    return dst


def measure(name, a):
    d=a.work/name
    if name=='recorded':
        M.run(M.REC/'run.py','--corpus',a.audio,'--play',a.build/'play','--out',d)
    else:
        script={'synthetic':'run.py','beat-holdout':'beat_holdout.py','overlap':'overlap.py'}[name]
        M.run(M.SYN/script,'--app-root',a.app,'--core-lib',a.build/'core.a','--out',d)


def synthetic_slice(a,index):
    """Run a contiguous range using the original generator's case selection."""
    plan=rows(ref('synthetic')/'plan.csv')
    start=len(plan)*index//a.split
    end=len(plan)*(index+1)//a.split
    selection=a.work/f'cases-{index}.txt'
    selection.write_text(''.join(r['id']+'\n' for r in plan[start:end]))
    d=a.work/f'slice-{index}'
    M.run(M.SYN/'run.py','--app-root',a.app,'--core-lib',a.build/'core.a',
          '--out',d,'--ids',selection)
    check(rows(d/'plan.csv')==plan[start:end],index)


def merge_synthetic(a):
    """Restore the original plan order. Keep one header per file."""
    dst=a.work/'synthetic'
    dst.mkdir()
    parts=[a.work/f'slice-{i}' for i in range(a.split)]
    for filename,opener in (('frames.csv.gz',gzip.open),('plan.csv',open)):
        with opener(dst/filename,'wb') as out:
            for i,part in enumerate(parts):
                with opener(part/filename,'rb') as source:
                    head=source.readline()
                    if i==0:
                        header=head
                        out.write(head)
                    check(head==header,filename)
                    shutil.copyfileobj(source,out)
    check(sha(dst/'plan.csv')==sha(ref('synthetic')/'plan.csv'),'case order')
    meta=read(parts[0]/'run.json')
    total=0
    for part in parts:
        row=read(part/'run.json')
        total+=row['trials']
        check(dict(row,trials=meta['trials'])==meta,part)
    check(total==M.PANELS['synthetic'],'synthetic count')
    M.save(dst/'run.json',dict(meta,trials=total))


def score_panel(a,name):
    src=a.work/name
    old=a.work/('prev-'+name)
    dst=a.out/name
    dst.mkdir()
    shutil.copytree(ref(name),old)
    if name=='recorded':
        M.run(M.REC/'compare.py',old,src)
        M.run(M.REC/'response.py',old,src)
        keep=['paired-summary.csv','paired-trials.csv','frame-integrity.json','response.csv',
              'response-summary.csv','paired-response.csv','summary.csv']
        check(sha(old/'response.csv')==sha(ref(name)/'response.csv'),'baseline response')
    elif name=='overlap':
        M.run(M.SYN/'overlap.py','--compare',old,src,'--out',dst/'paired.csv')
        keep=[]
    else:
        if name=='synthetic':
            M.run(M.SYN/'score.py',old,src,'--out',dst)
        else:
            M.run(M.SYN/'beat_holdout.py','--compare',old,src,'--out',dst)
        check(sha(src/'plan.csv')==sha(ref(name)/'plan.csv'),name)
        keep=['rings.csv']
    keep+=['trials.csv','run.json']
    if M.stamp(src/'frames.csv.gz')!=M.stamp(old/'frames.csv.gz'):
        keep+=['frames.csv.gz']
    copy_files(src,dst,keep)


def interval_summary(folder):
    previous=V/'intervals/v014'
    data=read(folder/'capture.json')
    archived=read(previous/'capture.json')
    check(archived['driver_sha256']==data['driver_sha256'] and
          archived['inputs_sha256']==data['inputs_sha256'],'interval inputs')
    now=folder if (folder/'frames.csv.gz').exists() else previous
    check(data['frames_sha256']==read(now/'capture.json')['frames_sha256'],'interval export')
    records=[]
    for (x,p),(y,q) in zip(intervals.load(previous),intervals.load(now),strict=True):
        check(x==y,x)
        line={k:x[k] for k in ('case','profile','kind','a4','change_c','timbre')}
        for v,d in zip(VERSIONS,(p,q)):
            line.update({v+'_'+k:f for k,f in d.items()})
        records.append(line)
    summary=[]
    for profile in intervals.PROFILES:
        for scene in ('switch','600-800','semitone','octave','repeat','swell','swell3'):
            def selected(r):
                size=abs(int(r['change_c']))
                return r['kind']==scene or (scene=='600-800' and 600<=size<=800) or \
                    (scene=='semitone' and size==100) or (scene=='octave' and size==1200)
            sub=[r for r in records if r['profile']==profile and selected(r)]
            result=dict(profile=profile,scene=scene,trials=len(sub))
            for key in ('hit','quick','endpoint','reverted','late_other_run','late_blank_run',
                        'octave_run','other','blank','previous'):
                va,vb=[[r[v+'_'+key]for r in sub]for v in VERSIONS]
                result[key+'_14']=sum(va)
                result[key+'_15']=sum(vb)
                result[key+'_up']=sum(y>x for x,y in zip(va,vb))
                result[key+'_down']=sum(x>y for x,y in zip(va,vb))
            delta=[r['v015_hit_ms']-r['v014_hit_ms'] for r in sub if r['v015_hit'] and r['v014_hit']]
            result.update(common=len(delta),earlier_gt_24ms=sum(int(d< -24) for d in delta),
                          later_gt_24ms=sum(int(d>24) for d in delta))
            summary.append(result)
    return records,summary


def harp_summary(folder):
    clock=harp.Trial('2603','standard',256).clock()
    bands,delays,counts=[],[],[]
    for path,tag in zip((V/'harp',folder),VERSIONS):
        target=path/(tag+'.csv.gz')
        if not target.exists():
            target=V/'harp/v014.csv.gz'
        raw=gzip.decompress(target.read_bytes())
        check(hashlib.sha256(raw).hexdigest()==read(path/(tag+'.json'))['frames_sha256'],tag)
        data=np.loadtxt(io.BytesIO(raw),delimiter=',',skiprows=1)
        check(data.shape==(len(clock),20) and np.isfinite(data).all(),'Harmonic records')
        np.testing.assert_array_equal(data[:,0],harp.HOP*np.arange(1,len(clock)+1))
        if tag=='v014':
            baseline=data
        counts.append(dict(variant=tag,hops=len(data),voicing_changes=int(sum(data[:,1]!=baseline[:,1])),
                           hz_changes=int(sum(data[:,2]!=baseline[:,2])),
                           band_record_changes=int(np.any(data[:,4:]!=baseline[:,4:],axis=1).sum())))
        bands.extend(harp.summarize(data,tag,clock))
        for turn in harp.TURNS:
            result=harp.timing(clock,data[:,2],turn)
            row=dict(variant=tag,turn=turn['turn'],cross_s=int(turn['cross_tick'])/48000,
                     mono_ms=result['delay_ms'],mono_reversal=result['reversal'])
            for i in range(4):
                row[f'h{i+1}_ms']=harp.timing(clock,data[:,4+4*i]/(i+1),turn)['delay_ms']
            delays.append(row)
    return bands,delays,counts


def extra_panels(name,a):
    dest=a.out/name
    dest.mkdir(exist_ok=True)
    if name in ('transitions','thirds'):
        getattr(HISTORICAL,name)(a,dest)
        return
    if name=='beat3':
        M.run(R10/'beat3/check.py','--manifest',R10/'beat3/manifest.json',
              '--play',a.build/'play','--output',dest/'v015.csv')
    if name=='bass':
        for prefix,script in [('', 'compare.py'),('entry-', 'entry.py')]:
            M.run(R10/'bass'/script,'--play',a.build/'play','--out',dest/(prefix+'v015.csv'))
    if name=='output':
        checker=load(R10/'output/check.py')
        with TemporaryDirectory() as tmp:
            old,x=checker.probe(a.old_app,a.old_build,Path(tmp))
            new,y=checker.probe(a.app,a.build,Path(tmp))
        check(x==read(PROTECTED/'output/comparison.json')['v014'],'v014 output probe')
        check(old.keys()==new.keys() and x['reset_equal']==y['reset_equal'],'reset or frame count')
        checks={}
        for mode in ('live','locked','preset','pickup'):
            keys=[k for k in new if k[1]==mode]
            changed=[k for k in keys if old[k]!=new[k]]
            checks[mode]=dict(frames=len(keys),changed=len(changed),
                              references_changed=sorted({int(new[k][1]) for k in changed}))
        M.save(dest/'comparison.json',dict(v014=x,v015=y,checks=checks))


def replay(a):
    old=verify_reference(a)
    before=identity(a.app,a.build)
    a.out.mkdir(exist_ok=True,parents=True)
    a.work.mkdir(exist_ok=True,parents=True)
    check(not any(a.work.iterdir()) and not any(a.out.iterdir()),'Choose fresh work and result folders')
    batch=batch_driver(a.build,a.jobs,a.app,a.work)
    def run(name):
        start=monotonic()
        print('Start',name,flush=True)
        if isinstance(name,int):
            synthetic_slice(a,name)
        elif name in M.PANELS:
            measure(name,a)
            score_panel(a,name)
        elif name=='weak':
            if a.weak_reference:
                copy_files(a.weak_reference,a.out/name,['v014.csv','v014-identity.csv'])
                check(rows(a.out/name/'v014-identity.csv')[0]['core_sha256']==old['core_sha256'],'weak reference')
            for app,build,tag in ((a.old_app,a.old_build,'v014'),(a.app,a.build,'v015')):
                if a.weak_reference and tag=='v014':continue
                M.run(HERE/'weak.py','--app',app,'--jobs',a.jobs,'--objects',build/'core.a',
                      '--pcm',a.pcm94,'--out',a.out/name,'--tag',tag)
        elif name=='intervals':
            intervals.capture(batch,a.app/'app/src/main/cpp',a.out/name)
            close=read(a.out/name/'capture.json')['frames_sha256']==read(V/'intervals/v014/capture.json')['frames_sha256']
            if close:
                (a.out/name/'frames.csv.gz').unlink()
        elif name=='harp':
            harp.capture(a.app,a.build,a.pcm3,a.out/name,'v015')
            if read(a.out/name/'v015.json')['frames_sha256']==read(V/'harp/v014.json')['frames_sha256']:
                (a.out/name/'v015.csv.gz').unlink()
        else:
            extra_panels(name,a)
        print('Done',name,round(monotonic()-start,2),flush=True)

    names=('weak','synthetic','recorded','intervals','harp','beat-holdout','overlap',
           'transitions','thirds','beat3','bass','output')
    tasks=('recorded',*range(a.split),'weak',*names[3:]) if a.split>1 else names
    with ThreadPoolExecutor(a.workers) as pool:
        list(pool.map(run,tasks))
    if a.split>1:
        merge_synthetic(a)
        score_panel(a,'synthetic')
    check(before==identity(a.app,a.build),'build changed during capture')
    M.save(a.out/'identity.json',dict(v014=old,v015=before,batch_driver=sha(a.jobs),panels=names))
    score(a.out,a.out)


def renamed(x):
    if isinstance(x,dict):
        return {key.replace('v010','v014').replace('v011','v015'):renamed(v) for key,v in x.items()}
    return x


def motion_summary(folder,provenance):
    info={}
    for name,count in M.PANELS.items():
        base=ref(name)
        dst=folder/name
        trace=dst/'frames.csv.gz'
        trace=trace if trace.exists() else base/'frames.csv.gz'
        detail=M.stamp(trace)
        old=M.stamp(base/'frames.csv.gz')
        report.legacy.check_trace(base/'frames.csv.gz',EXPECTED['motion'][name])
        check(detail['frames']==old['frames'],name)
        actual=read(dst/'run.json')
        source=read(PROTECTED/'motion'/name/'run.json')
        key='play_sha256' if name=='recorded' else 'core_sha256'
        check(provenance['v015'][key]==actual[key],name)
        for k,v in source.items():
            if k.endswith('sha256') and k!=key:
                check(v==actual[k],name+' '+k)
        check(len(rows(dst/'trials.csv'))==count,name)
        record=dict(trials=count,identical_frame_csv=old==detail,**detail)
        info[name]=dict(trace=record)
        if name in ('synthetic','beat-holdout'):
            info[name].update(renamed(report.legacy.controlled(dst,name,record)))
        elif name=='overlap':
            for tag,source in zip(VERSIONS,(base,dst)):
                info[name][tag]=report.legacy.totals(rows(source/'trials.csv'),
                                                      'successor_acquired missing_frames ghost_frames late_new_frames')
        else:
            info[name]['frame_changes']=read(dst/'frame-integrity.json')
            for tag,source in zip(VERSIONS,(base,dst)):
                row=report.legacy.totals(rows(source/'trials.csv'),
                                         'post_missing post_wrong post_octave post_double_octave post_valid_pairs')
                rr=rows(source/'response-summary.csv')
                for k in ('scaled_settled','scaled_settle_p50_ms','midpoint_3_frames','midpoint_3_p50_ms','midpoint_3_p90_ms'):
                    row[k]=float(rr[0][k])
                row['fine_settled']=sum(int(r['scaled_settled']) for r in rr if r['group']=='path' and r['label']=='fine')
                row['treble_settled']=sum(int(r['scaled_settled']) for r in rr if r['group']=='band' and r['label'] in ('C6-B6','C7-C8'))
                info[name][tag]=row
        if name in ('synthetic','recorded'):
            filename='trials.csv' if name=='synthetic' else 'response.csv'
            l,r=rows(base/filename),rows(dst/filename)
            keys=['id'] if name=='synthetic' else ['id','mode','path']
            check(all(all(x[k]==y[k]for k in keys)for x,y in zip(l,r,strict=True)),name)
            delays=('midpoint_delay_ms','settle1c_ms') if name=='synthetic' else (
                'three_frame_midpoint_delay_ms','scaled_settle_delay_ms')
            info[name]['paired_delays']={k:report.matched(l,r,k)for k in delays}
    return info


def score(folder,dest):
    dest.mkdir(exist_ok=True,parents=True)
    meta=read(folder/'identity.json')
    result=motion_summary(folder,meta)
    interval=folder/'intervals'
    check(read(interval/'capture.json')['core_sha256']==meta['v015']['core_sha256'],'interval build')
    check(sha(interval/'inputs.csv')==sha(V/'intervals/v014/inputs.csv'),'interval inputs')
    records,summary=interval_summary(interval)
    intervals.write(dest/'intervals-paired.csv',records)
    intervals.write(dest/'intervals.csv',summary)
    result['intervals']=[r for r in summary if r['scene']in ('switch','600-800')]
    check(read(folder/'harp/v015.json')['core_sha256']==meta['v015']['core_sha256'],'harp build')
    bands,times,counts=harp_summary(folder/'harp')
    for key,values in [('bands',bands),('crossings',times)]:
        harp.save(dest/(key+'.csv'),values)
        old=lambda f:[r for r in rows(f/(key+'.csv')) if r['variant']=='v014']
        check(old(dest)==old(V/'harp'),key)
    result['harp']=counts
    result['transitions']=read(folder/'transitions/paired.json')
    for tag in VERSIONS:
        weak=rows(folder/'weak'/(tag+'-identity.csv'))[0]
        check(not weak['extra_objects'] and weak['core_sha256']==meta[tag]['core_sha256'],'weak build')
    wbase=rows(folder/'weak/v014-identity.csv')[0]
    check(all(wbase[k]==weak[k]for k in ('driver_sha256','video_pcm_sha256')),'weak controls')
    with TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        copy_files(folder/'weak',tmp,['v014.csv','v015.csv'])
        weak_compare(tmp,'v015')
        shutil.copyfile(tmp/'summary.csv',dest/'weak.csv')
    result['weak']=rows(dest/'weak.csv')
    for label in ('main','holdout'):
        d=Path('thirds')/label
        provenance=read(folder/d/'identity.json')
        check(provenance['play_sha256']==meta['v015']['play_sha256'],label)
        check(provenance['pcm_manifest_sha256']==read(PROTECTED/d/'identity.json')['pcm_manifest_sha256'],label)
        old,new=[rows(p/d/'trials.csv') for p in (PROTECTED,folder)]
        result['thirds_'+label]=renamed(report.legacy.by_group(old,new,'expected','output_sha256',
                                         'hit late_hit correct_frames wrong_frames missing_frames'))
    beat=load(R10/'beat3/compare.py')
    comparison=beat.compare(beat.load(PROTECTED/'beat3/v014.csv'),beat.load(folder/'beat3/v015.csv'))
    for group in comparison.values():
        group.update(v014=group.pop('v009'),v015=group.pop('candidate'))
    result['beat3']=comparison
    for label,prefix in [('bass',''),('bass_entry','entry-')]:
        old,new=[rows(p/'bass'/(prefix+tag+'.csv')) for p,tag in zip((PROTECTED,folder),VERSIONS)]
        for x,y in zip(old,new,strict=True):
            check(all(x[k]==y[k]for k in ['low_hz','rate','mode','scene','target']),label)
        result[label]=renamed(report.legacy.by_group(old,new,'target','digest',
                                                   'acquired correct wrong missing'))
    result['output']=read(folder/'output/comparison.json')
    M.save(dest/'summary.json',result)


def check_archive(folder,app=None):
    metadata=read(folder/'identity.json')
    new=metadata['v015']
    for name in ('synthetic','beat-holdout','overlap'):
        info=read(folder/name/'run.json')
        for key,digest in info['sources'].items():
            check(new['sources']['app/src/main/cpp/'+key]==digest,name+' '+key)
    if app:
        check(source_hashes(app)==new['sources'],'The supplied app has different native sources.')
    if (folder/'baseline.json').exists():
        confirmed=read(folder/'baseline.json')
        for name in M.PANELS:
            check(confirmed[name]==M.stamp(ref(name)/'frames.csv.gz'),name)
        check(confirmed['intervals']==read(V/'intervals/v014/capture.json'),'interval reference')
        check(confirmed['harp']==read(V/'harp/v014.json'),'harp reference')
    if (folder/'ab').exists():
        for tag in VERSIONS:
            record=rows(folder/'ab'/(tag+'-identity.csv'))[0]
            check(record['core_sha256']==metadata[tag]['core_sha256'],'A-flat build')
            check(record['driver_sha256']==rows(folder/'weak'/(tag+'-identity.csv'))[0]['driver_sha256'],
                  'A-flat driver')
        derived=[{k:str(v) for k,v in row.items()} for row in ab.compare(folder/'ab')]
        check(derived==rows(folder/'ab/summary.csv'),'A-flat summary')
    with TemporaryDirectory() as tmp:
        work=Path(tmp)
        score(folder,work)
        for f in work.iterdir():
            check(sha(f)==sha(folder/f.name),f.name)
        for name in M.PANELS:
            if name=='overlap':continue
            side=work/name
            old,now=side/'old',side/'new'
            shutil.copytree(ref(name),old)
            shutil.copytree(ref(name),now)
            shutil.copytree(folder/name,now,dirs_exist_ok=True)
            if name=='recorded':
                M.run(M.REC/'response.py',old,now)
                outputs=['response-summary.csv','response.csv','paired-response.csv']
            else:
                M.run(M.SYN/'score.py',now)
                outputs=['trials.csv','rings.csv']
            for key in outputs:
                check(sha(now/key)==sha(folder/name/key),name+'/'+key)
    print('Reproduced response tables, interval and band scores and summary.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check', type=Path)
    p.add_argument('--workers',type=int,default=2,choices=range(1,17))
    p.add_argument('--split',type=int,default=1,choices=range(1,17),
                   help='Number of contiguous synthetic case ranges to replay')
    for key in ('app','build','old-app','old-build','jobs','pcm94','pcm3','work','out','audio','weak-reference'):
        p.add_argument('--'+key, type=lambda f:Path(f).resolve())
    a=p.parse_args()
    if not __debug__:
        p.error('Enable assertions for replay and validation.')
    if a.check:
        check_archive(a.check.resolve(),a.app)
    else:
        for arg,value in vars(a).items():
            if value is None and arg not in ('check','weak_reference'):
                p.error('Provide --'+arg.replace('_','-')+' for native capture')
        replay(a)
