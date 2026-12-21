"""Decompose the new recording failures into unscorable windows and decision misses."""
from collections import defaultdict
import csv
import gzip
from pathlib import Path
import argparse

import numpy as np
from score16 import DEV, read, save

START_STOP = dict(trough=(.40,.60),fast=(.36,.44),slow=(.22,.78),late=(.68,.80))


def run(mask):
    return bool(np.any(mask[:-2]&mask[1:-1]&mask[2:]))


def table(base):
    cat = {r['id']:float(r['ref_delta_c']) for r in read(DEV/'validation/range/catalog.csv')}
    by_case = defaultdict(list)
    with gzip.open(base/'composite-hops.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            by_case[(r['id'],r['profile'],r['path'])].append(
                    [float(r[k] or 'nan') for k in ('ts_cue_s','guide_c','fixed_c','measured_c')])
    detail = []
    for r in read(base/'composite-trials.csv'):
        if r['path'] not in START_STOP:
            continue
        key = r['id'],r['mode'],r['path']
        t,c,origin,result = np.array(by_case[key]).T
        first,end = START_STOP[r['path']]
        known = abs(origin-cat[r['id']])<=50
        pair = known & (abs(result-cat[r['id']]-c)<=50)
        row = {k:r[k] for k in ('id','mode','path','family','band')}
        for label,begin,metric in [('cross',first,'cross_ms'), ('settle',end+.10,'settle_ms')]:
            # Native times are rounded to microseconds for storage.
            active = t>=begin
            scored = bool(r[metric])
            if scored:
                outcome = 'success'
            elif not run(active):
                outcome = 'window'
            elif not run(active & known):
                outcome = 'control'
            elif not run(active & pair):
                outcome = 'rendered'
            else:
                outcome = 'criterion'
            row[label] = outcome
        detail.append(row)
    groups = defaultdict(list)
    for row in detail:
        for col in ('all','family','mode','path','band'):
            groups[(col,row.get(col,'all'))].append(row)
    summary = []
    for (kind,level),part in sorted(groups.items()):
        summary.append(dict(group=kind,level=level,n=len(part),
            **{measure+'_'+label:sum(r[measure]==label for r in part)
                for measure in ('cross','settle') for label in ('success','window','control','rendered','criterion')}))
    return detail,summary


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('results',type=Path)
    args = p.parse_args()
    for v in ('v015','v016'):
        dst = args.results/v
        detail,summary = table(dst)
        assert len(detail)==576
        save(dst/'composite-opportunity.csv',summary)
        save(dst/'composite-decision.csv',detail)
        print(v,summary[0])
