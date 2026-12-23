"""Fixed return positions plus independent short-term tracking continuity."""
from collections import Counter, defaultdict
import gzip
import math
from reference import batches, ident, read, write, REF
from compare import suite
from rings import KEY, sha


def fixed_edges(root, dest, core):
    expected = defaultdict(list)
    for row in read(REF/'fixed-returns.csv'):
        if row['comparable']=='1':
            expected[ident(row)].append(row)
    assert sum(map(len,expected.values()))==46
    tests = []
    for name, rows in batches(root/'results/runs.csv.gz'):
        if not any(ident(r) in expected for r in rows):
            continue
        raw = gzip.decompress((root/'lab/cache'/core/name).read_bytes()).strip().split(b'\n\n')
        for row, block in zip(rows,raw,strict=True):
            keys=expected.pop(ident(row),[])
            if not keys:
                continue
            assert sha(block)==row['sha']
            trace=[line.split(b',') for line in block.splitlines()[1:]]
            before={int(b[0]):(a,b) for a,b in zip(trace,trace[1:])}
            for item in keys:
                a,b=before[int(item['sample'])]
                ok=a[1]==b[1]==b'1' and a[3]==b[3]
                step=1200*math.log2(float(b[2])/float(a[2])) if ok else ''
                tests.append({k:item[k] for k in (*KEY,'sample','dev9_step_c','guide_step_c')}|
                             dict(dev12_step_c=step, comparable=int(ok)))
    assert not expected
    write(dest/'fixed-returns.csv',tests)
    for key in ('dev9_step_c','dev12_step_c'):
        steps = [abs(float(t[key])) for t in tests if t[key]!='']
        print(key,len(steps),sum(x>1 for x in steps),max(steps),flush=True)


def movement(x,tol):
    """Anchor at the third hit. A lost signal is scored separately."""
    count=0
    for j,v in enumerate(x):
        count=count+1 if v is not None and abs(v)<=tol else 0
        if count>=3:
            return j
    return None


def track_stats(left,right,tol):
    first=movement(left,tol)
    arr=movement(right,tol)
    result=dict(dev9_arrived=int(first is not None),dev12_arrived=int(arr is not None),
                earlier=int(first is not None and arr is not None and arr<first),
                later=int(first is not None and arr is not None and arr>first),
                lost=int(first is not None and arr is None),new=int(first is None and arr is not None))
    if first is not None and first+3<len(left):
        result['followup']=1
        for version,trace in [('dev9',left),('dev12',right)]:
            after=trace[first+1:]
            result[version+'_missing']=int(None in after)
            result[version+'_departure']=int('xxx' in ''.join('x' if v is not None and abs(v)>tol
                                                               else '-' for v in after))
            result[version+'_continuous']=int(all(v is not None and abs(v)<=tol for v in after))
            result[version+'_hits']=sum(v is not None and abs(v)<=tol for v in after)
        result['samples']=len(left)-first-1
    return result


def consecutive(path):
    """Separate source-guide runs at unsupported 100 ms ticks."""
    previous=None
    for row in read(path):
        key=tuple(row[k] for k in ('id','rate','route','mode'))
        if key!=previous or int(row['tick'])!=stop+100:
            if previous is not None:
                yield previous, ticks, errors
            ticks, errors = [], []
        ticks.append(int(row['tick']))
        errors.append(float(row['error']) if row['error'] else None)
        previous=key
        stop=ticks[-1]
    if previous is not None:
        yield previous, ticks, errors


def continuity(base,test,dest):
    left=consecutive(base/'errors.csv.gz')
    right=consecutive(test/'errors.csv.gz')
    buckets=defaultdict(Counter)
    changes=[]
    count=0
    for (key,ticks,x),(second,times,y) in zip(left,right,strict=True):
        assert key==second and ticks==times
        count+=len(ticks)
        if len(ticks)<6:
            continue
        family=suite.catalog[key[0]]['family']
        for tol in (1,5):
            result=track_stats(x,y,tol)
            for group in ('All',family):
                bucket=buckets[tol,group]
                bucket.update(segments=1)
                bucket.update(result)
            if x!=y:
                changes.append(dict(zip(('id','rate','route','mode'),key))|
                               dict(start=ticks[0],stop=ticks[-1],band=tol,**result))
    assert count==229790
    stats=[dict(band=tol,family=family,**c) for (tol,family),c in sorted(buckets.items())]
    fields=list(dict.fromkeys(k for row in stats for k in row))
    write(dest/'continuity.csv',[{k:r.get(k,0) for k in fields} for r in stats])
    columns=['id','rate','route','mode','start','stop','band']+fields[3:]
    write(dest/'continuity-changes.csv',changes,columns)
    print('Support segments', [r for r in stats if r['family']=='All'])


def compare(root,dest,core):
    fixed_edges(root,dest,core)
    continuity(root/'base/bank',root/'results',dest)
