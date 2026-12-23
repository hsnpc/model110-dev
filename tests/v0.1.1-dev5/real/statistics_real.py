"""Pair reflected movements by their source, profile, route and intended direction."""
import argparse
import csv
from pathlib import Path
import statistics


def load(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def save(p,rows):
    with p.open('w',newline='') as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def pairing(out):
    raw = load(out/'reflection.csv')
    data = [r for r in raw if r['path'] not in ('dry','fixed')]
    assert len(data)==1440 and len(raw)==2016
    assert all(sum(r['family']==f for r in data)==180 for f in {r['family'] for r in data})
    def groups(r):
        return ('All',r['family'],'Rising' if float(r['amount'])>0 else 'Falling')
    summary = []
    for group in sorted({g for r in data for g in groups(r)}):
        samples = [r for r in data if group in groups(r)]
        row = dict(group=group,n=len(samples),changed=sum(int(r['changed'])>0 for r in samples),
                   frames=sum(int(r['changed']) for r in samples))
        values = ['crossed','reverse_established','end_blank','end_off','back5','jumps5','low_blank','low_over5']
        for guide in ('fixed','spectrum'):
            fields = ('arrived','eligible_after','departed','over1_run','over5_run','terminal3','hold','hold1',
                      'hold5','valid','absolute_c','over5','changed_n','changed_sum')
            values.extend(guide+'_'+k for k in fields)
        for field in values:
            diff = [float(r['dev5_'+field])-float(r['dev4_'+field]) for r in samples]
            for v in ('dev4','dev5'):
                row[v+'_'+field] = round(sum(float(r[v+'_'+field]) for r in samples),7)
            row['up_'+field] = sum(x>0 for x in diff)
            row['down_'+field] = sum(x<0 for x in diff)
        for t in ('first_motion_ms','midpoint_ms','fixed_arrival_ms','spectrum_arrival_ms'):
            both = [(float(r['dev4_'+t]),float(r['dev5_'+t])) for r in samples if r['dev4_'+t] and r['dev5_'+t]]
            for v in ('dev4','dev5'):
                row[v+'_'+t+'_n'] = sum(bool(r[v+'_'+t]) for r in samples)
            row[t+'_paired_n'] = len(both)
            row[t+'_earlier'] = sum(x>y for x,y in both)
            row[t+'_later'] = sum(x<y for x,y in both)
            row[t+'_median_delta'] = round(statistics.median(y-x for x,y in both),7) if both else ''
        summary.append(row)
    save(out/'reflection-summary.csv',summary)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    pairing(parser.parse_args().out)
