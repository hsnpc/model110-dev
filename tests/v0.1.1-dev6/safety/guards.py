"""Compare matching native stream hashes, control results and trial-level scores."""
import argparse, csv, gzip, hashlib, os, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
ARCH = ROOT/'validation/v0.1.1-dev5'
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev4'))

def read(p):
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:
        return list(csv.DictReader(f))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def save(p, rows, keys=None):
    if not rows and keys is None:
        return
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,keys or list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def compare(o,records,metrics,grouping):
    summary=[]
    for by in ('all',*grouping):
        levels=['all'] if by=='all' else sorted(set(a[by] for a,b in records))
        for value in levels:
            data=[(a,b) for a,b in records if by=='all' or a[by]==value]
            for key in metrics:
                valid=[(float(a[key]),float(b[key])) for a,b in data if a[key] and b[key]]
                if not valid:continue
                x,y=np.array(valid).T
                op=np.median if key.endswith('_ms') or key=='ms' else np.sum
                summary.append(dict(by=by,value=value,metric=key,n=len(data),paired=len(x),
                    dev5=round(op(x),6),dev6=round(op(y),6),more=sum(y>x),less=sum(x>y),
                    gained_coverage=sum(not a[key] and bool(b[key]) for a,b in data),
                    lost_coverage=sum(bool(a[key]) and not b[key] for a,b in data)))
    save(o,summary)

def streams(out,old,current,id_fields,output,size):
    entries=[]
    for a,b in zip(old,current,strict=True):
        assert all(a[k]==b[k] for k in id_fields)
        entries.append(dict(**{k:a[k] for k in id_fields},dev5=a[output],dev6=b[output]))
    assert len(entries)==size
    save(out/'streams.csv',entries)
    print(out.name,size,'changed streams',sum(r['dev5']!=r['dev6'] for r in entries))

def beats(old,new,out):
    ma,mb=(read(d/'manifest.csv') for d in (old,new))
    streams(out,ma,mb,[k for k in ma[0] if k!='stream_sha256'],'stream_sha256',2640)
    pairs=list(zip(read(old/'trials.csv'),read(new/'trials.csv'),strict=True))
    assert len(pairs)==2640
    for a,b in pairs:assert all(a[k]==b[k] for k in list(a)[:11])
    compare(out/'summary.csv',pairs,list(pairs[0][0])[11:],['group','mode','balance','path','anchor'])
    for f in ('strobe-summary.csv','strobe.csv'):assert read(old/f)==read(new/f)
    diffs=[]
    with gzip.open(old/'frames.f64.gz','rb') as left, gzip.open(new/'frames.f64.gz','rb') as right:
        for a,b in zip(ma,mb,strict=True):
            n=int(a['frames'])
            x,y=[np.frombuffer(src.read(30*n*8),dtype='<f8').reshape(n,30) for src in (left,right)]
            changed=x.view('<u8')!=y.view('<u8')
            assert not np.any(changed[:,np.r_[0:2,3:30]])
            assert bool(np.any(changed))==(a['stream_sha256']!=b['stream_sha256'])
            for j in np.flatnonzero(changed[:,2]):
                diffs.append(dict(index=a['index'],frame=j,path=a['path'],mode=a['mode'],dev5=x[j,2],dev6=y[j,2]))
        assert left.read()==right.read()==b''
    save(out/'changed.csv',diffs)
    print('Beat changes',len(diffs))

