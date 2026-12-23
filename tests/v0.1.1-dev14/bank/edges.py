"""Check target transitions near the dev13 target boundary."""
from collections import Counter,defaultdict
from pathlib import Path
import gzip
import sys
import math
from reference import read, write, ident, rings, batches
from recapture import PAST, TAGS


def compare(root):
    base=PAST['dev13']
    core=rings.sha((root/'native/core.a').read_bytes())
    out=root/'compact'
    by_stream=defaultdict(dict)
    for item in read(out/'three-edits.csv'):
        by_stream[ident(item)][int(item['sample'])]=[float(item[t+'_hz'])for t in TAGS]
    totals=defaultdict(Counter)
    changes=[]
    for name,rows in batches(root/'results/runs.csv.gz'):
        raw=gzip.decompress((root/'lab/cache'/core/name).read_bytes()).strip().split(b'\n\n')
        for row,block in zip(rows,raw,strict=True):
            assert rings.sha(block)==row['sha']
            key=ident(row)
            edited=by_stream.pop(key,{})
            prior=None
            values=Counter(starts=1)
            for line in block.splitlines()[1:]:
                s,v,hz,target,*_=line.split(b',')
                if v!=b'1':
                    prior=None
                    continue
                sample=int(s)
                value=float(hz)
                frequencies=edited.pop(sample,[value]*3)
                assert frequencies[-1]==value
                target=float(target)
                near=44<=abs(1200*math.log2(frequencies[1]/target))<=56.000001
                values['tracked']+=1
                if near:
                    values['edge_readings']+=1
                    values['edge_starts']=1
                if prior and (near or prior[2]):
                    last,before,_=prior
                    kind='same' if target==before else ('adjacent' if abs(1200*math.log2(target/before))<101 else 'leap')
                    d=[1200*math.log2(x/y)for x,y in zip(frequencies,last)]
                    values[kind]+=1
                    for threshold in (1,3,5):
                        for t,step in zip(TAGS,d):
                            values[kind+'_'+t+'_over'+str(threshold)]+=abs(step)>threshold
                    if len(set(d))>1:
                        values[kind+'_edited']+=int(d[1]!=d[2])
                        changes.append(dict(zip(rings.KEY,key))|dict(sample=sample,kind=kind)|dict(zip(TAGS,d)))
                prior=frequencies,target,near
            assert not edited
            for axis in ['all','family','mode','rate','panel','route']:
                totals[axis,row.get(axis,'all')].update(values)
    assert not by_stream
    report=[]
    for r in read(base/'boundary-steps.csv'):
        axis,value,kind=[r[k]for k in ('axis','value','kind')]
        c=totals[axis,value]
        outrow=dict(axis=axis,value=value,kind=kind)
        for field in ('starts','tracked','edge_starts','edge_readings'):
            outrow[field]=c[field]
        outrow.update(pairs=c[kind],edited=c[kind+'_edited'])
        for threshold in (1,3,5):
            for tag in TAGS:
                column=tag+'_over'+str(threshold)
                outrow[column]=c[kind+'_'+column]
        report.append(outrow)
    write(out/'boundary-steps.csv',report)
    write(out/'boundary-edits.csv',changes,[*rings.KEY,'sample','kind',*TAGS])
    print('Near-boundary edits',len(changes),flush=True)


if __name__=='__main__':
    compare(Path(sys.argv[1]))
