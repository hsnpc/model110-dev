"""Paired change ledger for visible lag, matched reversals and continued tuning."""
import sys,csv,gzip,math,statistics
from pathlib import Path
from collections import defaultdict,Counter
from verify import rows

def save(path,records):
    if not records:
        path.unlink(missing_ok=True)
        return
    with path.open('w',newline='') as f:
        out=csv.DictWriter(f,list(records[0]),lineterminator='\n')
        out.writeheader()
        out.writerows(records)

def grouped(records,key):
    sets=defaultdict(list)
    for r in records:sets[tuple(r[k] for k in key)].append(r)
    return sets

def state(y):
    if not math.isfinite(y):return 'missing'
    return 'wrong' if y<-.1 else 'weak' if y<=.1 else 'right'

def reverse(out,prefix,prev,v):
    src=rows(out/'hold'/(prefix+'readings.csv.gz'))
    table={}
    keys=('window','id','mode','ms')
    for k,x in grouped(src,keys).items():
        table[k]={r['build']:r for r in x}
        assert len(table[k])==len(x)
    detail=[];summary=[]
    for field in ('old','delta','primary','mirror','direct','net_step'):
        for window in ('early','turn'):
            counts=Counter()
            for k,t in table.items():
                if k[0]!=window:continue
                a,b=t[prev],t[v]
                if not all(math.isfinite(float(z['old'])) for z in (a,b)):continue
                old,new=float(a[field]),float(b[field])
                before,after=state(old),state(new)
                counts[before,after]+=1
                if before=='missing' or after=='missing':
                    if before==after:continue
                else:
                    if abs(old-new)<1e-9:continue
                detail.append(dict(previous=prev,build=v,metric=field,window=window,id=k[1],mode=k[2],ms=k[3],
                                   family=a['family'],amount=a['amount'],before=before,after=after,
                                   old=old,new=new,change=new-old))
            summary.extend(dict(previous=prev,build=v,metric=field,window=window,before=a,after=b,n=count)
                           for (a,b),count in sorted(counts.items()))
    return summary,detail

def continued(root,prefix,prev,v):
    streams=[];edits=[];families=[]
    for panel in ('series','unseen','reserve','branch','fresh','release','timbre','boundary','hold','mirror'):
        def table(fn):return rows(root/panel/(prefix+fn))
        long=panel in ('mirror','hold')
        data=table('trials.csv.gz' if panel=='mirror' else 'streams.csv.gz')
        if long:
            a=[r for r in data if r['build']==prev]
            b=[r for r in data if r['build']==v]
            pair=list(zip(a,b,strict=True))
            assert all(x['pcm']==y['pcm'] and x['id']==y['id'] and x['mode']==y['mode'] for x,y in pair)
        else:pair=[(r,r)for r in data]
        row=dict(previous=prev,build=v,panel=panel,streams=len(pair),frames=sum(int(a['frames'])for a,_ in pair))
        for k in ('stream','detection','rings'):
            if long:
                key='output' if k=='stream' else k
                row[k]=sum(a[key]!=b[key] for a,b in pair)
            else:
                row[k]=sum(a[prev+'_'+k]!=a[v+'_'+k] for a,b in pair)
        streams.append(row)
        if panel in ('hold','timbre','mirror','boundary'):continue
        arms=grouped(table('arms.csv.gz'),('id','mode','key','sign'))
        measures=defaultdict(list)
        for k,q in arms.items():
            by_version={r['build']:r for r in q}
            a,b=by_version[prev],by_version[v]
            assert len(by_version)==len(q)
            d=dict(previous=prev,build=v,panel=panel,id=a['id'],key=a['key'],family=a['family'],mode=a['mode'],
                   direction=a['direction'],sign=a['sign'],octaves=a['octaves'],gap=a['gap'],size=a['size'])
            for m in ('valid','missing','coarse','half','opposite1','opposite5','adjusted_opposite1','arrived','eligible','departed','terminal','late','late_sum','own_sum'):
                d[m]=float(b[m])-float(a[m])
            d['halfway_delta_ms']=float(b['half_ms'])-float(a['half_ms']) if a['half_ms'] and b['half_ms'] else ''
            if any(x not in ('',0.0) for x in list(d.values())[12:]):edits.append(d)
            for key in ('family','id','mode','direction','sign','octaves','gap','all'):
                measures[key,a.get(key,'all')].append((a,b))
        for (axis,point),batch in measures.items():
            d=dict(previous=prev,build=v,panel=panel,axis=axis,point=point,arms=len(batch))
            for idx,tag in enumerate(('before','after')):
                for m in ('valid','missing','coarse','half','opposite1','opposite5','adjusted_opposite1','arrived','eligible','departed','terminal','late','late_sum','own_sum'):
                    d[tag+'_'+m]=sum(float(z[idx][m]) for z in batch)
                d[tag+'_mae']=d[tag+'_late_sum']/d[tag+'_late'] if d[tag+'_late'] else ''
            d['faster']=sum(int(float(b['half_ms'])<float(a['half_ms']))for a,b in batch if a['half_ms'] and b['half_ms'])
            d['slower']=sum(int(float(b['half_ms'])>float(a['half_ms']))for a,b in batch if a['half_ms'] and b['half_ms'])
            d['lost_halfway']=sum(bool(a['half_ms'] and not b['half_ms'])for a,b in batch)
            d['gained_halfway']=sum(bool(b['half_ms'] and not a['half_ms'])for a,b in batch)
            families.append(d)
    return streams,edits,families

if __name__=='__main__':
    root=Path(sys.argv[1])
    base=len(sys.argv)>2 and sys.argv[2]=='base'
    prefix='baseline-' if base else ''
    comparisons=[('dev13','dev14')]+([] if base else [('dev14','dev15'),('dev13','dev15')])
    outputs=[[],[],[],[],[]]
    for prev,v in comparisons:
        data=reverse(root,prefix,prev,v)+continued(root,prefix,prev,v)
        for out,items in zip(outputs,data,strict=True):out.extend(items)
        assert sum(z['streams']for z in data[2])==10782
    for name,records in zip(('polarity','changed-readings','visibility','changed-arms','response'),outputs,strict=True):
        save(root/(prefix+name+'.csv'),records)