def continuity(old,new,out):
    ma,mb=(read(d/'candidate.csv') for d in (old,new))
    streams(out,ma,mb,list(ma[0])[:8]+['rows'],'stream',612)
    compare(out/'summary.csv',list(zip(ma,mb)),['late_over5','post_missing','post_wrong','post_over5','first_ms'],['scene','route','mode'])
    rows=defaultdict(dict)
    for tag,d in [('dev5',old),('dev6',new)]:
        for q in read(d/'changed.csv'):
            rows[q['scene'],q['seed'],q['mode'],q['frame']][tag]=q
    events=[]
    for ident,r in rows.items():
        sample=next(iter(r.values()))
        a,b=[r[tag]['now'] if tag in r else sample['prev'] for tag in ('dev5','dev6')]
        if a!=b:
            events.append(dict(scene=ident[0],seed=ident[1],mode=ident[2],frame=ident[3],seconds=sample['seconds'],dev5=a,dev6=b))
    save(out/'changed.csv',events)
    checks=[]
    for file in ['interrupt.csv','reset-dev2.csv']:
        assert read(old/file)==read(new/file),file
        checks.append(dict(file=file,dev5=sha(old/file),dev6=sha(new/file),rows=len(read(old/file))))
    save(out/'controls.csv',checks)
    shifts=[]
    for a,b in zip(read(old/'modulation-summary.csv'),read(new/'modulation-summary.csv'),strict=True):
        assert list(a.values())[:5]==list(b.values())[:5]
        shifts.append(dict(**{k:a[k] for k in list(a)[:5]},
            **{k.replace('dev2',v):z[k] for k in a if k.startswith('dev2_') for v,z in [('dev5',a),('dev6',b)]}))
    save(out/'modulation.csv',shifts)

def short(old,new,out):
    import short_fixed
    for folder in (old,new):
        fixed=folder.parent/'fixed-short'
        if not (fixed/'paired.csv').exists():short_fixed.run(folder,fixed)
    old,new=old.parent/'fixed-short',new.parent/'fixed-short'
    fields='hit3 held held_1 held_5 later_loss last3 end_paired end_ok end_blank end_over5 settle_ms spectral_n spectral_blank spectral_1 spectral_5 spectral_50 post_missing post_wrong post_octave post_double_octave'.split()
    data=[]; rows=[]
    for a,b in zip(read(old/'paired.csv'),read(new/'paired.csv'),strict=True):
        keys=list(a)[:9]
        assert all(a[k]==b[k] for k in keys) and a['changed_controls']==b['changed_controls']=='0'
        x,y=({**{k:r[k] for k in keys},**{k:r[k+'_2'] for k in fields}} for r in (a,b))
        data.append((x,y))
        rows.append(dict(**{k:a[k] for k in keys},**{k+'_'+v:r[k] for k in fields for v,r in [('dev5',x),('dev6',y)]}))
    assert len(rows)==738
    compare(out/'summary.csv',data,fields,['family','band','path','mode','amp'])
    save(out/'paired.csv',rows)
    for field,folder in [('warped_c','fixed-short'),('control_mapped_c','short')]:
        diffs=[]
        for a,b in zip(read(old.parent/folder/'frames.csv.gz'),read(new.parent/folder/'frames.csv.gz'),strict=True):
            if a==b:continue
            assert all(a[k]==b[k] for k in a if k not in ('warped_c','control_mapped_c'))
            if a[field]!=b[field]:
                diffs.append(dict(id=a['id'],mode=a['mode'],path=a['path'],t_s=a['t_s'],dev5=a[field],dev6=b[field]))
        print(field,len(diffs),'different')
        save(out/(field+'.csv'),diffs)
    a,b=map(short_fixed.short.c.short,[old.parent/'short',new.parent/'short'])
    assert all(short_fixed.short.c.key(p)==short_fixed.short.c.key(q) for p,q in zip(a,b,strict=True))
    diffs=[]
    for p,q in zip(a,b,strict=True):
        for k in p:
            if p[k]!=q[k]:
                diffs.append(dict(id=p['id'],mode=p['mode'],path=p['path'],metric=k,dev5=p[k],dev6=q[k]))
    save(out/'own-changes.csv',diffs)

