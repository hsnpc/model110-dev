"""Measure fine steps and overshoots at identical sample positions in all three builds."""
from collections import Counter,defaultdict
from pathlib import Path
import gzip
import math
import sys
from reference import batches, read, write, ident, rings, REF
from recapture import TAGS, PAST

LIMITS = (('005',.05),('01',.1),('025',.25),('1',1.),('3',3.),('5',5.))


def metrics(block):
    valid = previous = None
    for line in block.splitlines()[1:]:
        sample,flag,value,target,*_=line.split(b',')
        if flag!=b'1':
            valid=previous=None
            continue
        hz=float(value)
        if valid==target:
            step=1200*math.log2(hz/before)
            yield sample,'step',abs(step)
            if previous is not None:
                yield position,'excursion',min(abs(step),abs(previous)) if step*previous<0 else 0.
            previous=step
        else:
            previous=None
        position=sample
        valid,before=target,hz


def previous(block,changes,tag):
    lines=block.splitlines()
    swaps={r['sample'].encode():r for r in changes}
    for i,line in enumerate(lines):
        s,*parts=line.split(b',')
        if s not in swaps:
            continue
        e=swaps.pop(s)
        assert float(parts[1])==float(e['dev14_hz'])
        parts[1]=format(float(e[tag+'_hz']),'.17g').encode()
        lines[i]=b','.join([s,*parts])
    assert not swaps
    return b'\n'.join(lines)


def summarize(root):
    core=rings.sha((root/'native/core.a').read_bytes())
    cache=root/'lab/cache'/core
    dest=root/'compact'
    digests={ident(r):r for r in read(dest/'three-rings.csv')}
    edits=defaultdict(list)
    for r in read(dest/'three-edits.csv'):
        edits[ident(r)].append(r)
    totals=defaultdict(Counter)
    transitions=[]
    for name,rows in batches(root/'results/runs.csv.gz'):
        data=gzip.decompress((cache/name).read_bytes()).strip().split(b'\n\n')
        for row,block in zip(rows,data,strict=True):
            assert rings.sha(block)==row['sha']
            c=Counter(starts=1)
            key=ident(row)
            ref=digests.pop(key,None)
            diff=edits.pop(key,[])
            if ref:
                past={tag:previous(block,diff,tag)for tag in TAGS[:2]}
                assert all(rings.sha(b)==ref[tag+'_hash']for tag,b in past.items())
                assert row['sha']==ref['dev14_hash']
                for x,y,z in zip(*(metrics(b) for b in [*past.values(),block]),strict=True):
                    assert x[:2]==y[:2]==z[:2]
                    if x[2]==y[2]==z[2]:continue
                    for suffix,limit in LIMITS:
                        hit=[int(m[2]>limit) for m in (x,y,z)]
                        if len(set(hit))==1:continue
                        stem=z[1]+'_'+suffix
                        c[stem+'_added']+=int(hit[2]>hit[1])
                        c[stem+'_removed']+=int(hit[2]<hit[1])
                        c[stem+'_delta12']+=hit[2]-hit[0]
                        transitions.append({k:row[k] for k in (*rings.KEY,'family','instrument','note')}|
                          dict(sample=int(z[0]),kind=z[1],limit=limit,dev12=x[2],dev13=y[2],dev14=z[2]))
            else:
                assert not diff
            # Count all unchanged and changed comparisons independently.
            counts=[0]*14
            for _,kind,size in metrics(block):
                k=0 if kind=='step' else 7
                counts[k]+=1
                counts[k+1]+=size>.05
                counts[k+2]+=size>.1
                counts[k+3]+=size>.25
                counts[k+4]+=size>1.
                counts[k+5]+=size>3.
                counts[k+6]+=size>5.
            c.update(pairs=counts[0],triples=counts[7])
            for k,kind in [(0,'step'),(7,'excursion')]:
                for i,(suffix,_) in enumerate(LIMITS):
                    c[kind+'_'+suffix]=counts[k+i+1]
            for group in [('total','All','all'),('family',row['family'],row['family']),
                          ('instrument',row['family'],row['instrument'])]:
                totals[group].update(c)
    assert not digests and not edits
    baseline=PAST['dev13']
    rows=[]
    for old,all_old in zip(read(baseline/'microsteps.csv'),read(baseline/'three-versions.csv'),strict=True):
        group=tuple(old[k] for k in ('axis','family','value'))
        c=totals.pop(group)
        assert all(c[k]==int(old[k])==int(all_old[k])for k in ['starts','pairs','triples'])
        for kind in ['step','excursion']:
            for suffix,limit in LIMITS:
                stem=kind+'_'+suffix
                base=old if limit<1 else all_old
                a,b=[int(base[v+'_'+stem])for v in TAGS[:2]]
                now=c[stem]
                added,removed=c[stem+'_added'],c[stem+'_removed']
                assert now-a==c[stem+'_delta12'] and now-b==added-removed
                rows.append(dict(axis=group[0],family=group[1],value=group[2],kind=kind,limit=limit,
                                 trials=c['pairs' if kind=='step' else 'triples'],dev12=a,dev13=b,
                                 dev14=now,added=added,removed=removed))
    assert not totals and len(rows)==960
    write(dest/'thresholds.csv',rows)
    write(dest/'crossings.csv',transitions)
    print('Thresholds',len(transitions),'paired crossings',flush=True)


if __name__=='__main__':
    summarize(Path(sys.argv[1]))
