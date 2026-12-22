"""Build a self-contained short-trace explorer from the paired endpoint tables."""
from pathlib import Path
import sys
import csv
import json
import gzip
from collections import defaultdict

HERE=Path(__file__).resolve().parent
DEV=HERE.parents[1]
OLD=DEV/'validation/v0.1.0/motion/rec'
def read(p):
    with p.open(newline='') as stream:
        return list(csv.DictReader(stream))
def key(r):
    return (r['id'],r['mode'],r['path'])
def samples(p):
    rows=defaultdict(list)
    with gzip.open(p/'frames.csv.gz','rt') as stream:
        for r in csv.DictReader(stream):
            rows[key(r)].append(r)
    return rows
def make(out):
    fld=out/'short'
    a,b=samples(OLD),samples(fld)
    clip={r['id']:r for r in read(fld/'manifest.csv')}
    records=[]
    for r in read(fld/'paired.csv'):
        info=clip[r['id']]
        stream=[]
        for x,y in zip(a.pop(key(r)),b.pop(key(r)),strict=True):
            assert x['sample']==y['sample'] and x['control_mapped_c']==y['control_mapped_c']
            def val(x,k):
                return round(float(x[k]),5) if x[k] else None
            stream.append([round(float(x['t_s'])*1e3,2),val(x,'expected_c'),
                           val(x,'control_mapped_c'),val(x,'source_spectral_c'),
                           val(x,'warped_c'),val(y,'warped_c')])
        row={k:r[k] for k in ('mode','family','path','id','amp','limit_c','end_n',
                               'held_17','held_1','held_2','held_5_1','held_5_2','changed',
                               'settle_ms_1','settle_ms_2','max_c_1','max_c_2')}
        row.update(title=info['kind']+' '+info['note'],source=info['source'],s=stream)
        records.append(row)
    assert not a and not b and len(records)==738
    page=(HERE/'explorer.template').read_text()
    packed=json.dumps(records,separators=(',',':'),ensure_ascii=False).replace('</','<\\/')
    (out/'index.html').write_text(page.replace('__DATA__',packed),encoding='utf-8')
if __name__=='__main__':
    make(Path(sys.argv[1]))
