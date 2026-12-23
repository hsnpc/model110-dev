"""Measure the effect of edits on adjacent steps and isolated one-reading excursions."""
from collections import Counter,defaultdict
import gzip
import math
from reference import batches,ident,read,write,rings


def distance(hz,anchor):
    return 1200*math.log2(hz/anchor)


def changes(root,dest,core):
    edited=defaultdict(dict)
    for z in read(dest/'changed.csv'):
        edited[ident(z)][int(z['sample'])]=(float(z['dev9_hz']),float(z['dev12_hz']))
    groups=defaultdict(Counter)
    records=[]
    for name,batch in batches(root/'results/runs.csv.gz'):
        if not any(ident(r) in edited for r in batch):
            continue
        raw=gzip.decompress((root/'lab/cache'/core/name).read_bytes()).strip().split(b'\n\n')
        for row,block in zip(batch,raw,strict=True):
            ev=edited.pop(ident(row),None)
            if not ev:
                continue
            assert rings.sha(block)==row['sha']
            frames=[]
            for line in block.splitlines()[1:]:
                sample,on,value,aim,*_=line.split(b',')
                n=int(sample)
                a,b=ev.get(n,(float(value),float(value)))
                assert b==float(value)
                frames.append((n,a,b,aim if int(on) else None))
            rate=int(row['rate'])
            meta={k:row[k]for k in (*rings.KEY,'family','instrument','note')}
            bucket=Counter(streams=1,edits=len(ev))
            for i,(n,a,b,target) in enumerate(frames):
                if n not in ev and (i==0 or frames[i-1][0] not in ev) and (i+1==len(frames) or frames[i+1][0] not in ev):
                    continue
                ok=target and i>0 and frames[i-1][3]==target
                step=ok and (n in ev or frames[i-1][0] in ev)
                excursion=ok and i+1<len(frames) and frames[i+1][3]==target
                event=meta|dict(sample=n,ms=round(1000*((n-int(row['pad']))/rate-.5),5),edited=int(n in ev))
                for metric,support in (('step',step),('excursion',excursion)):
                    bucket[metric+'_supported']+=int(bool(support))
                    for index,version in enumerate(('dev9','dev12'),1):
                        value=''
                        if support:
                            before=distance(frames[i][index],frames[i-1][index])
                            if metric=='step':
                                value=abs(before)
                            else:
                                after=distance(frames[i+1][index],frames[i][index])
                                value=min(abs(before),abs(after)) if before*after<0 else 0.
                        event[version+'_'+metric+'_c']=value
                    if support:
                        x,y=[event[v+'_'+metric+'_c']for v in ('dev9','dev12')]
                        for tol, suffix in ((.05,'005'),(.1,'01'),(.25,'025'),(1,'1'),(3,'3'),(5,'5')):
                            key=metric+'_'+suffix
                            bucket[key+'_avoided']+=int(x>tol>=y)
                            bucket[key+'_added']+=int(y>tol>=x)
                records.append(event)
            for k in [('total','all'),('family',row['family']),('instrument',row['instrument']),('mode',row['mode']),('rate',row['rate'])]:
                groups[k].update(bucket)
    assert not edited
    if records:
        write(dest/'neighbors.csv',records)
        fields=list(groups['total','all'])
        summary=[dict(axis=axis,value=value,**{f:v[f] for f in fields})for (axis,value),v in sorted(groups.items())]
        write(dest/'neighbor-summary.csv',summary)
        print('Adjacent changes',groups['total','all'],flush=True)
