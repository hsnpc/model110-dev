"""Re-key the frozen legacy harness outputs to dev3 and dev4 and check every control."""
import argparse,csv,gzip,hashlib,sys,shutil,json
from pathlib import Path
from collections import defaultdict
import numpy as np
HERE=Path(__file__).resolve().parent
DEV=HERE.parents[1]
# The replay script uses "dev2" for whichever build is passed as its candidate.
# Re-map the paired data to the actual engine tags on export.
import os
arch=Path(os.environ['BASE_RUN'])
BASE=arch/'results'
published=DEV/'validation/v0.1.1-dev3'

def read(p):
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:return list(csv.DictReader(f))
def save(p,rows):
    if not rows:return
    with p.open('w') as f:
        w=csv.DictWriter(f,rows[0].keys(),lineterminator='\n')
        w.writeheader();w.writerows(rows)
    head, *content=p.read_text().splitlines()
    header=head.replace("dev3","dev4").replace("dev2","dev3")
    p.write_text("\n".join([header,*content])+"\n")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def compare(o,records,metrics,grouping):
    summary=[]
    for by in ('all',*grouping):
        for value in sorted(set(a[by] if by!='all' else 'all' for a,b in records)):
            data=[(a,b) for a,b in records if by=='all' or a[by]==value]
            for key in metrics:
                valid=[(float(a[key]),float(b[key])) for a,b in data if a[key] and b[key]]
                if not valid:continue
                x,y=np.array(valid).T
                timing=key.endswith('_ms') or key=='ms'
                op=np.median if timing else np.sum
                summary.append(dict(by=by,value=value,metric=key,n=len(data),paired=len(x),
                    dev2=round(op(x),6),dev3=round(op(y),6),more=sum(y>x),less=sum(x>y),
                    gained_coverage=sum(not a[key] and bool(b[key]) for a,b in data),
                    lost_coverage=sum(bool(a[key]) and not b[key] for a,b in data)))
    save(o,summary)

def cont(folder,out):
    old=BASE/'continuity'
    rows=[]
    groups=defaultdict(dict)
    for tag,root in [('dev2',old),('dev3',folder)]:
        for z in read(root/'changed.csv'):
            groups[z['scene'],z['seed'],z['mode'],int(z['frame'])][tag]=z
    changes=[]
    for key,by in groups.items():
        z=next(iter(by.values()))
        left=by['dev2']['now'] if 'dev2' in by else z['prev']
        right=by['dev3']['now'] if 'dev3' in by else z['prev']
        if left==right:continue
        changes.append(dict(scene=key[0],seed=key[1],mode=key[2],frame=key[3],seconds=z['seconds'],dev2=left,dev3=right))
    save(out/'changed.csv',changes)
    for a,b in zip(read(old/'candidate.csv'),read(folder/'candidate.csv'),strict=True):
        assert tuple(a[k] for k in list(a)[:8])==tuple(b[k] for k in list(b)[:8])
        assert a['rows']==b['rows'] and a['post_missing']==b['post_missing'] and a['post_wrong']==b['post_wrong']
        if a['scene']!='waver': assert a==b
        rows.append(dict(**{k:a[k] for k in list(a)[:8]},frames=a['rows'],dev2=a['stream'],dev3=b['stream']))
    assert len(rows)==612 and all(r['scene']=='waver' for r in changes)
    save(out/'streams.csv',rows)
    assert read(old/'interrupt.csv')==read(folder/'interrupt.csv')
    assert read(old/'reset-dev2.csv')==read(folder/'reset-dev2.csv')
    checks=[]
    for f in ['interrupt.csv','reset-dev2.csv']:
        checks.append(dict(file=f,dev2=sha(old/f),dev3=sha(folder/f),rows=len(read(old/f))))
    save(out/'controls.csv',checks)
    shifts=[]
    for a,b in zip(read(old/'modulation-summary.csv'),read(folder/'modulation-summary.csv'),strict=True):
        assert list(a.values())[:5]==list(b.values())[:5]
        shifts.append(dict(**{k:a[k] for k in list(a)[:5]},
            **{k.replace('dev2',v):z[k] for k in a if k.startswith('dev2_') for v,z in [('dev2',a),('dev3',b)]}))
    save(out/'modulation.csv',shifts)
    print('continuity',len(rows),len(changes),sum(r['dev2']!=r['dev3'] for r in rows),'interruptions unchanged')

