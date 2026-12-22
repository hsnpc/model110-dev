"""Count usable recording durations and public output runs in a dev3 stream archive."""
import argparse
from collections import Counter,defaultdict
import gzip
from pathlib import Path
import hashlib
from reference import CORE,batches,write
from compare import suite


def measure(args):
    totals=defaultdict(Counter)
    for name,rows in batches(args.root/'base/bank/runs.csv.gz'):
        blocks=gzip.decompress((args.cache/CORE/name).read_bytes()).strip().split(b'\n\n')
        for r,b in zip(rows,blocks,strict=True):
            assert hashlib.sha256(b).hexdigest()==r["sha"]
            lines=b.splitlines()[1:]
            sr=int(r['rate'])
            start=sr//2+int(r['pad'])
            hop=(1050 if sr==44100 else 1144)
            n,active,stable,peak,last=0,0,0,0,b''
            for i,line in enumerate(lines):
                j,ok,hz,target,_=line.split(b',',4)
                assert int(j)==(i+1)*hop
                if not 0<=int(j)-start<round(sr*float(suite.catalog[r["id"]]["available_ms"])/1000):continue
                n+=1
                if ok==b'1':
                    stable=1+stable*(target==last)
                    last=target
                    peak=max(peak,stable)
                    if i>=43:active+=1
                else:stable=0
            for group in ('all',r['family']):
                c=totals[group]
                c.update(dict(trials=1,all_callbacks=len(lines),post_onset_callbacks=n,
                              all_ge44=int(len(lines)>=44),all_gt44=int(len(lines)>44),
                              after_atleast44=int(n>=44),after_over44=int(n>44),
                              voiced_at44_or_later=int(active>0),fixed_target24=int(peak>=24),
                              fixed_target44=int(peak>=44),fixed_target_over44=int(peak>44)))
    result=[dict(group=k,**v) for k,v in sorted(totals.items())]
    write(args.out,result)
    print(result[-1])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('root','cache','out'):
        p.add_argument('--'+arg,type=Path,required=True)
    measure(p.parse_args())
