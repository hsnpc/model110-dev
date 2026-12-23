"""Reconstruct dev6 off-grid hashes from checked release deltas, then compare."""
from pathlib import Path
import csv, hashlib, io, sys
root = Path(__file__).resolve().parents[2] / 'validation'
def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))
def index(row):
    return tuple(row[k] for k in ('id','path','route'))
before = read(root/'v0.1.1-dev1/travel/hashes.csv')
records = {index(r):r for r in before}
assert len(records) == 2688
for i in range(2,7):
    rel = root/f'v0.1.1-dev{i}'/('motion' if i<5 else 'safety/motion')
    for row in read(rel/'changed-streams.csv'):
        if row['panel'] == 'travel':
            old = records[index(row)]
            assert old['stream'] == row[f'dev{i-1}']
            old['stream'] = row[f'dev{i}']
expected = next(r['dev6_sha256'] for r in read(rel/'identity.csv') if r['panel']=='travel')
def save(rows,file=None):
    f=io.StringIO()
    w=csv.DictWriter(f, list(rows[0]))
    w.writeheader()
    w.writerows(rows)
    data=f.getvalue().encode()
    if file:
        file.write_bytes(data)
    return [hashlib.sha256(s).hexdigest() for s in (data,data.replace(b'\r\n',b'\n'))]
assert expected in save(before)
if len(sys.argv)>1:
    out = Path(sys.argv[2])
    out.mkdir(parents=True,exist_ok=True)
    paired=[]
    for a,b in zip(before,read(Path(sys.argv[1])/'hashes.csv'),strict=True):
        assert index(a)==index(b) and a['pcm']==b['pcm']
        paired.append(dict(zip(('id','path','route'),index(a)),pcm=a['pcm'],dev6=a['stream'],dev7=b['stream']))
    save(paired,out/'paired.csv')
    print(len(paired), 'streams, changed',sum(r['dev6']!=r['dev7'] for r in paired))
