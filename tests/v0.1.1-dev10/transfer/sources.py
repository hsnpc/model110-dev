"""Matched held-out source check for ocarina and harp. Retain failures in every arm."""
import argparse
from pathlib import Path
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev3/holdout'))
import capture as c
import score
import center

def select(audio):
    archive=ROOT/'validation'
    known=['v0.1.1-dev7/transfer/plans','v0.1.1-dev7/transfer/plateau/plan','v0.1.1-dev3/holdout/plan',
           'v0.1.1-dev7/real/streams', 'v0.1.1-dev2/reversals/plan','v0.1.1-dev2/reversals/confirm/plan',
           'v0.1.1-dev2/reversals/transfer/plan']
    src={r['id']:r['sha256'] for r in c.read(audio/'sources.csv')}
    used={src[z['id']]for n in known for z in c.read(archive/(n+'.csv')) if z['id'] in src}
    cat={r['id']:r for r in c.read(audio/'catalog.csv')}
    files=sorted(r['id'] for r in cat.values() if src[r['id']] not in used and r['instrument'] in ('Harp','Ocarina')
                 and not r['review'] and float(r['available_ms'])>=1198 and abs(float(r['ref_delta_c']))<25)
    assert len(used)==516 and len(files)==len({src[f] for f in files})==22
    plan=[]
    for i,name in enumerate(files):
        z=cat[name]
        for j,rate in enumerate((44100,48000)):
            ref=c.A4[(i+3*j)%8]
            off=c.DETUNE[(5*i+3*j+i//8)%8]
            amp=(1.,3.,5.,10.,20.,40.,10.,20.)[i%8]*(-1 if (i+j)%2 else 1)
            grid=ref*2**((int(z['midi'])-69)/12+off/1200)
            plan.append(dict(key=len(plan),id=name,family=z['family'],instrument=z['instrument'],
                             midi=z['midi'],upstream=src[name],clip_sha=z['clip_sha256'],ref=ref,off=off,
                             rate=rate,grid=grid,amp=amp,align=(5*i+4*j)%9,phase=((7*i+3*j)%17)/17,
                             voices=2+(i+j)%2,vib_rate=(1.9,2.27,2.63,3.1)[(i+2*j)%4],
                             spread=min(12.,1200*np.log2(1+(2.3+.38*((i+j)%6))/grid))))
    return plan,cat

def run(args):
    version=args.tag
    plan,cat=select(args.audio)
    folder=args.work/version
    folder.mkdir(parents=True,exist_ok=True)
    player=folder/'player'
    subprocess.run(['g++','-std=c++17','-O3','-I'+str(args.app/'app/src/main/cpp'),
                    ROOT/'tests/v0.1.1-dev2/reversals/jobs.cpp',args.core,'-pthread','-o',player],check=True)
    with ThreadPoolExecutor(args.jobs) as pool:
        streams=[]; traces={}
        for i,(part,block) in enumerate(pool.map(lambda r:c.collect(r,cat[r['id']],args,player),plan)):
            streams.extend(part)
            traces.update(block)
            if i%8==7: print(version,i+1,len(streams),flush=True)
    assert len(streams)==len(traces)==792
    c.save(folder/'identity.csv',[dict(tag=version,core=c.sha(args.core.read_bytes()),player=c.sha(player.read_bytes()))])
    c.save(folder/'plan.csv',plan)
    c.save(folder/'streams.csv',streams)
    np.savez_compressed(folder/'traces.npz',**traces)
    if version=='dev9':
        assert c.sha(args.core.read_bytes())==(ROOT/'validation/v0.1.1-dev9/build/native.sha256').read_text().split()[0]

def coverage(labels,version,x,amp):
    """Keep missing and remote values in the denominator on each reversal."""
    t,y,_,move,vib,_,partial,_,_,_=x
    np.testing.assert_array_equal(vib,np.zeros_like(vib))
    window=(t>=score.OBS_START)&(t<score.OBS_END)
    end=window&(t>=score.STOP+.1)
    support=abs(partial)<=50.
    missing=~np.isfinite(y)
    coarse=abs(y-move)>50.
    error=abs(y-move-partial)
    pos=np.flatnonzero(window)[-1]
    observed=dict(**labels,build=version,amp_c=amp)
    for prefix,mask in [('',window),('late_',end)]:
        for key,condition in [('scheduled',mask),('missing',missing),('coarse',coarse),
                              ('supported',support),('missing_supported',missing&support),
                              ('coarse_supported',coarse&support),('over50_spectral',support&(error>50.))]:
            observed[prefix+key]=int((mask&condition).sum())
    observed.update(last_ms=t[pos]*1000,imposed_c=move[pos],
                    pitch_c=y[pos] if np.isfinite(y[pos]) else '',
                    partial_c=move[pos]+partial[pos] if support[pos] else '')
    return observed

def compare(args):
    versions=['dev9'] if args.tag=='dev9' else ['dev9','dev10']
    out=args.out
    out.mkdir(parents=True,exist_ok=True)
    plan=c.read(args.work/'dev9/plan.csv')
    base=c.read(args.work/'dev9/streams.csv')
    reports=[]; identities=[]; edits=[]; summaries=[]; coverage_rows=[]
    for version in versions:
        folder=args.work/version
        assert c.read(folder/'plan.csv')==plan
        raw=score.load(folder)
        if version=='dev9':initial=raw
        identities.extend(c.read(folder/'identity.csv'))
        rows=[]
        for a,b in zip(base,c.read(folder/'streams.csv'),strict=True):
            for k in b:
                if k!='raw_sha':assert b[k]==a[k]
            r=plan[int(a['key'])]
            profile,path=a['mode'],a['path']
            prefix=a['key']+'_'+profile+'_'
            key=prefix+path
            x=raw[key]
            np.testing.assert_array_equal(np.delete(initial[key],1,axis=0),np.delete(x,1,axis=0))
            np.testing.assert_array_equal(np.isfinite(initial[key][1]),np.isfinite(x[1]))
            idx=np.flatnonzero(np.isfinite(x[1]) & (x[1]!=initial[key][1]))
            labels=dict(id=r['id'],key=r['key'],instrument=r['instrument'],rate=r['rate'],mode=profile,path=path)
            if path=='turn':coverage_rows.append(coverage(labels,version,x,float(r['amp'])))
            if version!='dev9':
                assert not len(idx) or b['raw_sha']!=a['raw_sha']
                for i in idx:
                    edits.append(dict(**labels,frame=i,ms=x[0,i]*1000,dev9=initial[key][1,i],dev10=x[1,i]))
            fixed=score.dry_reference(initial[prefix+'dry'],x[5])
            for guide,ref in [('fixed',fixed),('partial',x[6])]:
                metrics=score.score(x,ref,float(r['amp']),path)
                record=dict(**labels,build=version,guide=guide,changed=len(idx),pcm=b['pcm_sha'],
                            stream=b['raw_sha'],**metrics)
                if path in ['vibturn','beatturn']:
                    aux=center.center(x,initial[prefix+path[:-4]],float(r['amp']),'source')
                    record.update(control_count=aux['pairs'],control_error=aux['abs_sum'],control_hold5=aux['hold5'])
                else:record.update(control_count='',control_error='',control_hold5='')
                rows.append(record)
        reports.extend(rows)
        for source in ['Harp','Ocarina']:
            for path in c.PATHS:
                for guide in ('fixed','partial'):
                    group=[r for r in rows if r['instrument']==source and r['path']==path and r['guide']==guide]
                    main=score.aggregate(group)
                    q=dict(instrument=source,path=path,guide=guide,build=version,changed=sum(r['changed']for r in group),**main)
                    n=sum(r['control_count'] or 0 for r in group)
                    q['control_count']=n
                    q['control_mae']=sum(r['control_error'] for r in group)/n if n else ''
                    q['control_hold5']=sum(r['control_hold5'] for r in group) if n else ''
                    summaries.append(q)
    c.save(out/'plan.csv',plan)
    c.save(out/'builds.csv',identities)
    c.save(out/'summary.csv',summaries)
    assert len(coverage_rows)==132*len(versions)
    c.save(out/'turn-coverage.csv',coverage_rows)
    from compact import save
    save(out/'observations.csv.gz',reports)
    if edits:c.save(out/'changed.csv',edits)
    else:(out/'changed.csv').unlink(missing_ok=True)
    print('Additional harp and ocarina recordings',len({r['id'] for r in plan}),'streams per build',len(base),'changed readings',len(edits))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--tag',choices=['dev9','dev10'],required=True)
    for key in ('audio','work','out','app','core'):
        p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    p.add_argument('--score-only',action='store_true')
    args=p.parse_args()
    if not args.score_only:run(args)
    compare(args)
