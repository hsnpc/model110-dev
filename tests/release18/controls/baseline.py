"""Audit archived reference controls and independent native recaptures."""
import argparse
from pathlib import Path
import gzip
import hashlib
import json
import sys
import subprocess

D=Path(__file__).resolve().parents[3]
T=D/'tests'
F=D/'validation/v017'
sys.path.insert(0,str(T/'release16/motion'))
from score16 import read, save, valleys


def digest(p):
    return hashlib.sha256(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes()).hexdigest()


def main(a):
    for cmd in (['controls/score.py','--out',F/'controls'],['motion/verify.py',F/'motion']):
        subprocess.run([sys.executable,T/'release17'/cmd[0],*cmd[1:]],check=True)
    ref=json.loads((F/'controls/identity.json').read_text())['tested']
    assert ref==digest(a.core)==json.loads((F/'fades/v017.json').read_text())['core']
    assert ref==json.loads((F/'probes/run.json').read_text())['core_sha256']
    assert ref==json.loads((a.root/'host/dynamics/run.json').read_text())['core_archive_sha256']
    items=[]
    for panel,files in (('host',['trials','frames','limits','transitions']),
                        ('dynamics',['trials','frames','summary','phase','gaps','recorded','recorded-frames'])):
        for name in files:
            path=Path('host')/panel/(name+'.csv'+('.gz' if panel=='dynamics' and name=='frames' else ''))
            h=digest(a.root/path)
            assert h==digest(F/'controls'/path)
            items.append(dict(table=str(path),reference=h,replayed=h))
    for panel in ('synthetic','beat-holdout'):
        h=digest(a.root/panel/'frames.csv.gz')
        cfg=json.loads((F/'motion/summary.json').read_text())[panel]
        assert json.loads((a.root/panel/'run.json').read_text())['core_sha256']==ref
        assert h==cfg['sha256']
        assert read(a.root/panel/'plan.csv')==read(D/f'validation/v009/motion/{panel}009/plan.csv')
        print(panel,valleys(a.root/panel,panel))
        assert valleys(a.root/panel,panel)==cfg['valleys']
        items.append(dict(table=panel+'/frames.csv.gz',reference=h,replayed=h))
    for name in ('rings.csv','trials.csv'):
        rel=Path('synthetic')/name
        h=digest(a.root/rel)
        assert h==digest(D/'validation/v015/motion'/rel)
        items.append(dict(table=str(rel),reference=h,replayed=h))
    # Historical replay scripts always give newly captured transition files the v018
    # suffix. Identify the tested core from their metadata before counting them here.
    if a.transitions:
        g=a.transitions
        assert json.loads((g/'field/balanced/v018.json').read_text())['core']==ref
        for old in sorted((F/'controls/field').glob('*/v017.csv')):
            rel=old.relative_to(F/'controls')
            current=g/rel.with_name('v018.csv')
            assert digest(old)==digest(current)
            items.append(dict(table=str(rel),reference=digest(old),replayed=digest(current)))
        for panel in ('main','extra','bass'):
            name=Path('retention')/panel
            assert json.loads((g/name/'capture.json').read_text())['core_sha256']==ref
            for fn in ('inputs.csv','frames.csv.gz'):
                rel=name/fn
                h=digest(g/rel)
                assert h==digest(F/'controls'/rel)
                items.append(dict(table=str(rel),reference=h,replayed=h))
    a.out.mkdir(exist_ok=True,parents=True)
    save(a.out/'baseline.csv',items)
    print('Matched',len(items),'output tables, including full pitch streams for both synthetic panels.')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','out','core'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--transitions',type=Path)
    assert __debug__
    main(p.parse_args())
