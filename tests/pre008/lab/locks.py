#!/usr/bin/env python3
"""Compare bad-frame runs with repeated wrong native targets for complete archived panels."""
from replay import BASE, read, metrics, save
from pathlib import Path
import argparse, csv, gzip, itertools

def key(row):
    return row['case'],row['mode']

def panel(root):
    records={r['id'] for r in read(root/'catalog.csv') if not r['review']}
    trials={key(r):r for r in read(root/'native/trials.csv') if r['id'] in records}
    results={}
    with gzip.open(root/'native/frames.csv.gz','rt') as f:
        for k,group in itertools.groupby(csv.DictReader(f),key):
            if k not in trials:
                continue
            trial=trials[k]
            frames=[(float(r['ms']),r['status'],r['hz'],r['target_hz']) for r in group]
            assert ''.join(r[1] for r in frames)==trial['track'] and k not in results
            m=metrics(trial,frames)
            assert m['late_held3']<=m['held3']<=m['bad3']
            results[k]=dict(m,acquired_and_held3=m['held3']*int(trial['stable']))
    assert len(results)==len(trials)==6382
    return results

def run(args):
    old=panel(args.dev/'validation/range')
    current=panel(args.dev/'validation/v007/range')
    assert current.keys()==old.keys()
    tests=[('v006',old),('v007',current)]
    if args.candidate:
        test=panel(args.candidate)
        assert test.keys()==old.keys()
        tests.append(('candidate',test))
    output=[]
    details=[]
    for (label,b),(revision,r) in zip(tests,tests[1:]):
        for mode in ('standard','strong'):
            keys=[k for k in b if k[1]==mode]
            for metric in ('bad3','held3','late_held3','acquired_and_held3','oct3'):
                changes=[(b[k][metric],r[k][metric]) for k in keys]
                output.append(dict(before=label,after=revision,mode=mode,metric=metric,n=len(keys),
                                   old=sum(u for u,v in changes),new=sum(v for u,v in changes),
                                   added=sum(u<v for u,v in changes),removed=sum(u>v for u,v in changes)))
        for k in sorted(r):
            added=[m for m in ('held3','late_held3') if r[k][m] and not b[k][m]]
            if added:
                details.append(dict(before=label,after=revision,case=k[0],mode=k[1],added='|'.join(added)))
    args.out.parent.mkdir(parents=True,exist_ok=True)
    save(args.out,output)
    save(args.out.with_name(args.out.stem+'-new.csv'),details)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dev',type=Path,default=BASE/'InstrumentTuner110_Dev')
    parser.add_argument('--candidate',type=Path,help='Candidate range folder with catalog.csv and native/')
    parser.add_argument('--out',type=Path,required=True)
    run(parser.parse_args())
