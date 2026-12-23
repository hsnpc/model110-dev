"""Compare the first 32,470 ordinary starts before and after the half-window guard."""
import argparse
from pathlib import Path
from reference import read,write,ident,content_hash
import rings

def compare(left,right,dest):
    matches=[]
    changed=[]
    versions=[rings.sha((root/'native/core.a').read_bytes()) for root in (left,right)]
    for folder in (left,right):
        assert content_hash(folder/'results/inputs.csv.gz')==content_hash(left/'results/inputs.csv.gz')
    def ordinary(folder):
        p=folder/'results'
        source=p/'native.csv.gz' if (p/'native.csv.gz').exists() else p/'runs.csv.gz'
        for row in read(source):
            if row['panel']=='native':
                yield row
    labels=onsets=0
    for x,y in zip(ordinary(left),ordinary(right),strict=True):
        assert ident(x)==ident(y)
        labels+=int(any(x[k]!=y[k] for k in ('early','late','end')))
        onsets+=int(x['first_ms']!=y['first_ms'])
        matches.append(x['sha']==y['sha'])
        if x['sha']!=y['sha']:
            changed.append(dict(zip(rings.KEY,ident(x))) | dict(provisional=x['sha'],dev7=y['sha']))
    assert len(matches)==32470
    ticks=list(zip(read(left/'results/errors.csv.gz'),read(right/'results/errors.csv.gz'),strict=True))
    assert len(ticks)==229790
    for x,y in ticks:
        assert all(x[k]==y[k] for k in ('id','rate','route','mode','tick','ms'))
    fields=dict(provisional=versions[0],dev7=versions[1],starts=len(matches),changed_streams=len(matches)-sum(matches),
                changed_labels=labels,changed_first_locks=onsets,ticks=len(ticks),
                changed_errors=sum(x['error']!=y['error'] for x,y in ticks))
    write(dest/'guard.csv',[fields])
    write(dest/'guard-streams.csv',changed,[*rings.KEY,'provisional','dev7'])
    print('Guard check',fields,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('provisional','final','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    compare(args.provisional,args.final,args.out)
