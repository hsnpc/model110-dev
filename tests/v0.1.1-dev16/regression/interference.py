"""Report twelve non-overlapping interference panels against the frozen dev15 inventory."""
from pathlib import Path
import os,sys,gzip,hashlib,csv
from collections import defaultdict
import numpy as np
d=Path(os.environ['DEV'])
tests=d/'tests';old=d/'validation/v0.1.1-dev15/safety'
sys.path[:0]=[str(tests/f'v0.1.1-dev{n}/safety')for n in [15,14,13,12,11,10]]
from legacy import read,save,digest
import trough_scores,recorded_score,late_score,reversal_score,microsteps
w=Path('safety');o=Path('report/safety')
arms=('dev15','dev16')
inventory=[];edits=[];totals=[]
scope=[r for r in read(old/'inventory.csv')if r['arm']=='dev15']
if sys.argv[1:] and sys.argv[1]!='all':scope=[r for r in scope if r['panel'] in sys.argv[1:]]
def gather(panel,tag,raw,labels,fields):
    for label in labels:
        sections=defaultdict(list)
        for r in raw:sections[r[label] if label else 'all'].append(r)
        for name,group in sections.items():
            for k in fields.split():
                values=[float(r[k]) for r in group if str(r.get(k,''))!='']
                if not values:continue
                val=sum(values)
                if k.endswith('_ms'):val=np.median(values)
                totals.append(dict(panel=panel,division=label,group=name,metric=k,arm=tag,n=len(values),value=val))
def trace(panel,tag):
    path=o/panel
    if panel=='beats':
        folder=w/tag/'beats'
        raw=read(folder/'manifest.csv')
        frames=np.frombuffer(gzip.decompress((folder/'frames.f64.gz').read_bytes()),dtype='<f8').reshape(-1,30)
        a=np.split(frames,np.cumsum([int(r['frames']) for r in raw])[:-1])
        sha=lambda x:hashlib.sha256(x.tobytes()).hexdigest()
        gather(panel,tag,read(folder/'trials.csv'),['','path','balance'],
               'missing outside5 near_pairs step5 anchor_blank end_blank strict hit settle_ms exit hold1 paired_n paired_strict')
        return [(r['pcm_sha256'],r['stream_sha256'],sha(z[:,[0,1,3]]),sha(z[:,6:])) for r,z in zip(raw,a,strict=True)]
    if panel=='expanded':
        allrows=read(w/tag/'expanded.csv')
        gather(panel,tag,allrows,['window'],'missing positions over1 over5 pairs step1 step5 held1')
        raw=[r for r in allrows if r['window']=='full']
    elif panel in ('deep','trough'):
        raw=read(w/panel/(tag+'.csv'))
        detail=trough_scores.score(w/panel,tag)
        summary=trough_scores.summarize(detail)
        save(path/(tag+'-summary.csv'),summary)
        gather(panel,tag,[x for x in summary if x['split']=='all'],['arm'],
            'scheduled blank dip_n dip_pairs dip_over1 dip_step1 dip_step5 all_over1 all_step1 all_step5 tail_step1 arrivals delay_ms locked departed')
    elif panel=='recorded':
        raw=read(path/(tag+'.csv'))
        gather(panel,tag,raw,['','path'],'scheduled missing dip_pairs dip_step1 dip_step5 reverse1 reverse5 tail_loss matched_tail arrivals')
    elif panel=='late':
        raw=late_score.calculate(w/panel,tag)
        gather(panel,tag,raw,['','path'],'scheduled missing near_pairs near_step1 near_step5 after_pairs after_step1 after_step5 leg_pairs reverse1 reverse5')
    else:
        base=old if tag=='dev15' else o
        raw=read(base/panel/(tag+'.csv'))
        if panel=='reversal':
            detailed=reversal_score.trace(base/panel,tag)
            gather(panel,tag,detailed,['','path','dominant'],
                   'scheduled missing pairs switches hit opposed raw1 raw5 residual1 residual3 residual5 excursion1 excursion3 retreat3 retreat5')
        elif panel=='unisons':
            gather(panel,tag,raw,['shape'],'full_n full_lost full_pairs full_step1 full_step5 full_outside1 full_outside5 dip_pairs dip_step01 dip_step1 dip_step5 late_pairs late_step01 late_step1 late_step5 late_tv support error')
        elif panel in ('mirror','held'):
            gather(panel,tag,raw,['','shape','mirror'],'n missing outside1 outside5 late_pairs late_step01 late_step1 late_step5')
        elif panel=='fixed':
            gather(panel,tag,raw,['window'],'n missing pairs outside1 outside5 step01 step1 step5')
            raw=[r for r in raw if r['window']=='all']
        elif panel=='modulation':
            gather(panel,tag,raw,['window'],'n miss support abs_error negative01 ahead1 behind1 pairs back01 step01 step1 step5')
            raw=[r for r in raw if r['window']=='move']
    return [(r['pcm'],r.get('sha') or r['stream'],r['labels'],r.get('harmonics',r.get('rings',''))) for r in raw]
