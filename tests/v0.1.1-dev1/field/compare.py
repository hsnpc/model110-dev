"""Compare two scored folders by fixed trial identity without imputing unavailable times."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from source import D, read, save, num

BASE = D/'validation/v0.1.1-dev1/field'


def join(left,right,keys):
    def index(folder):
        records = read(folder)
        result = {tuple(row[k] for k in keys):row for row in records}
        assert len(result)==len(records),folder
        return result
    a,b = index(left),index(right)
    if a.keys()!=b.keys():
        raise ValueError(f'Unpaired keys in {left.name}')
    return [(a[k],b[k]) for k in sorted(a)]


def grouped(panel,pairs,metrics,times):
    groups = defaultdict(list)
    for a,b in pairs:
        for k in ('all','family','mode','path','turn','band'):
            if k=='all' or k in a:
                name = a.get(k,'all')
                assert b.get(k,'all')==name
                groups[k,name].append((a,b))
    rows = []
    for (kind,name),items in sorted(groups.items()):
        for k in (*metrics,*times):
            eligible = [(float(a[k]),float(b[k])) for a,b in items if a[k]!='' and b[k]!='']
            before = [x for x,y in eligible]
            after = [y for x,y in eligible]
            diffs = [num(y-x) for x,y in eligible]
            event = k in metrics
            first = sum(before) if event else num(np.median(before)) if before else ''
            second = sum(after) if event else num(np.median(after)) if after else ''
            rows.append(dict(panel=panel,group=kind,name=name,metric=k,stat='sum' if event else 'median_ms',
                             n=len(items),paired=len(eligible),before=first,after=second,
                             absent_before=sum(x[k]=='' for x,y in items),
                             absent_after=sum(y[k]=='' for x,y in items),
                             increased=sum(z>0 for z in diffs),decreased=sum(z<0 for z in diffs),
                             median_delta_ms=num(np.median(diffs)) if diffs and not event else '',
                             p90_delta_ms=num(np.percentile(diffs,90)) if diffs and not event else '',
                             max_delay_ms=max(diffs) if diffs and not event else ''))
    return rows


def main(a):
    results = []
    def pairs(name,keys):
        return join(a.base/name,a.candidate/name,keys)
    for key in ('observations.csv','observations-shifted.csv','plateau-lines.csv'):
        path = a.candidate/key
        if path.exists():
            assert read(path)==read(a.base/key),key
    for key in ('acoustics.csv',):
        assert read(a.candidate/key)==read(a.base/key)
    fields = ('turn','mode','pad')
    results.extend(grouped('field',pairs('motion.csv',fields),
                           ('crossed','timely','reversal','paired','within5'),('delay_ms',)))
    results.extend(grouped('endpoint',pairs('windows.csv',fields),
                           ('held','first3','final3','lost3','after_blank','blank','hit','lag','ahead'),
                           ('third_from_start_ms',)))
    controlled = ('id','mode','path')
    for panel in ('short','long'):
        items = pairs(panel+'-paired.csv',controlled)
        for a1,b1 in items:
            assert all(a1[k]==b1[k] for k in ('amp','limit_c','end_n'))
        for gen in (False,True):
            subset = [z for z in items if (z[0]['family']=='Generated')==gen]
            if subset:
                results.extend(grouped('generated' if gen else panel,subset,
                                       ('held','hit3','held_1','held_5','later_loss','end_paired','end_ok',
                                        'end_blank','end_over5'),('settle_ms',)))
    extra = pairs('settlement.csv',controlled+('rule',))
    for rule in ('held','held_1','held_5'):
        subset = [pair for pair in extra if pair[0]['rule']==rule and pair[0]['family']!='Generated']
        results.extend(grouped('long-suffix-'+rule,subset,
                               ('arrived','terminal3','after_eligible','departed','gap_after'),
                               ('suffix_confirm_ms',)))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    save(a.out,results)
    if a.identical:
        assert all(r['increased']==r['decreased']==0 and r['absent_before']==r['absent_after']
                   for r in results)
    print('Scored',len(results),'diagnostic rows')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',type=Path,default=BASE)
    parser.add_argument('--candidate',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--identical',action='store_true')
    main(parser.parse_args())
