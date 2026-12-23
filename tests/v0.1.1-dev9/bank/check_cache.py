"""Verify every archived dev8 stream block when the previous full replay is available."""
from pathlib import Path
import gzip, sys
from reference import batches, check_base, CORE, rings
root,cache=map(Path,sys.argv[1:])
check_base(root)
n=0
for name,rows in batches(root/'runs.csv.gz'):
    data=gzip.decompress((cache/CORE/name).read_bytes()).strip().split(b'\n\n')
    for r,block in zip(rows,data,strict=True):
        assert r['sha']==rings.sha(block)
        n+=1
assert n==69390
print('Verified',n,'dev8 MONO stream digests with no mismatches.')
