"""Verify the separate bank and export only counts and file hashes."""
import hashlib, csv, sys
from pathlib import Path
from collections import Counter
audio,out=map(Path,sys.argv[1:])
with (audio/'catalog.csv').open() as fh:
    rows=list(csv.DictReader(fh))
assert len(rows)==len(set(r['id'] for r in rows))==3247
for r in rows:
    assert hashlib.sha256((audio/r['clip']).read_bytes()).hexdigest()==r['clip_sha256']
with (out/'catalog-counts.csv').open('w') as f:
    w=csv.writer(f)
    w.writerow(['collection','instrument','verified_clips'])
    for (k,i),n in sorted(Counter((r['source'],r['instrument']) for r in rows).items()):
        w.writerow([k,i,n])
print('Verified',len(rows),'clips,',len(set(r['instrument'] for r in rows)),'instrument labels,',
      len(set(r['source'] for r in rows)),'collections')
