"""Score ordinary and shifted starts against the same offline acoustic guide."""
from collections import Counter,defaultdict
import gzip
import math
import sys
from pathlib import Path

from reference import read,write,batches,ident
import rings
from returns import track_stats,movement


def measure(row, block, guide, edits):
    hz={}
    for line in block.splitlines()[1:]:
        sample,flag,value,*rest=line.split(b',')
        hz[int(sample)]=float(value)
        assert (float(value)>0)==(flag==b'1')
    diff=edits.get(ident(row),{})
    for sample,(_,new) in diff.items():
        assert hz[sample]==new
    sr=int(row['rate'])
    step=1050 if sr==44100 else 1144
    start=sr//2+int(row['pad'])
    for ms,base in guide:
        expected=start+sr*ms//1000
        before=expected//step*step
        sample=before if 2*(expected-before)<=step else before+step
        y=hz[sample]
        x=diff.get(sample,(y,y))[0]
        def cents(f):
            return round(1200*math.log2(f/base),4) if f else None
        yield ms,sample,cents(x),cents(y)


def score(root,dest,core):
    guide=defaultdict(list)
    for item in read(root/'results/spectral.csv.gz'):
        if int(item['eligible']):
            guide[item['id']].append((int(item['ms']),float(item['guide'])))
    edits=defaultdict(dict)
    for r in read(dest/'changed.csv'):
        edits[ident(r)][int(r['sample'])]=float(r['dev9_hz']),float(r['dev15_hz'])
    # Every stream with a changed digest is replayed twice and fully diffed by
    # recapture.run. The old values can be recovered without a second PCM cache.
    assert set(edits)=={ident(r) for r in read(dest/'changed-streams.csv')}
    base=iter(read(root/'base/bank/errors.csv.gz'))
    new=iter(read(root/'results/errors.csv.gz'))
    by_group=defaultdict(Counter)
    aggregate=defaultdict(Counter)
    diffs=[]
    timing=[]
    cases=0
    for name,rows in batches(root/'results/runs.csv.gz'):
        path=root/'lab/cache'/core/name
        blocks=gzip.decompress(path.read_bytes()).strip().split(b'\n\n')
        for r,block in zip(rows,blocks,strict=True):
            assert rings.sha(block)==r['sha']
            cases+=1
            buckets=[('total','All'),('family',r['family']),('panel',r['panel']),('mode',r['mode']),
                     ('route',r['route']),('band',r['band']),('instrument',r['instrument'])]
            totals=Counter(starts=1,ticks=0,missing=0,changed=0,closer=0,farther=0,
                           dev9_within_1=0,dev15_within_1=0,dev9_within_5=0,dev15_within_5=0)
            segments=[]
            meta={k:r[k] for k in (*rings.KEY,'family','instrument','note')}
            for ms,sample,x,y in measure(r,block,guide[r['id']],edits):
                totals['ticks']+=1
                assert (x is None)==(y is None)
                if r['panel']=='native':
                    for file,val in ((base,x),(new,y)):
                        ref=next(file)
                        assert all(ref[k]==r[k] for k in ('id','rate','route','mode'))
                        assert int(ref['tick'])==ms
                        assert (float(ref['error']) if ref['error'] else None)==val
                if not segments or segments[-1][-1][0]!=ms-100:
                    segments.append([])
                segments[-1].append((ms,x,y))
                if x is None:
                    totals['missing']+=1
                    continue
                for tol in (1,5):
                    totals[f'dev9_within_{tol}']+=abs(x)<=tol
                    totals[f'dev15_within_{tol}']+=abs(y)<=tol
                if x!=y:
                    totals['changed']+=1
                    totals['closer']+=abs(x)>abs(y)
                    totals['farther']+=abs(x)<abs(y)
                    diffs.append(dict(meta,tick=ms,sample=sample,dev9_c=x,dev15_c=y))
            for group in buckets:
                by_group[group].update(totals)
            for seg in segments:
                if len(seg)<6: continue
                ticks,left,right=zip(*seg)
                for tol in (1,5):
                    stats={k.replace("dev12","dev15"):v for k,v in track_stats(left,right,tol).items()}
                    stats['segments']=1
                    for group in buckets:
                        aggregate[*group,tol].update(stats)
                    if left!=right:
                        def first(errors):
                            j=movement(errors,tol)
                            return ticks[j] if j is not None else ''
                        timing.append(dict(meta,tolerance=tol,start=ticks[0],stop=ticks[-1],
                                           dev9_first=first(left),dev15_first=first(right),
                                           dev9_departure=stats.get('dev9_departure',''),
                                           dev15_departure=stats.get('dev15_departure','')))
    assert next(base,None)==next(new,None)==None
    assert cases==69390 and by_group['panel','native']['ticks']==229790
    assert by_group['panel','native']['changed']==sum(1 for r in read(dest/'guide-changes.csv') if r['source']=='spectral')
    write(dest/'all-starts.csv',[dict(axis=k,value=v,**totals) for (k,v),totals in sorted(by_group.items())])
    write(dest/'all-starts-changes.csv',diffs,[*meta,'tick','sample','dev9_c','dev15_c'])
    write(dest/'all-starts-timing-changes.csv',timing,
          [*meta,'tolerance','start','stop','dev9_first','dev15_first','dev9_departure','dev15_departure'])
    fields=list(aggregate['total','All',1])
    summary=[dict(axis=k,value=v,tolerance=tol,**{col:s[col] for col in fields})
             for (k,v,tol),s in sorted(aggregate.items())]
    write(dest/'all-starts-timing.csv',summary)
    print('All starts',by_group['total','All'],flush=True)
    for r in summary:
        if r['axis']=='total':
            print('Timing',r,flush=True)


if __name__=='__main__':
    root=Path(sys.argv[1])
    score(root,root/'compact',rings.sha((root/'native/core.a').read_bytes()))
