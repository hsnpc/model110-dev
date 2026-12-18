#!/usr/bin/env python3
"""Cross-tabulate mutually exclusive pitch outcomes so that brief hits and silences are visible."""
import argparse
from collections import Counter
import csv
from pathlib import Path


def outcome(track):
    wrong = bool(set(track)-set('+-'))
    if '+++' in track:
        return 'acquired_with_error' if wrong else 'clean'
    if '+' in track:
        return 'brief_with_error' if wrong else 'brief'
    return 'wrong_only' if wrong else 'silent'


def transitions(root):
    with (root/'catalog.csv').open() as f:
        keep={r['id'] for r in csv.DictReader(f) if not r['review']}
    counts=Counter()
    for panel in ('native','probes','controlled'):
        with (root/panel/'paired-runs.csv').open() as f:
            for r in csv.DictReader(f):
                if panel=='native' and r['id'] not in keep:
                    continue
                a=outcome(r['track_7'])
                b=outcome(r['track_8'])
                counts[panel,'all',r['mode'],a,b]+=1
                if panel=='probes':
                    counts[panel,r['suite'],r['mode'],a,b]+=1
    with (root/'outcomes.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['panel','condition','mode','v007_outcome','v008_outcome','trials'])
        w.writerows([*key,n] for key,n in sorted(counts.items()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    transitions(p.parse_args().root)
