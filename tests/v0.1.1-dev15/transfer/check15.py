"""Recompute hashes from native snapshots in the exact 17-digit player format."""
from pathlib import Path
from itertools import groupby
from hashlib import sha256
import numpy as np
import sys,csv

def check(root,versions):
    for group in ('series','boundary','timbre','unseen','reserve','branch','fresh','release'):
        for v in versions:
            path=root/group/v
            seen=0
            with (path/'streams.csv').open() as h:
                for key,rows in groupby(csv.DictReader(h),lambda q:q['key']):
                    with np.load(path/(key+'.npz')) as f:
                        for row in rows:
                            sample=row['mode']
                            if group!='boundary':sample=row['sign']+'_'+sample
                            if group=='timbre':sample=row['color']+'_'+sample
                            x=f[sample][:,:30]
                            assert len(x)==int(row['frames'])
                            encoded='\n'.join(','.join('%.17g'%y for y in r)for r in x).encode()
                            assert sha256(encoded).hexdigest()==row['stream'],(group,v,row)
                            assert sha256(x[:,6:].tobytes()).hexdigest()==row['rings']
                            assert sha256(x[:,[0,1,3]].tobytes()).hexdigest()==row['detection']
                            seen+=1
            print(group,v,seen,'native streams authenticated',flush=True)
if __name__=='__main__':check(Path(sys.argv[1]),sys.argv[2:])