for r in scope:
    panel=r['panel'];path=o/panel;path.mkdir(parents=True,exist_ok=True)
    if panel=='recorded':recorded_score.compute(w/panel,path,arms)
    if panel in ('recorded','deep','trough'):microsteps.stationary(panel,w/panel,arms,path)
    a,b=[trace(panel,tag) for tag in arms]
    assert len(a)==len(b)==int(r['playbacks'])
    assert digest(x[0] for x in a)==digest(x[0] for x in b)==r['pcm'],panel
    assert digest(x[1] for x in a)==r['output'],panel
    changes=[sum(x[j]!=y[j] for x,y in zip(a,b,strict=True))for j in (1,2,3)]
    for i,(x,y) in enumerate(zip(a,b,strict=True)):
        if x!=y:edits.append(dict(panel=panel,index=i,pcm=x[0],dev15=x[1],dev16=y[1],labels=int(x[2]!=y[2]),rings=int(x[3]!=y[3])))
    inventory.append(dict(panel=panel,streams=len(a),pcm=r['pcm'],dev15=r['output'],dev16=digest(x[1]for x in b),changed=changes[0],labels=changes[1],rings=changes[2],combined=int(not a[0][3])))
    print(panel,len(a),changes,flush=True)
if len(scope)==12:assert sum(r['streams']for r in inventory)==9694
summary={}
for r in totals:
    k=tuple(r[x]for x in ('panel','division','group','metric'))
    s=summary.setdefault(k,dict(zip(('panel','division','group','metric'),k)))
    s[r['arm']+'_n']=r['n'];s[r['arm']]=r['value']
for r in summary.values():
    for arm in arms:r.setdefault(arm+'_n',0);r.setdefault(arm,'')
    r['delta']=r['dev16']-r['dev15'] if r['dev15']!=''and r['dev16']!='' else ''
save(o/'inventory.csv',inventory)
save(o/'summary.csv',list(summary.values()))
if edits:save(o/'edits.csv',edits)
if len(scope)==12:
    import shutil,subprocess,tempfile
    env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(tests/f'v0.1.1-dev{n}/safety')for n in [14,13,12,11,10])+os.pathsep+os.environ['PYTHONPATH'])
    for panel in ('mirror','held','vibrato'):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            if panel=='vibrato':
                suffix='.csv'
                cmd=[tests/'v0.1.1-dev15/safety/vibrato.py','score',folder,*arms]
                output='summary.csv'
            else:
                suffix='-frames.csv'
                cmd=[tests/'v0.1.1-dev13/safety/direction.py',folder,*arms]
                output='signed-response.csv'
            for tag,src in zip(arms,(old,o)):
                f=tag+suffix
                shutil.copyfile(src/panel/f,folder/f)
            subprocess.run([sys.executable,*cmd],check=True,env=env)
            shutil.copyfile(folder/output,o/panel/output)
