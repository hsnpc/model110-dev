"""Verify the P10 to final correction ledger against both complete bank tables."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import csv
import gzip
import json

from compare import BASE, content_hash, ident, read, write


def audit(a):
    base=BASE/'bank/runs.csv.gz'
    initial=a.pilot/'runs.csv.gz'
    final=a.final/'runs.csv.gz'
    expected={'P10':'eb23ad7c176b2d5cf7119a6e567e98c7955b9cb7578b0b0408a5f9b8e80955a6',
              'P13':'b8b73a0d998ad886c6f934d79fffa2a633d741b75f8d1d57a7c2d3232aac9bf6'}
    for label,folder in [('P10',a.pilot),('P13',a.final)]:
        assert json.loads((folder/'probes/run.json').read_text())['core_sha256']==expected[label]

    ledger=[]
    summaries=defaultdict(Counter)
    with gzip.open(base,'rt') as b, gzip.open(initial,'rt') as x, gzip.open(final,'rt') as y:
        for r,s,t in zip(csv.DictReader(b),csv.DictReader(x),csv.DictReader(y),strict=True):
            assert ident(r)==ident(s)==ident(t)
            assert r['upstream']==s['upstream']==t['upstream']
            pilot_changed=s['sha']!=r['sha']
            final_changed=t['sha']!=r['sha']
            assert pilot_changed or not final_changed
            if pilot_changed:
                ledger.append(dict({k:r[k] for k in ('panel','id','rate','route','mode','pad')},
                                  dev1=r['sha'],P10=s['sha'],P13=t['sha']))
            for scope in ('all',r['panel']):
                tally=summaries[scope]
                tally['trials']+=1
                tally['identical_before_revision']+=not pilot_changed
                tally['direct_rechecks']+=pilot_changed
                tally['returned_to_dev1']+=pilot_changed and not final_changed
                tally['retained_pilot']+=pilot_changed and t['sha']==s['sha']
                tally['modified_further']+=final_changed and t['sha']!=s['sha']
                tally['final_changes']+=final_changed

    assert summaries['all']['trials']==69390
    if a.check_log:
        for u,v in zip(read(a.check_log),ledger,strict=True):
            assert ident(u)==ident(v)
            assert u['dev1']==v['dev1'] and u['first']==v['P10'] and u['final']==v['P13']
    if a.inspect:
        for u,v in zip(read(a.inspect/'amendment.csv'),ledger,strict=True):
            assert u==v
    a.out.mkdir(exist_ok=True,parents=True)
    write(a.out/'amendment.csv',ledger)
    write(a.out/'amendment-summary.csv',[dict(scope=k,**v) for k,v in summaries.items()])
    write(a.out/'amendment-hashes.csv',[dict(build=k,core=d,runs=content_hash(f)) for k,d,f in
                                       [('dev1',json.loads((BASE/'controls/probes/run.json').read_text())['core_sha256'],base),
                                        ('P10',expected['P10'],initial),('P13',expected['P13'],final)]])
    print('Verified total',dict(summaries['all']))


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for key in ('pilot','final','out'):
        p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--check-log',type=Path,help='Optional provisional recheck digest log')
    p.add_argument('--inspect',type=Path,help='Optional packaged comparison folder')
    audit(p.parse_args())
