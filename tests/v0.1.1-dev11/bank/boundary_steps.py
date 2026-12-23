"""Measure transitions near a target boundary. Keep the same opportunities for both engines."""
from collections import Counter,defaultdict
from pathlib import Path
import math,sys,gzip
from reference import REF,batches,ident,read,write,rings

def paired_steps(root, cache, candidate):
    # Only the published frequency may have changed. Restore the other build
    # and check exact historical bytes before using its fixed positions.
    out=root/'compact'
    if candidate:
        from stability import restore
    def stream():
        table = (root/'results' if candidate else root/'base/bank')/'runs.csv.gz'
        for name,rows in batches(table):
            blocks=gzip.decompress((cache/name).read_bytes()).strip().split(b'\n\n')
            for row,block in zip(rows,blocks,strict=True):
                assert rings.sha(block)==row['sha']
                new[ident(row)]=block
                yield ident(row),block
    totals=defaultdict(Counter)
    new={}
    streams=restore(stream(),out,11) if candidate else stream()
    events=[]
    keys=tuple(rings.KEY)+('family','instrument','note','sample')
    for row,(key,before) in zip(read(root/'base/bank/runs.csv.gz'),streams,strict=True):
        assert key==ident(row) and rings.sha(before)==row['sha']
        after=new.pop(key)
        c=Counter(starts=1)
        last=None
        for a,b in zip(before.splitlines()[1:],after.splitlines()[1:],strict=True):
            fields=a.split(b',')
            other=fields if before==after else b.split(b',')
            assert fields[:2]==other[:2] and fields[3:]==other[3:]
            if fields[1]!=b'1':
                last=None
                continue
            k,h,h2,target=int(fields[0]),float(fields[2]),float(other[2]),float(fields[3])
            distance=1200*math.log2(h/target)
            near=44<=abs(distance)<=56.000001
            if near:
                c['edge_readings']+=1
                c['edge_starts']=1
            c['tracked']+=1
            if last is not None and (last[3] or near):
                if last[2]==target:
                    category='same'
                elif abs(1200*math.log2(last[2]/target))<101:
                    category='adjacent'
                else:
                    category='leap'
                x,y=(1200*math.log2(h/last[0]),1200*math.log2(h2/last[1]))
                c[category]+=1
                if x!=y:
                    c[category+'_edited']+=1
                    events.append(dict(zip(rings.KEY,key),family=row['family'],instrument=row['instrument'],
                        note=row['note'],sample=k,kind=category,dev9_step=x,dev11_step=y))
                for threshold in (1,3,5):
                    p=category+'_over'+str(threshold)
                    old=abs(x)>threshold
                    current=abs(y)>threshold
                    c[p]+=old
                    c[p+'_added']+=int(current and not old)
                    c[p+'_removed']+=int(old and not current)
            last=h,h2,target,near
        for tag in [('all','all')]+[(k,row[k]) for k in ('family','mode','rate','panel','route')]:
            totals[tag].update(c)
    assert not new and totals['all','all']['starts']==69390
    rows=[]
    for label,c in sorted(totals.items()):
        for kind in ('same','adjacent','leap'):
            row=dict(axis=label[0],value=label[1],kind=kind)
            for field in ('starts','tracked','edge_starts','edge_readings'):
                row[field]=c[field]
            row.update(pairs=c[kind],edited=c[kind+'_edited'])
            for threshold in (1,3,5):
                p=kind+'_over'+str(threshold)
                add,drop=c[p+'_added'],c[p+'_removed']
                row['baseline_over'+str(threshold)]=c[p]
                if candidate:
                    row['dev11_over'+str(threshold)]=c[p]+add-drop
                    row['added_'+str(threshold)]=add
                    row['removed_'+str(threshold)]=drop
            rows.append(row)
            if label[0]=='all':print(row)
    if candidate:
        write(out/'boundary-steps.csv',rows)
        write(out/'boundary-edits.csv',events,[*keys,'kind','dev9_step','dev11_step'])
    else:
        write(root/'boundary-baseline.csv',rows)
if __name__=='__main__':
    root=Path(sys.argv[1])
    cache=root/'lab/cache'/rings.sha((root/'native/core.a').read_bytes()) if len(sys.argv)==2 else Path(sys.argv[2])
    paired_steps(root,cache,len(sys.argv)==2)
