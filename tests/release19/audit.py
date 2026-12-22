"""Compare frozen 0.1.0 outputs with the corresponding 0.0.18 tables."""
from pathlib import Path
import gzip,csv
root=Path(__file__).resolve().parents[2]/'validation'
old,new=root/'v018',root/'v0.1.0'
def read(f):
    with f.open() as fd:return list(csv.DictReader(fd))
def data(f):
    return gzip.decompress(f.read_bytes()) if f.suffix=='.gz' else f.read_bytes()
bank=read(new/'bank.csv')
assert len(bank)==6494 and len(set(r['id']for r in bank))==3247
assert len(set(r['family']for r in bank))==8
assert all(r['before']==r['after'] for r in bank)
print('Bank labels identical for all 6494 streams')
for f in (new/'controls').glob('*/*'):
    if f.suffix in ['.gz','.csv']:
        assert data(f)==data(old/f.relative_to(new)),f
for path in ('runs','extensions'):
    assert data(new/'tails'/('v0100-'+path+'.csv'))==data(old/'tails'/('v018-'+path+'.csv'))
for f in ('endpoints','protections','tuning','piano','attacks'):
    assert data(new/'field'/(f+'.csv'))==data(old/'field'/(f+'.csv'))
def field(v):
    return {r['trace']:r['sha256_18'] for r in read(v/'field/streams.csv')}
assert len(field(new))==81 and field(new)==field(old)
assert data(new/'motion/rec/frames.csv.gz')==data(old/'controls/recorded/frames.csv.gz')
print('Matched controls, decay windows, private traces and short movement frames')