def short(folder,out):
    old=BASE/'short'
    import short_fixed
    fixed=folder.parent/'fixed-short'
    short_fixed.run(folder,fixed)
    for file in ('dry-changes.csv','own-deltas.csv'):
        if (fixed/file).exists():shutil.copyfile(fixed/file,out/file)
    folder=fixed
    data=[]; rows=[]
    fields=('hit3','held','held_1','held_5','later_loss','last3','end_paired','end_ok','end_blank',
        'end_over5','settle_ms','spectral_n','spectral_blank','spectral_1','spectral_5','spectral_50',
        'post_missing','post_wrong','post_octave','post_double_octave')
    for a,b in zip(read(old/'paired.csv'),read(folder/'paired.csv'),strict=True):
        keys=list(a)[:9]
        assert all(a[k]==b[k] for k in keys) and b['changed_controls']=='0'
        ax,bx=({**{k:r[k] for k in keys},**{k:r[k+'_2'] for k in fields}} for r in (a,b))
        data.append((ax,bx))
        rows.append(dict(**{k:a[k] for k in keys},**{k+'_'+v:r[k] for k in fields for v,r in [('dev2',ax),('dev3',bx)]}))
    assert len(rows)==738
    diffs=[]
    for a,b in zip(read(old/'frames.csv.gz'),read(folder/'frames.csv.gz'),strict=True):
        if a==b:continue
        assert all(a[k]==b[k] for k in a if k!='warped_c')
        diffs.append(dict(id=a['id'],mode=a['mode'],path=a['path'],t_s=a['t_s'],dev2=a['warped_c'],dev3=b['warped_c']))
    save(out/'changed.csv',diffs)
    save(out/'paired.csv',rows)
    compare(out/'summary.csv',data,fields,['family','band','path','mode','amp'])
    assert read(old/'frames.csv.gz')==read(published/'short/frames.csv.gz')
    print('short',len(rows),'changed',len(diffs))

def beats(folder,out):
    old=BASE/'beats'
    for f in ('stationary.csv','strobe-summary.csv','strobe.csv'):assert read(old/f)==read(folder/f)
    pairs=list(zip(read(old/'trials.csv'),read(folder/'trials.csv'),strict=True))
    assert len(pairs)==2640
    for a,b in pairs:assert all(a[k]==b[k] for k in list(a)[:11])
    streams=[]
    for a,b in zip(read(old/'manifest.csv'),read(folder/'manifest.csv'),strict=True):
        assert all(a[k]==b[k] for k in a if k!='stream_sha256')
        if a['path']=='fixed':assert a==b
        streams.append(dict(index=a['index'],pcm=a['pcm_sha256'],frames=a['frames'],mode=a['mode'],path=a['path'],
                            dev2=a['stream_sha256'],dev3=b['stream_sha256']))
    save(out/'streams.csv',streams)
    compare(out/'summary.csv',pairs,list(pairs[0][0])[11:],['group','mode','balance','path','anchor'])
    assert read(old/'trials.csv')==read(published/'beats/trials.csv')
    changes=defaultdict(dict)
    for v,r in [('dev2',old),('dev3',folder)]:
        for row in read(r/'pitch-delta.csv'):
            changes[row['index'],row['frame']][v]=row
    delta=[]
    for (idx,j),versions in changes.items():
        r=next(iter(versions.values()))
        a,b=[versions[k]['dev2'] if k in versions else r['dev1'] for k in ('dev2','dev3')]
        if a!=b:delta.append(dict(index=idx,frame=j,dev2=a,dev3=b))
    save(out/'changed.csv',delta)
    assert {r['index'] for r in delta}=={r['index'] for r in streams if r['dev2']!=r['dev3']}
    print('beats',len(streams),'changed',len(delta))

def reversals(folder,out):
    streams=[];table=[];pairs=[]
    fields='supported n pairs blank wrong blank3 wrong3 first all_legs verified5 early_pairs early_bad back5 back_steps new_back5 relapse5 overshoot3 final3 settle_ms arrival ms lost strict hold1 hold5'.split()
    for sub in ('','transfer','confirm','confirm/transfer'):
        old=arch/'reversals/comparison'/sub
        for a,b in zip(read(old/'streams.csv'),read(folder/sub/'streams.csv'),strict=True):
            assert all(a[k]==b[k] for k in a if k!='dev2')
            streams.append(dict(set=sub or 'base',**{k:a[k] for k in list(a)[:7]},dev2=a['dev2'],dev3=b['dev2']))
        for a,b in zip(read(old/'trials.csv'),read(folder/sub/'trials.csv'),strict=True):
            assert all(a[k]==b[k] for k in list(a)[:12]+['label'])
            if a['label']=='dev1' or a['label']=='spectral1':
                assert all(a[k]==b[k] for k in fields)
                continue
            for r in (a,b):
                if 'confirm' in sub:r['panel']='confirm-'+r['panel']
                r['view']=r['panel']+'-'+r['label']
            if a['label']=='fixed':pairs.append((a,b))
            table.append(dict(**{k:a[k] for k in list(a)[:12]+['label']},
                              **{k+'_'+v:r[k] for k in fields for v,r in [('dev2',a),('dev3',b)]}))
    save(out/'streams.csv',streams)
    save(out/'paired.csv',table)
    compare(out/'summary.csv',pairs,fields,['panel','family','mode','align','direction','amp','band','split'])
    print('reversals',len(streams),len(pairs),'changed',sum(r['dev2']!=r['dev3'] for r in streams))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('work',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('panels',nargs='+')
    opts=p.parse_args()
    for name in opts.panels:
        dest=opts.out/name
        dest.mkdir(exist_ok=True,parents=True)
        folder=opts.work/('reversals/comparison' if name=='reversals' else 'results/'+name)
        dict(continuity=cont,beats=beats,short=short,reversals=reversals)[name](folder,dest)
        if name!='short':
            for a,b in zip(read(published/name/'streams.csv'),read(dest/'streams.csv'),strict=True):
                assert all(a[k]==b[k] for k in a if k!='dev2')
