"""Check exact historical inputs and original arm identities for each derivative output."""
from pathlib import Path
from hashlib import sha256
import csv,sys
from check import read

def attest(path):
    base=Path(__file__).resolve().parents[3]/'validation/v0.1.1-dev12'
    with (base/'checksums.sha256').open()as stream:
        hashes={s.split()[1]:s.split()[0]for s in stream}
    results=[]
    for q in ['controls/neighbors.csv','safety/inventory.csv','safety/builds.csv','safety/beat-tables.csv',
              *['safety/'+d+'/dev'+str(i)+'.csv'for d in ('late','recorded','turns','unisons')for i in (11,12)]]:
        f=base/q
        key='validation/v0.1.1-dev12/'+q
        sha=sha256(f.read_bytes()).hexdigest()
        assert sha==hashes[key]
        results.append(dict(input=key,rows=len(read(f)),sha256=sha))
    with (path/'baselines.csv').open('w')as fh:
        w=csv.DictWriter(fh,list(results[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(results)

if __name__=='__main__':attest(Path(sys.argv[1]))
