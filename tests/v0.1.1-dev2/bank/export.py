"""Package compact validation summaries and the exact rows needed to inspect changes."""
from argparse import ArgumentParser
from pathlib import Path
import shutil

from compare import BASE, read, write, content_hash


def export(source, dest):
    dest.mkdir(exist_ok=True,parents=True)
    files = ['inputs.csv.gz','controls.csv','control-groups.csv','control-changes.csv','summary.csv',
             'paired-change.csv','decay.csv','error-summary.csv','bass-summary.csv',
             'guide-summary.csv','guide-changes.csv','changed-streams.csv',
             'changed-labels.csv','changed-arrivals.csv','bank-pairs.csv',
             'paired-hashes.csv','probes/run.json','acoustic/v018.json']
    for sub in ['rings.csv','changed.csv','local.csv','local-summary.csv','local-clips.csv','excursions.csv','excursion-summary.csv','peak-detail.csv','level-summary.csv']:
        if (source/sub).is_file():
            files.append(sub)
    for f in files:
        target=dest/f
        target.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(source/f,target)
    receipt=[]
    for old in ['controls/probes/trials.csv','controls/probes/frames.csv.gz','controls/acoustic/v018.csv',
                'bank/extra.csv','bank/levels.csv',*[f'tails/v0100-{k}.csv' for k in ('runs','extensions','duet','overlap')],
                *[f'controls/field/{k}/v018.csv' for k in ('neighbors','balanced','phase','energy','synthetic','descending','pairs')]]:
        new=old.removeprefix('controls/').removeprefix('bank/').replace('v0100-','dev2-')
        if new=='levels.csv' and not (source/new).is_file():
            continue
        a=content_hash(BASE/old)
        b=content_hash(source/new)
        receipt.append(dict(baseline=old,candidate=new,dev1=a,dev2=b,exact=int(a==b)))
        if a!=b:
            edits=[]
            for i,(x,y) in enumerate(zip(read(BASE/old),read(source/new),strict=True)):
                for k in x:
                    if x[k]!=y[k]:
                        edits.append(dict(row=i,column=k,dev1=x[k],dev2=y[k]))
            if edits:
                write(dest/(new.replace('/','-').replace('.gz','').removesuffix('.csv')+'-diff.csv'),edits)
    write(dest/'control-hashes.csv',receipt)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--dest',type=Path,required=True)
    args=p.parse_args()
    export(args.source,args.dest)
