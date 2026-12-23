"""Check input identity and output hashes against the dev9 off-grid manifest."""
from pathlib import Path
import csv, hashlib, io, sys
root = Path(__file__).resolve().parents[2] / 'validation'
def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))
def index(row):
    return tuple(row[k] for k in ('id','path','route'))
before = read(root/'v0.1.1-dev9/offgrid/paired.csv')
assert len({index(r) for r in before}) == 2688 == len(before)
def save(rows,file=None):
    f=io.StringIO()
    w=csv.DictWriter(f, list(rows[0]))
    w.writeheader()
    w.writerows(rows)
    data=f.getvalue().encode()
    if file:
        file.write_bytes(data)
    return [hashlib.sha256(s).hexdigest() for s in (data,data.replace(b'\r\n',b'\n'))]

if len(sys.argv)>1:
    out = Path(sys.argv[2])
    out.mkdir(parents=True,exist_ok=True)
    paired=[]
    for a,b in zip(before,read(Path(sys.argv[1])/'hashes.csv'),strict=True):
        assert index(a)==index(b) and a['pcm']==b['pcm']
        paired.append(dict(zip(('id','path','route'),index(a)),pcm=a['pcm'],dev9=a['dev9'],dev11=b['stream']))
    save(paired,out/'paired.csv')
    print(len(paired), 'streams, changed',sum(r['dev9']!=r['dev11'] for r in paired))
