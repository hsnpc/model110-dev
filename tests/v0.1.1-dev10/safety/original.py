"""Verify saved raw follow-up outputs and their source labels before pairing."""
from pathlib import Path
import csv
import hashlib
import sys
import numpy as np

D=Path(__file__).resolve().parents[3]
HISTORY=D/'validation/v0.1.1-dev9/safety'

def sample_digest(y):
    s='sample,tracked,hz,target_hz,clarity,rms\n'+'\n'.join(','.join(f'{x:.17g}' for x in row) for row in y)
    return hashlib.sha256(s.encode()).hexdigest()

def read(p):
    with p.open() as f:return list(csv.DictReader(f))

def check(work,out,version):
    evidence=[]
    for panel in ('focus','gaps'):
        for v in (['dev6',version] if panel=='focus' else [version]):
            sources={}
            total=0
            digests=[]
            for block in ['dry','turns']:
                key=f'{v}-{block}.csv'
                data=read(out/panel/key)
                if v!='dev10': assert data==read(HISTORY/panel/key)
                base=read(HISTORY/panel/('dev9-'+block+'.csv'))
                for r,s in zip(data,base,strict=True):
                    if r['guide'] not in ('dry','control'):continue
                    assert all(r[k]==s[k] for k in list(r)[:list(r).index('stream')])
                    tail=('-'+r['align27']) if panel=='focus' else ''
                    field=(r['mode'] if panel=='focus' else r['align']+'_'+r['mode'])+'_'+r['sign']
                    f=work/panel/v/(r['id']+tail+'.npz')
                    if f not in sources:
                        with np.load(f) as z:sources[f]=dict(z)
                    y=sources[f][field]
                    assert sample_digest(y)==r['stream']
                    total+=len(y)
                    digests.append(r['stream'])
            assert len(digests)==(729 if panel=='focus' else 648)
            evidence.append(dict(panel=panel,arm=v,streams=len(digests),callbacks=total,
              ordered_digest=hashlib.sha256(''.join(s+'\n' for s in digests).encode()).hexdigest()))
    with (out/('restored-'+version+'.csv')).open('w') as f:
        writer=csv.DictWriter(f,list(evidence[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(evidence)
    print(evidence)

if __name__=='__main__':check(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
