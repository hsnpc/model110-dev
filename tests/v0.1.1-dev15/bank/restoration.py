"""Check whether each natural-direction regression was reversed on its original interval."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import sys


def read(path):
    with path.open(newline='') as source:
        yield from csv.DictReader(source)


def assess(folder):
    instruments = {}
    for row in read(folder/'three-rings.csv'):
        assert instruments.setdefault(row['id'],row['instrument']) == row['instrument']
    buckets = defaultdict(Counter)
    for row in read(folder/'direction-changes.csv'):
        motion = float(row['reference'])
        still = row['kind']=='still'
        values = [float(row[tag]) for tag in ('dev13','dev14','dev15')]
        assert len(set(values))>1
        if still:
            criteria = {'still': [abs(x)<=.25 for x in values]}
        else:
            criteria = {
                'correct': [abs(x)>.25 and x*motion>0 for x in values],
                'avoid_opposite': [abs(x)<=.25 or x*motion>=0 for x in values],
            }
        for criterion,status in criteria.items():
            for axis,value in [('total','all'), ('family',row['family']),
                               ('instrument',instruments[row['id']])]:
                for group in (['still'] if still else [row['kind'],'moving']):
                    buckets[axis,value,row['lag_hops'],group,criterion][tuple(status)] += 1
    rows = []
    for (axis,value,lag,group,criterion),n in sorted(buckets.items()):
        # The three positions encode passing the criterion in dev13, dev14 and dev15.
        totals = [sum(c for key,c in n.items() if key[i]) for i in range(3)]
        losses = n[1,0,0]+n[1,0,1]
        gains = n[0,1,1]+n[0,1,0]
        restored,retained = n[1,0,1],n[0,1,1]
        assert totals[1]-totals[0]==gains-losses
        assert totals[2]-totals[1]==restored+n[0,0,1]-n[1,1,0]-n[0,1,0]
        rows.append(dict(axis=axis,value=value,lag_hops=lag,group=group,criterion=criterion,
                         changed_intervals=sum(n.values()),prior_loss=losses,restored=restored,
                         unresolved=n[1,0,0],prior_gain=gains,retained=retained,
                         lost_gain=n[0,1,0],new_loss=n[1,1,0],new_gain=n[0,0,1],
                         net_vs_dev14=totals[2]-totals[1],net_vs_dev13=totals[2]-totals[0]))
    return rows


def audit(folder, rows):
    # Derive total and per-family changes independently from the full interval totals.
    summary = list(read(folder/'direction.csv'))
    by_key = {(r['axis'],r['value'],r['lag_hops'],r['group'],r['criterion']):r for r in rows}
    assert len(rows)==len(by_key)
    for family in {r['family'] for r in summary}:
        for lag in ['0','1.5']:
            for group in ['up','down','moving','still']:
                guides = [r for r in summary if r['family']==family and r['lag_hops']==lag and
                          (r['direction']==group or (group=='moving' and r['direction']!='still'))]
                tests = [('still','flat',1)] if group=='still' else [
                    ('correct','right',1),('avoid_opposite','wrong',-1)]
                for test,field,sign in tests:
                    k = ('total' if family=='all' else 'family',family,lag,group,test)
                    entry = by_key.get(k,{})
                    assert int(entry.get('changed_intervals',0))==sum(int(r['changes']) for r in guides)
                    for tag in ('dev13','dev14'):
                        diff = sum(int(r['dev15_'+field])-int(r[tag+'_'+field]) for r in guides)
                        assert int(entry.get('net_vs_'+tag,0))==sign*diff
    for item in rows:
        if item['axis']!='total':
            continue
        family = [r for r in rows if r['axis']=='family' and all(
            item[k]==r[k] for k in ['lag_hops','group','criterion'])]
        inst = [r for r in rows if r['axis']=='instrument' and all(
            item[k]==r[k] for k in ['lag_hops','group','criterion'])]
        for key in list(item)[5:]:
            assert int(item[key])==sum(int(r[key])for r in family)==sum(int(r[key])for r in inst)


def report(folder):
    rows = assess(folder)
    audit(folder,rows)
    with (folder/'restoration.csv').open('w',newline='')as output:
        writer = csv.DictWriter(output,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    report(Path(sys.argv[1]))
