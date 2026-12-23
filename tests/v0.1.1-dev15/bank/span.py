"""Measure retreats and opposing motion over multiple hops on a continuous target."""
import gzip
import math
from collections import defaultdict
from pathlib import Path
import sys

from reference import read, write, rings, batches, ident
from recapture import TAGS, PAST
from margins import previous


LIMITS=(.1,.25,1.,3.,5.)
WINDOWS=(('retreat',1),('retreat',2),('retreat',3),('retreat',4),
         ('opposing',2),('opposing',3),('opposing',4))
N=len(WINDOWS)


def windows(block):
    # A window ends at the last observed sample. Clear at missing or changed targets.
    target=None
    for line in block.splitlines()[1:]:
        sample,voiced,hz,note,*_=line.split(b',')
        if voiced!=b'1':
            target=None
            continue
        value=float(hz)
        if target!=note:
            run=0
            target=note
            prior=value
            a=b=c=d=0.
            continue
        step=1200*math.log2(value/prior)
        prior=value
        a,b,c,d=b,c,d,step
        run+=1
        if run<2:continue
        one=min(abs(c),abs(d)) if c*d<0. else 0.
        x=d+c
        two=min(abs(b),abs(x)) if b*x<0. else 0.
        y=x+b
        three=min(abs(a),abs(y)) if a*y<0. else 0.
        v=abs(c)+abs(d)+abs(b)
        # min(total upward travel, total downward travel) counts the shorter arm.
        u3=(v-abs(y))*.5
        u4=(v+abs(a)-abs(y+a))*.5
        # Four-hop retreat needs the step preceding a,b,c,d.
        if run>=5:
            z=y+a
            four=min(abs(old),abs(z)) if old*z<0. else 0.
        else:
            four=None
        old=a
        yield sample,(one,two if run>=3 else None,three if run>=4 else None,four,
                      one,u3 if run>=3 else None,u4 if run>=4 else None)


def counts(block):
    # One six-bin histogram per horizon. Thresholds are strict.
    tally=[0]*(6*N)
    for _,values in windows(block):
        i=0
        for x in values:
            if x is not None:
                q=0 if x<=.1 else 1 if x<=.25 else 2 if x<=1 else 3 if x<=3 else 4 if x<=5 else 5
                tally[i+q]+=1
            i+=6
    return tally


def aggregate(source,tag,output,triples=False):
    core=rings.sha((source/'native/core.a').read_bytes())
    cache=source/'lab/cache'/core
    result=defaultdict(lambda:[0]*(6*N))
    total=0
    if triples:
        hashes={ident(x):x for x in read(output/'three-rings.csv')}
        edits=defaultdict(list)
        for r in read(output/'three-edits.csv'):
            edits[ident(r)].append(r)
        changes=[]
    for name,rows in batches(source/'results/runs.csv.gz'):
        raw=gzip.decompress((cache/name).read_bytes()).strip().split(b'\n\n')
        for r,block in zip(rows,raw,strict=True):
            assert rings.sha(block)==r['sha']
            total+=1
            key=ident(r)
            if triples:
                ref=hashes.pop(key,None)
                differences=edits.pop(key,[])
                if ref:
                    past=[previous(block,differences,t)for t in TAGS[:2]]
                    assert all(rings.sha(v)==ref[t+'_hash']for v,t in zip([*past,block],TAGS,strict=True))
                    for a,b,c in zip(*(windows(z)for z in [*past,block]),strict=True):
                        assert a[0]==b[0]==c[0]
                        if a[1]==b[1]==c[1]:continue
                        for (kind,hops),numbers in zip(WINDOWS,zip(a[1],b[1],c[1]),strict=True):
                            if numbers[0]==numbers[1]==numbers[2]:continue
                            assert None not in numbers
                            if not any(min(numbers)<=t<max(numbers)for t in LIMITS):continue
                            info={k:r[k]for k in [*rings.KEY,'family','instrument','note']}
                            changes.append(info|dict(end_sample=int(a[0]),kind=kind,hops=hops)|dict(zip(TAGS,numbers)))
                else:assert not differences
            per=counts(block)
            for axis,keyvalue in [('total','all'),('family',r['family']),('instrument',r['instrument'])]:
                dst=result[axis,keyvalue]
                for j,val in enumerate(per):
                    dst[j]+=val
    assert total==69390 and len(result)==80
    records=[]
    for (axis,value),histogram in sorted(result.items()):
        for i,(kind,hops) in enumerate(WINDOWS):
            bins=histogram[6*i:6*(i+1)]
            row=dict(axis=axis,value=value,kind=kind,hops=hops,valid=sum(bins))
            for j,t in enumerate(LIMITS):
                records.append(row|dict(limit=t,count=sum(bins[j+1:])))
    if triples:
        assert not hashes and not edits
        write(output/'span-changes.csv',changes)
    archive=PAST['dev14']/'thresholds.csv'
    if tag in TAGS[:2]:
        prior={(r['axis'],r['value'],float(r['limit'])):int(r[tag])for r in read(archive)if r['kind']=='excursion'}
        for row in records:
            if row['kind']=='retreat' and row['hops']==1:
                assert row['count']==prior[row['axis'],row['value'],row['limit']]
    print(tag,total,'native playback streams,',len(records),'span records',flush=True)
    write(output/('span-'+tag+'.csv'),records)


def pair(dest,baseline=False):
    tags=TAGS[:2] if baseline else TAGS
    rows=[]
    for parts in zip(*(read(dest/('span-'+t+'.csv'))for t in tags),strict=True):
        header={k:v for k,v in parts[0].items()if k!='count'}
        assert all(all(q[k]==v for k,v in header.items())for q in parts)
        rows.append(header|dict(zip(tags,[q['count']for q in parts])))
    if not baseline:
        summaries=defaultdict(lambda:[0,0,0])
        for item in read(dest/'span-changes.csv'):
            for axis,value in [('total','all'),('family',item['family']),('instrument',item['instrument'])]:
                for limit in LIMITS:
                    a,b,c=[float(item[t])>limit for t in TAGS]
                    q=summaries[axis,value,item['kind'],item['hops'],str(limit)]
                    q[0]+=c>b
                    q[1]+=c<b
                    q[2]+=c-a
        for row in rows:
            vals=summaries.pop(tuple(row[k]for k in ['axis','value','kind','hops','limit']),[0,0,0])
            a,b,c=[int(row[t])for t in TAGS]
            assert vals[2]==c-a and vals[0]-vals[1]==c-b
            row.update(added=vals[0],removed=vals[1])
        assert not summaries
    write(dest/('span-baseline.csv' if baseline else 'span.csv'),rows)


def report(root):
    folder=root/'compact'
    for name in ['span-baseline.csv','span-dev13.csv','span-dev14.csv']:
        p=root/name
        if not p.exists():
            p=PAST['dev14'].parents[1]/'v0.1.1-dev15/bank'/name
        (folder/name).write_bytes(p.read_bytes())
    aggregate(root,'dev15',folder,True)
    pair(folder)


if __name__=='__main__':
    if sys.argv[1]=='join':
        pair(Path(sys.argv[2]),True)
    else:
        aggregate(Path(sys.argv[2]),sys.argv[1],Path(sys.argv[3]))
