"""Inspect pitch differences even when published threshold statistics match."""
import gzip,struct
from math import log2

def beats(arms,out,read,save,file_hash):
    paths={name:d/slot/'results/beats'for name,(d,slot)in arms.items()}
    summary=[]
    for fn in ('trials.csv','summary.csv','stationary.csv','strobe.csv','strobe-summary.csv'):
        z=dict(table=fn,n=len(read(paths['dev10']/fn)))
        for arm,p in paths.items():z[arm]=file_hash(p/fn)
        summary.append(z)
    save(out/'beat-tables.csv',summary)
    controls=[]
    matrices=[]
    for arm,p in paths.items():
        controls.append(read(p/'manifest.csv'))
        with gzip.open(p/'frames.f64.gz','rb')as f:
            matrices.append(f.read())
    assert len({len(m)for m in matrices})==1
    details=[]
    trajectory=[]
    start=0
    for i,recs in enumerate(zip(*controls,strict=True)):
        r=recs[0]
        assert all(all(q[k]==r[k] for k in r if k!='stream_sha256')for q in recs)
        stop=start+int(r['frames'])*240
        if len({q['stream_sha256']for q in recs})>1:
            channels=[list(struct.iter_unpack('<30d',m[start:stop]))for m in matrices]
            for j,items in enumerate(zip(*channels,strict=True)):
                common={q[:2]+q[3:] for q in items}
                assert len(common)==1
                time=(items[0][0]-int(r['lead_samples']))/int(r['rate'])
                record={k:r[k]for k in ('index','mode','path','strings','hz','amount','anchor','spacing_hz')}
                record.update(frame=j,time=time)
                for arm,q in zip(arms,items):
                    record[arm]=1200*log2(q[2]/float(r['hz']))if q[1]==1 else ''
                if len(set(items))>1:
                    assert items[0][1]==1
                    details.append(record)
                if time>=.20:trajectory.append(record)
        else:assert all(m[start:stop]==matrices[0][start:stop] for m in matrices)
        start=stop
    assert start==len(matrices[0])
    if details:
        save(out/'beat-frames.csv',details)
        save(out/'beat-trajectories.csv',trajectory)

def beat_metrics(trajectory,arms):
    aggregate=[]
    for index in sorted({r['index']for r in trajectory},key=int):
        block=[r for r in trajectory if r['index']==index]
        for tag in arms:
            for name,lo,hi in [('whole',.61,1.51),('dip',.862,.958),('tail',1.01,1.51)]:
                used=[r for r in block if lo<=float(r['time'])<=hi]
                pairs=[(a,b)for a,b in zip(used,used[1:])if a[tag]!=''and b[tag]!='']
                steps=[abs(float(a[tag])-float(b[tag]))for a,b in pairs]
                q={k:block[0][k]for k in ('index','path','hz','mode')}
                q.update(arm=tag,window=name,count=len(steps),step01=sum(x>.1 for x in steps),step1=sum(x>1. for x in steps),
                         step5=sum(x>5 for x in steps),peak=max(steps,default=0.),variation=sum(steps))
                aggregate.append(q)
    return aggregate

def reversals(arms,out,read,save):
    folders={arm:d/slot/'reversals/comparison'for arm,(d,slot)in arms.items()}
    details=[]
    sums=[]
    for part in ('','transfer','confirm','confirm/transfer'):
        trials={arm:read(dir/part/'trials.csv')for arm,dir in folders.items()}
        for rule in ('own','fixed','spectral2'):
            blocks={arm:[q for q in table if q['label']==rule]for arm,table in trials.items()}
            keys=list(blocks['dev10'][0])
            fields=keys[keys.index('supported'):]
            for idx,rows in enumerate(zip(*blocks.values(),strict=True)):
                assert all(all(a[k]==rows[0][k]for k in keys[:keys.index('changed')])for a in rows)
                if not all(q==rows[0]for q in rows):
                    for tag,r in zip(blocks,rows):
                        details.append(dict(part=part or 'main',trial=idx,arm=tag,**r))
            for tag,selected in blocks.items():
                base=blocks['dev11']
                equal=lambda q,r:all(q[k]==r[k] for k in fields)
                z=dict(part=part or 'main',rule=rule,arm=tag,n=len(selected),score_changes=sum(not equal(x,y)for x,y in zip(base,selected)))
                for k in ('supported','blank','wrong','first','all_legs','verified5','early_bad','back5','new_back5','relapse5','arrival','lost','strict','hold1','hold5'):
                    z[k]=sum(int(r[k] or 0)for r in selected)
                for k in ('median','max_error','ms','settle_ms'):
                    z[k+'_up']=sum(float(y[k])>float(x[k]) for x,y in zip(base,selected)if x[k]and y[k])
                    z[k+'_down']=sum(float(y[k])<float(x[k]) for x,y in zip(base,selected)if x[k]and y[k])
                sums.append(z)
    if details:save(out/'reversal-changes.csv',details)
    save(out/'reversal-summary.csv',sums)

def short(arms,out,read,save,file_hash):
    paths={name:d/slot/'results/short'for name,(d,slot)in arms.items()}
    summary=[]
    details=[]
    for fn in ('manifest.csv','trials.csv','response.csv','response-summary.csv','frames.csv.gz'):
        tables={arm:read(p/fn)for arm,p in paths.items()}
        counts={'dev10':0,'dev12':0}
        for index,line in enumerate(zip(*tables.values(),strict=True)):
            base=line[1]
            for arm,r in zip(tables,line):
                if base==r:continue
                counts[arm]+=1
                for k in base:
                    if base[k]!=r[k]:
                        details.append(dict(table=fn,index=index,arm=arm,id=base.get('id',base.get('label','')),
                         path=base.get('path',''),mode=base.get('mode',''),key=k,dev11=base[k],value=r[k]))
        row=dict(table=fn,n=len(tables['dev11']),changed10=counts['dev10'],changed12=counts['dev12'])
        if fn=='frames.csv.gz':
            from hashlib import sha256
            for arm,t in tables.items():
                row[arm]=sha256(''.join(','.join(q.values())+'\n' for q in t).encode()).hexdigest()
        else:
            for arm,p in paths.items():row[arm]=file_hash(p/fn)
        summary.append(row)
    save(out/'short-tables.csv',summary)
    if details:save(out/'short-changes.csv',details)
