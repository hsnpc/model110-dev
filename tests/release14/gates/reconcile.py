"""Verify that in-engine diagnostics leave the six normal player fields unchanged."""
import hashlib
import io
import sys
from pathlib import Path
import argparse
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'field'))
from capture import read, check


def verify(root):
    strikes=read(root/'field/primary/strikes.csv')
    checked=0
    for v in ('v013','v014'):
        suffix=v[-2:]
        rows=read(root/'gates'/(v+'-trials.csv'))
        by_id={(r['mode'],r['pad'],r['idx']):r for r in rows}
        actual=0
        for r in strikes:
            if r['mode'] not in ('basic','standard') or int(r['repeat']) or not int(r['certain']): continue
            stage=by_id[(r['mode'],r['pad'],r['idx'])]
            check(all(stage[k]==r[k+'_'+suffix] for k in ['strict','wrong','blank','reverted']),'Field trial mismatch')
            actual+=1
        check(actual==len(rows)==1260,'Incomplete label set')
        with np.load(root/'field'/(v+'-primary.npz'),allow_pickle=False) as npz:
            for r in read(root/'gates'/(v+'-streams.csv')):
                data=npz['2607-'+r['mode']+'-full-all-'+r['pad']+'-0']
                check(len(data)==int(r['hops']),'Missing output')
                out=io.BytesIO()
                np.savetxt(out,data[:,:6],fmt='%d,%d'+',%.17g'*4,
                           header='sample,tracked,hz,target_hz,clarity,rms',comments='')
                check(hashlib.sha256(out.getvalue()).hexdigest()==r['sha256'],'Output drift')
                checked+=1
    check(checked==36,'Missing traces')
    print('Verified exact CSV digests on 36 traces and matched 2,520 labeled events.')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path)
    verify(ap.parse_args().root)
