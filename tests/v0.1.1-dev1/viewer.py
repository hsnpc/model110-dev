"""Build the standalone native onset explorer with no audio or remote resources."""
import csv,gzip,json,sys
from pathlib import Path
here=Path(__file__).resolve().parent
v=Path(sys.argv[1]) if len(sys.argv)>1 else here.parents[1]/'validation/v0.1.1-dev1'
def read(p):
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:return list(csv.DictReader(f))
chs=sorted(set((r['rate'],r['route'],r['mode']) for r in read(v/'bank/starts.csv')))
assert len(chs)==10
items={}
for r in read(v/'bank/runs.csv.gz'):
    if r['panel']!='native':continue
    x=items.setdefault(r['id'],[r[k] for k in ['id','family','instrument','note','band','source','review']]+[{}])
    idx=chs.index((r['rate'],r['route'],r['mode']))
    x[7][idx]=[r['early'],r['late'],r['end'],round(float(r['first_ms']),1) if r['first_ms'] else None]
assert len(items)==3247 and all(len(x[7])==10 for x in items.values())
data=json.dumps([chs,list(items.values())],ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
(v/'index.html').write_text((here/'viewer.template').read_text().replace('/*INPUT*/',data))
