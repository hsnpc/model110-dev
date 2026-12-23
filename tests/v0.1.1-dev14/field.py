"""Compare private recordings to the complete archived dev9 callback hashes."""
import csv, hashlib, sys
from pathlib import Path
root = Path(__file__).resolve().parents[2]
home, out = map(Path,sys.argv[1:])
out.mkdir(exist_ok=True,parents=True)
def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

original = read(root/'validation/v0.1.1-dev9/controls/field.csv')
candidate = read(home/'observed/field/native/streams.csv')
both = []
for x,y in zip(original,candidate,strict=True):
    assert x['trace']==y['trace'] and x['hops']==y['hops']
    f=home/'field'/y['driver']/(x['trace']+'.csv')
    assert sha(home/'field/field_play')==y['driver']
    assert sha(f)==y['sha256_18'] and f.read_bytes().count(b'\n')==int(y['hops'])+1
    both.append(dict(trace=x['trace'],hops=x['hops'],dev9=x['dev9'],dev14=sha(f)))
assert len(both)==81 and sum(int(r['hops']) for r in both)==405906
with (out/'field.csv').open('w') as f:
    w=csv.DictWriter(f,list(both[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(both)
print('Private captures differing from dev9',sum(r['dev9']!=r['dev14'] for r in both))
