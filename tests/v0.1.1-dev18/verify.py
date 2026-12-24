"""Integrity and consistency checks requiring only the Python standard library."""
from pathlib import Path
import hashlib,csv,json,gzip
root=Path(__file__).resolve().parents[2]
v=root/'validation/v0.1.1-dev18'
def read(name):
 p=v/name
 with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:return list(csv.DictReader(f))
for line in (v/'checksums.sha256').read_text().splitlines():
 digest,path=line.split('  ',1)
 assert hashlib.sha256((root/path).read_bytes()).hexdigest()==digest,path
groups=read('groups.csv')
assert sum(x['group']=='instrument' for x in groups)==71
assert sum(x['group']=='family' for x in groups)==8
for label in ['base','product']:
 r=read('real-'+label+'.csv.gz')
 assert len(r)==len(set(x['id'] for x in r))==3247
 for x in r:assert int(x['n'])==sum(int(x[key]) for key in ['correct','wrong','miss'])
 for m in 'correct wrong miss wrong3 lock empty after'.split():
  key=('base' if label=='base' else 'final')+'_'+m
  assert sum(int(x[m]) for x in r)==int(groups[0][key])
 u=[x for x in read('guitar.csv') if x['arm']==label]
 assert len(u)==4
 assert sum(int(x['other']) for x in u)==(657 if label=='base' else 217)
 for x in u:assert sum(int(x[k]) for k in ['other','E2','none'])==int(x['n'])
assert len(read('starts.csv.gz'))==901 and len(read('handoff.csv'))==120 and len(read('b3.csv'))==134
for suffix,n in [('history',2880),('series',1152),('beats',864),('reverse',288)]:
 for b in ['17','18']:assert len(read(suffix+b+'.csv.gz'))==n
s=json.loads((v/'summary.json').read_text())
assert s['bank']['n_instruments']==71 and s['series']['n']==1152
assert '초고역' in (v/'README.md').read_text()
print('dev18 validation files and aggregate checks passed')
