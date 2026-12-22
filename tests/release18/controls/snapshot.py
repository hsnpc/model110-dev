"""Small diagnostic subset covering every stationary trial of the v017 synthetic panel."""
import argparse
import json
from pathlib import Path
from baseline import D,T,F,read,valleys
from panels import run

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('app','core','out'):
        p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    src=D/'validation/v009/motion/synthetic009/plan.csv'
    ids=[r['id']for r in read(src) if r['motion']=='still']
    assert len(ids)==130
    spec=a.out/'ids.txt'
    spec.write_text('\n'.join(ids)+'\n')
    run(T/'motion9/synthetic/run.py','--app-root',a.app,'--core-lib',a.core,'--out',a.out,'--ids',spec)
    original=json.loads((F/'motion/summary.json').read_text())['synthetic']['valleys']
    current=valleys(a.out,'synthetic')
    for k in original:
        assert original[k]['frames']==current[k]['frames']==1474
        print(k,original[k],current[k])
