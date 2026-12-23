"""Count all trial and frame differences, including the stationary and paused paths."""
from pathlib import Path
import gzip, csv, hashlib, io, sys

def load(path):
    payload = path.read_bytes()
    if path.suffix == '.gz':
        payload = gzip.decompress(payload)
    return hashlib.sha256(payload).hexdigest(), csv.reader(io.StringIO(payload.decode()))

def audit(inputs, dest):
    plans = [('synthetic', 'frames.csv.gz', 73710), ('synthetic', 'trials.csv', 546),
             ('synthetic', 'rings.csv', 2184), ('shapes', 'hops.csv.gz', 37080),
             ('shapes', 'trials.csv', 360)]
    with (dest/'control-audit.csv').open('w') as f, (dest/'control-deltas.csv').open('w') as g:
        w, delta = (csv.writer(h,lineterminator='\n') for h in (f,g))
        w.writerow(['suite','file','rows','rows_changed','dev9_decoded_sha256','dev10_decoded_sha256'])
        delta.writerow(['suite','file','data_row','field','dev9','dev10'])
        for group,file,expected in plans:
            (ha,a),(hb,b) = [load(p/'observed/controls'/group/file) for p in inputs]
            fields = next(a)
            assert fields == next(b)
            count = changed = 0
            for x,y in zip(a,b,strict=True):
                count += 1
                if x != y:
                    changed += 1
                    for col,before,after in zip(fields,x,y,strict=True):
                        if before != after:
                            assert col not in ('id','scene','job','mode','path','pcm_sha256','ms','t_s','reference_c')
                            delta.writerow([group,file,count,col,before,after])
            assert count == expected
            w.writerow([group,file,count,changed,ha,hb])
            print(group,file,count,changed)
if __name__ == '__main__':
    a,b,out = map(Path,sys.argv[1:])
    audit((a,b),out)
