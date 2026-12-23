"""Run response and stability measures on every callback of matched handoff controls."""
import csv,sys,math
from pathlib import Path
from collections import defaultdict
from statistics import median
import numpy as np


def read(f):
    with f.open() as fp:return list(csv.DictReader(fp))


def save(f,rows):
    with f.open('w') as fp:
        w=csv.DictWriter(fp,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def trace(folder,arm):
    key=lambda row:tuple(row[k] for k in ('source','dominant','kind','path'))
    sources=read(folder/(arm+'.csv'))
    assert len(sources)==len(set(key(r) for r in sources))==672
    blocks=defaultdict(list)
    for r in read(folder/(arm+'-frames.csv')):blocks[key(r)].append(r)
    assert set(blocks)==set(key(r) for r in sources)
    result=[]
    for src in sources:
        ident=key(src)
        block=blocks[ident]
        data=lambda rows,k:np.array([float(r[k])for r in rows])
        hold=blocks[(*ident[:3],'hold')]
        assert all(a['hop']==b['hop'] for a,b in zip(block,hold,strict=True))
        t=data(block,'x')
        y=data(block,'observed')
        ref=data(block,'command')+data(block,'vibrato')
        target=data(block,'target')
        voiced=data(block,'tracked')==1
        valid=(t>=0)&voiced
        support=valid&(data(hold,'tracked')==1)
        delta=data(block,'command')-data(hold,'command')
        final=delta[-1]
        moving=src['path'] in ('continue','return')
        sign=np.sign(final) if moving else 0
        disp=sign*(y-data(hold,'observed'))
        end=float(src['duration'])
        label='up' if sign>0 else 'down' if sign<0 else 'still'
        step=np.diff(y)
        err=y-ref
        variation=np.abs(np.diff(err))
        pair=valid[:-1]&valid[1:]
        same=pair&(target[1:]==target[:-1])
        triples=same[:-1]&same[1:]
        excursions=(step[:-1]*step[1:]<0)&triples
        early=support&(t>=.1)&(t<=.24)&moving
        hit=support&(t<=.24)&(disp>=abs(final)*.5)&moving
        confirms=np.flatnonzero(hit[2:]&hit[1:-1]&hit[:-2])+2
        hit_ms=t[confirms[0]]*1000 if len(confirms) else ''
        late=(t>=end+.16)&valid
        after=(t>=end)&(t<=end+.16)&valid
        out=dict(arm=arm,**{k:src[k]for k in ('source','dominant','kind','path','mode','route','hz')},
                 direction=label,scheduled=int(np.sum(t>=0)),missing=int(np.sum((t>=0)&~voiced)),
                 pairs=int(pair.sum()),switches=int((pair&~same).sum()),triples=int(triples.sum()),
                 late_n=int(late.sum()),late_abs=float(abs(err[late]).sum()),
                 brake_n=int(after.sum()),brake_abs=float(abs(err[after]).sum()),
                 response_n=int(early.sum()),opposed=int((disp[early]<-.1).sum()),
                 ahead1=int((disp[early]-abs(delta[early])>1).sum()),
                 lost1=int((disp[early]-abs(delta[early])< -1).sum()),
                 movement_abs=float(abs(disp[early]-abs(delta[early])).sum()),
                 hit=int(bool(len(confirms))))
        for name,c in [('01',.1),('1',1),('3',3),('5',5)]:
            out['raw'+name]=int((abs(step[pair])>c).sum())
            out['residual'+name]=int((variation[pair]>c).sum())
            out['excursion'+name]=int(np.sum(excursions&(abs(step[:-1])>c)&(abs(step[1:])>c)))
        # For each start count the deepest directional loss across the next 2 to 4 hops.
        # A gap disqualifies that start rather than allowing a manufactured retreat.
        retreat=[]
        if moving:
            for i in range(len(t)-4):
                if .1<=t[i] and t[i+4]<=.48 and support[i:i+5].all():
                    retreat.append(max(0.,disp[i]-min(disp[i+2:i+5])))
        out.update(retreat_n=len(retreat),retreat3=sum(v>3 for v in retreat),retreat5=sum(v>5 for v in retreat),
                   hit_ms=hit_ms)
        result.append(out)
    return result


def group(rows):
    buckets=defaultdict(list)
    for r in rows:
        for k in ('all','kind','dominant','direction','mode','route'):
            buckets[r['arm'],r['path'],k,r.get(k,'all')].append(r)
    out=[]
    names=list(rows[0])
    for (arm,path,axis,value),members in buckets.items():
        result=dict(arm=arm,path=path,axis=axis,value=value,n=len(members))
        for k in names[names.index('scheduled'):names.index('hit_ms')]:
            result[k]=sum(r[k]for r in members)
        for k,d in [('late','late'),('brake','brake'),('movement','response')]:
            if result[d+'_n']:result[k+'_mae']=result[k+'_abs']/result[d+'_n']
            else:result[k+'_mae']=''
        delays=[r['hit_ms']for r in members if r['hit']]
        result['median_ms']=median(delays)if delays else ''
        out.append(result)
    return out


def score(folder,arms):
    rows=[]
    for arm in arms:rows.extend(trace(folder,arm))
    save(folder/'trials.csv',rows)
    save(folder/'summary.csv',group(rows))
    control=read(folder/(arms[0]+'.csv'))
    for arm in arms[1:]:
        new=read(folder/(arm+'.csv'))
        for a,b in zip(control,new,strict=True):
            assert all(a[k]==b[k]for k in a if k not in ('core','stream','labels'))
    edits=[]
    for base in arms[:2]:
        for arm in arms:
            if base==arm:continue
            left=read(folder/(base+'.csv'))
            right=read(folder/(arm+'.csv'))
            old=[r for r in rows if r['arm']==base]
            current=[r for r in rows if r['arm']==arm]
            for i,(a,b) in enumerate(zip(left,right,strict=True)):
                if a['stream']==b['stream']:continue
                edits.append(dict(base=base,arm=arm,index=i,source=a['source'],dominant=a['dominant'],
                                  kind=a['kind'],path=a['path'],labels=int(a['labels']!=b['labels']),
                                  **{k:current[i][k]-old[i][k] for k in list(old[0])[9:-1]}))
    if edits:save(folder/'changes.csv',edits)
    elif (folder/'changes.csv').exists():(folder/'changes.csv').unlink()


def verify(folder,arms):
    published=read(folder/'trials.csv')
    summary=read(folder/'summary.csv')
    for arm in arms:
        actual=trace(folder,arm)
        assert len(actual)==672
        for values,data in ((actual,published),(group(actual),summary)):
            for r,q in zip(values,[z for z in data if z['arm']==arm],strict=True):
                assert all(str(r[k])==q[k] for k in r)
    print('Verified all 672 reversal streams per version and their callback metrics')


if __name__=='__main__':score(Path(sys.argv[1]),sys.argv[2:])
