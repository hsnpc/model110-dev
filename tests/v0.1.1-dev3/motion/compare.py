"""Apply the complete historical dev2 comparison to two fresh, separate captures."""
import argparse
import csv
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

from preview import read, ROOT, DEV1, FROZEN
import score


def verify_reference(work):
    # The historical field manifest included P10 metadata. Compare each verified
    # stream digest and all score deltas, not the hash of the metadata file.
    for name in ('changed-streams','changes','paired','field-streams','guards','shifts','plateau-trials'):
        left = read(FROZEN/(name+'.csv'))
        right = read(work/'reports'/(name+'.csv'))
        assert left==right, name
    print('Dev2 reproduced all historical score deltas, changed-stream digests and field checks.')


def shifted_columns(file, dest, baseline=False):
    with file.open(newline='') as f, dest.open('w',newline='') as out:
        reader = csv.reader(f)
        writer = csv.writer(out,lineterminator='\n')
        names = next(reader)
        def edit(k):
            if not baseline:
                return k.replace('dev2','dev3')
            return k.replace('dev2','dev3').replace('dev1','dev2')
        writer.writerow([edit(k) for k in names])
        writer.writerows(reader)


def layout(work, temp):
    inputs = work/'observed'
    score.LONG = work/'long'
    score.DEV1 = temp
    score.FROZEN = temp
    # Give the previous comparator its expected read-only file layout.
    # Both fixed and own traces produced the same dev2 controls.
    assert read(inputs/'own-long.csv')==read(inputs/'fixed-long.csv')
    assert read(inputs/'travel/own-trials.csv')==read(inputs/'travel/fixed-trials.csv')
    for dest, source in {
        'dev1-long.csv': inputs/'fixed-long.csv',
        'dev1-shapes.csv': inputs/'controls/shapes/trials.csv',
        'dev1-shape-hops.csv.gz': inputs/'controls/shapes/hops.csv.gz',
        'travel/trials.csv': inputs/'travel/fixed-trials.csv',
        'travel/hashes.csv': inputs/'travel/hashes.csv',
        'controls':inputs/'controls',
        'field/phase-input.csv':work/'long/phase.csv',
        'field/settlement.csv':inputs/'settlement.csv',
        'field/endpoints.csv.gz':inputs/'endpoints.csv.gz',
        'field/shifts.csv':work/'reports/shifts.csv',
        'field/plateau-trials.csv':work/'reports/plateau-trials.csv',
        'field/observations-shifted.csv':DEV1/'field/observations-shifted.csv',
        'field/plateau-lines.csv':DEV1/'field/plateau-lines.csv',
        **{'field/'+f.name:f for f in (inputs/'field').iterdir()}
    }.items():
        out = temp/dest
        out.parent.mkdir(parents=True,exist_ok=True)
        out.symlink_to(source.resolve(strict=True))


def main(args):
    verify_reference(args.base)
    args.out.mkdir(parents=True,exist_ok=True)
    for work in (args.base,args.work):
        assert not list(work.glob('*-provenance.csv')), 'Use full direct captures.'
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        layout(args.base,tmp/'reference')
        score.summary,score.differences=[],[]
        sys.modules.pop("score",None)  # release14 field module also uses this name.
        score.main(SimpleNamespace(work=args.work,out=tmp/'reports',core=args.core,self_test=False))
        for file in (tmp/'reports').glob('*.csv'):
            shifted_columns(file,args.out/file.name,True)
    for name in ('changed-streams','overview','identity','changes','handoffs'):
        shifted_columns(args.work/'reports'/(name+'.csv'),args.out/('dev1-'+name+'.csv'))
    for w,tag in ((args.base,'dev2'),(args.work,'dev3')):
        shutil.copyfile(w/'reports/core.sha256',args.out/(tag+'-core.sha256'))
    for f in ('field-streams','guards'):
        rows = read(args.out/(f+'.csv'))
        if f=='guards':
            assert len(rows)==51 and all(r['passed']==r['historical']=='1' for r in rows)
        else:
            assert len(rows)==81 and sum(int(r['hops']) for r in rows)==405906
            assert all(r[k]=='0' for k in ('detection_changed','target_changed','harmonics_changed') for r in rows)
    assert sum(int(r['streams']) for r in read(args.out/'identity.csv'))==6939


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('base','work','out','core'):
        p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
