"""Recheck all 1,028 attack, retention, and low-register conflict trials."""
import argparse
import csv
import json
import subprocess as sp
import sys
import tempfile
from pathlib import Path

import controls

DEV=controls.DEV
TEST=controls.TEST
OLD=controls.OLD/'octave'
sys.path.insert(0,str(TEST/'release12/attacks'))
import score as attacks
del sys.modules['score']
sys.path.insert(0,str(TEST/'release13/controls'))
import capture
import score as bass


def report(source,tables,is_reference=False):
    tables.mkdir(parents=True,exist_ok=True)
    observations=[]
    core=set()
    for panel in ['extra','main','bass']:
        before,after=OLD/panel,source/panel
        old=json.loads((before/'capture.json').read_text())
        new=json.loads((after/'capture.json').read_text())
        core.add(new['core_sha256'])
        assert old['driver_sha256']==new['driver_sha256']
        assert controls.sha(before/'inputs.csv')==controls.sha(after/'inputs.csv')
        if is_reference:
            assert old['frames_sha256']==new['frames_sha256']
        if panel=='bass':
            a,b=bass.collect(before),bass.collect(after)
            bass.compare(a,b,tables)
            for name,data in [('bass15',a),('bass16',b)]:
                if name=='bass16' and is_reference: continue
                controls.save(tables/(name+'.csv'),list(bass.aggregate(data[0]).values()))
            continue
        rows=attacks.pair(before,after)
        for mode in ('standard','strong'):
            for objective in ('change','retain'):
                group=[r for r in rows if r['mode']==mode and r['objective']==objective]
                if group:
                    observations.append(dict(panel=panel,mode=mode,objective=objective,**attacks.summary(group)))
        controls.save(tables/(panel+'_pairs.csv'),rows)
    assert len(core)==1
    controls.save(tables/'attacks.csv',observations)
    print('Attack panels',[(r['panel'],r['mode'],r['objective'],r['old_hit'],r['new_hit'],r['n']) for r in observations])
    print('Bass changed trials',sum(int(r['changed_trials']) for r in controls.read(tables/'summary.csv')))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ['app','core','audio','work','out']:
        cli.add_argument('--'+k,type=lambda x:Path(x).resolve(),required=k=='out')
    cli.add_argument('--baseline',action='store_true')
    cli.add_argument('--verify',action='store_true')
    args=cli.parse_args()
    assert __debug__
    if args.verify:
        with tempfile.TemporaryDirectory() as tmp:
            report(args.out,Path(tmp),args.baseline)
            assert {p.name:p.read_bytes() for p in Path(tmp).iterdir()}=={p.name:p.read_bytes() for p in (args.out/'tables').iterdir()}
        return
    build=controls.compile_drivers(args)
    cpp=args.app/'app/src/main/cpp'
    for panel in ('extra','main'):
        sp.run([sys.executable,TEST/'release12/attacks/run.py','--work',args.work/panel,
                '--build',build,'--audio',args.audio,'--out',args.out/panel,'--cpp',cpp,
                *(['--supplement'] if panel=='extra' else [])],check=True)
    capture.main(build,cpp,args.out/'bass')
    report(args.out,args.out/'tables',args.baseline)


if __name__=='__main__':
    main()
