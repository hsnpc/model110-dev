"""Extract paired quick-descent endpoints for the static MONO viewer."""
import argparse
import csv
import gzip
from pathlib import Path


def extract(work, out):
    def load(version):
        with gzip.open(work/version/'observed/endpoints.csv.gz','rt') as f:
            return [r for r in csv.DictReader(f) if r['id']=='iowa_piano_mf_e3' and
                    r['path']=='quick' and r['mode'] in ('prostrong','basic')]
    previous,current = load('dev2'),load('dev3')
    assert len(previous)==len(current)==50
    with (out/'stop-view.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,'mode ms guide_c dev2 dev3'.split(),lineterminator='\n')
        w.writeheader()
        for x,y in zip(previous,current,strict=True):
            labels = {k:x[k] for k in ('mode','ms','guide_c')}
            assert all(y[k]==v for k,v in labels.items())
            w.writerow(dict(**labels,dev2=x['observed_c'],dev3=y['observed_c']))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('root','out'):
        parser.add_argument('--'+k,type=Path,required=True)
    args=parser.parse_args()
    extract(args.root,args.out)