def reversals(old,new,out):
    fields='supported n pairs blank wrong blank3 wrong3 first all_legs verified5 early_pairs early_bad back5 back_steps new_back5 relapse5 overshoot3 final3 settle_ms arrival ms lost strict hold1 hold5'.split()
    table=[];pairs=[];events=[];merged=[[],[]]
    for sub in ('','transfer','confirm','confirm/transfer'):
        a,b=[d/'comparison'/sub for d in (old,new)]
        for target,folder in zip(merged,(a,b)):
            target.extend(dict(set=sub or 'base',**r) for r in read(folder/'streams.csv'))
        for left,right in zip(read(a/'streams.csv'),read(b/'streams.csv'),strict=True):
            if left['dev2']==right['dev2']:continue
            key='_'.join(left[k] for k in ('mode','align','path','sign'))
            files=[d/'new'/sub/(left['id']+'.npz') for d in (old,new)]
            with np.load(files[0]) as p, np.load(files[1]) as q:
                x,y=p[key],q[key]
                np.testing.assert_array_equal(np.delete(x,1,axis=0),np.delete(y,1,axis=0))
                np.testing.assert_array_equal(np.isfinite(x),np.isfinite(y))
                for j in np.flatnonzero(np.isfinite(x[1]) & (x[1]!=y[1])):
                    meta={k:left[k]for k in ('id','mode','align','path','sign')}
                    events.append(dict(set=sub or 'base',**meta,frame=j,ms=x[0,j]*1000,move=x[2,j] if len(x)>2 else 0,
                                       dev5=x[1,j],dev6=y[1,j],delta=y[1,j]-x[1,j],spectrum=x[4,j] if len(x)>4 else ''))
        for x,y in zip(read(a/'trials.csv'),read(b/'trials.csv'),strict=True):
            assert all(x[k]==y[k] for k in list(x)[:12]+['label'])
            if x['label'] in ('dev1','spectral1'):
                assert all(x[k]==y[k] for k in fields)
                continue
            if 'confirm' in sub:
                for r in (x,y):r['panel']='confirm-'+r['panel']
            if x['label']=='fixed':pairs.append((x,y))
            table.append(dict(**{k:x[k] for k in list(x)[:12]+['label']},
                              **{k+'_'+v:r[k] for k in fields for v,r in [('dev5',x),('dev6',y)]}))
    streams(out,*merged,['set','id','mode','align','path','sign','pad','pcm'],'dev2',6354)
    assert len(pairs)==4956
    save(out/'paired.csv',table)
    save(out/'changed.csv',events)
    compare(out/'summary.csv',pairs,fields,['panel','family','mode','align','direction','amp','band','split'])
    print('Reversal changes',len(events))

def drift(old,new,out):
    a,b=read(old),read(new)
    assert len(a)==len(b)==80
    for x,y in zip(a,b,strict=True):
        assert all(x[k]==y[k] for k in list(x)[:6]+['other','missing','motion_pairs','end_pairs'])
    compare(out/'drift-summary.csv',list(zip(a,b)),list(a[0])[8:],['amount','mode','seed'])
    print('Changed delayed-turn traces',sum(x['stream']!=y['stream'] for x,y in zip(a,b)))

def valley(old,new,out):
    a,b=read(old),read(new)
    assert len(a)==len(b)==192
    for x,y in zip(a,b,strict=True):
        assert all(x[k]==y[k] for k in list(x)[:10]+['other','frames','scheduled','pairs','missing'])
    compare(out/'valley-summary.csv',list(zip(a,b)),list(a[0])[12:],['turn','dip_ms','scale','mode','seed'])
    print('Changed beat-trough traces',sum(x['stream']!=y['stream'] for x,y in zip(a,b)))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('base',type=Path)
    p.add_argument('work',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('panels',nargs='+')
    args=p.parse_args()
    for name in args.panels:
        folder='reversals' if name=='reversals' else 'results/'+name
        old,new=args.base/folder,args.work/folder
        out=args.out/name
        out.mkdir(exist_ok=True,parents=True)
        if name in ('drift','valley'):
            globals()[name](args.out/(name+'-dev5.csv'),args.out/(name+'-dev6.csv'),args.out)
        else:
            globals()[name](old,new,out)
