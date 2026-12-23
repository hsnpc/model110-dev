"""Authenticate the two archived safety references before reusing their data."""
from pathlib import Path
from hashlib import sha256
from legacy import ROOT,save,read
import sys

def attest(dest):
    rows=[]
    for v in ('dev13','dev14'):
        base=ROOT/'validation'/('v0.1.1-'+v)
        prefix=str(base.relative_to(ROOT))+'/safety/'
        manifest=base/'checksums.sha256'
        for line in manifest.read_text().splitlines():
            expected,name=line.split(maxsplit=1)
            if not name.startswith(prefix) or not name.endswith('.csv'):continue
            f=ROOT/name
            code=sha256(f.read_bytes()).hexdigest()
            assert code==expected,name
            rows.append(dict(reference=v,path=name,rows=len(read(f)),sha256=code))
    assert {r['reference']for r in rows}=={'dev13','dev14'}
    save(dest/'baselines.csv',rows)

if __name__=='__main__':attest(Path(sys.argv[1]))
