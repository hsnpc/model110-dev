"""Compare the optional interrupted pilot cache with dev4 and the full final run."""
import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
from pathlib import Path

from reference import batches, content_hash, write


def compare(root, pilot, dest):
    pilot_id=content_hash(pilot/'native/core.a')
    final_id=content_hash(root/'native/core.a')
    totals=defaultdict(Counter)
    ledgers=[]
    for name,rows in batches(root/'base/bank/runs.csv.gz'):
        file=pilot/'lab/cache'/pilot_id/name
        if not file.is_file():
            continue
        final=root/'lab/cache'/final_id/name
        x=gzip.decompress(file.read_bytes()).strip().split(b'\n\n')
        y=gzip.decompress(final.read_bytes()).strip().split(b'\n\n')
        ledgers.append(dict(batch=name,starts=len(rows),pilot=content_hash(file),
                            final=content_hash(final)))
        for record,before,after in zip(rows,x,y,strict=True):
            flags=dict(starts=1,pilot_changed=int(sha256(before).hexdigest()!=record['sha']),
                       final_changed=int(sha256(after).hexdigest()!=record['sha']),
                       differences=int(before!=after),observations=0,other_fields=0)
            for old,new in zip(before.splitlines(),after.splitlines(),strict=True):
                if old==new:
                    continue
                a,b=old.split(b','),new.split(b',')
                flags['observations']+=1
                if a[:2]!=b[:2] or a[3:]!=b[3:]:
                    flags['other_fields']+=1
            for label in ('All',record['family']):
                totals[label].update(flags)
    assert totals['All']['starts']==sum(r['starts'] for r in ledgers)
    write(dest/'pilot.csv',[dict(family=k,**values,pilot_core=pilot_id,final_core=final_id)
                            for k,values in sorted(totals.items())])
    write(dest/'pilot-batches.csv',ledgers)
    print(totals['All'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('root','pilot','dest'):
        parser.add_argument('--'+key,type=Path,required=True)
    args=parser.parse_args()
    compare(args.root,args.pilot,args.dest)
