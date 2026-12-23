"""Compact trial and callback checks for the recorded panel and stationary companions."""
import argparse
import csv
from pathlib import Path
from statistics import median


def load(p,name):
    f = p/(name+'.csv')
    if not f.exists():
        return []
    with f.open() as stream:
        return list(csv.DictReader(stream))



def same_source(p):
    originals = load(p,'cases')
    reflections = load(p,'reflection')
    columns = ('arrived','eligible_after','departed','over1_run','over5_run',
               'terminal3','hold','hold1','hold5')
    def key(r):
        return r['id'],r['path'],r['mode']
    mirrored = {key(r):r for r in reflections if r['path'] not in ('dry','fixed')}
    paired, summary = [], []
    for lab in ('dev4','dev5'):
        hist = [r for r in originals if r['guide']=='fixed' and r['version']==lab
                and r['family']!='Generated']
        assert len(hist)==len(mirrored)==1440
        for row in hist:
            other = mirrored[key(row)]
            assert float(row['amount'])==-float(other['amount'])
            rev = {k:other[lab+'_fixed_'+k] for k in columns}
            plus,minus = (row,rev) if float(row['amount'])>0 else (rev,row)
            a = {k:row[k] for k in ('id','path','mode','family','amount')}
            a['original_amount'] = a.pop('amount')
            a['version'] = lab
            a['both_eligible'] = int(plus['eligible_after']==minus['eligible_after']=='1')
            for k in columns:
                a['up_'+k] = int(plus[k])
                a['down_'+k] = int(minus[k])
            paired.append(a)
    for lab in ('dev4','dev5'):
        for group in ['All']+sorted({r['family'] for r in paired}):
            items = [r for r in paired if r['version']==lab and (group=='All' or r['family']==group)]
            for field in columns:
                fixed = field in ('departed','over1_run','over5_run')
                cases = [r for r in items if r['both_eligible'] or not fixed]
                up = [r['up_'+field] for r in cases]
                down = [r['down_'+field] for r in cases]
                both = sum(x*y for x,y in zip(up,down,strict=True))
                summary.append(dict(version=lab,family=group,metric=field,eligible_on_both_required=int(fixed),
                                    pairs=len(cases),rising=sum(up),falling=sum(down),both=both,
                                    rising_only=sum(up)-both,falling_only=sum(down)-both,
                                    neither=len(cases)-sum(up)-sum(down)+both))
    for name,items in [('directions',summary),('direction-pairs',paired)]:
        with (p/(name+'.csv')).open('w',newline='') as f:
            w = csv.DictWriter(f,fieldnames=list(items[0]),lineterminator='\n')
            w.writeheader()
            w.writerows(items)


def main(p):
    same_source(p)
    result = []
    def emit(test,metric,a,b):
        result.append(dict(panel=test,metric=metric,dev4=round(a,7),dev5=round(b,7),
                           change=round(b-a,7)))
    for panel in ('fixed-time','bass','split','split-extended'):
        group = load(p,panel)
        assert group
        for key in group[0]:
            if not key.startswith('dev4_'):
                continue
            tag = key[5:]
            if tag=='arrival' or tag.startswith('arrive'):
                continue
            select = max if tag=='peak_c' else sum
            v = [select(float(r[s+'_'+tag]) for r in group if r[s+'_'+tag]) for s in ('dev4','dev5')]
            emit(panel,tag,*v)
    for panel in ('intervals-steps','reflection-steps'):
        items = load(p,panel)
        if not items:
            continue
        for group in ('all','entry','follow','exit'):
            rows = [r for r in items if group=='all' or r['kind']==group]
            if not rows:
                continue
            sub = panel+'-'+group
            both = [[abs(float(r[s+'_step'])) for r in rows] for s in ('dev4','dev5')]
            for tag,func in [('n',len),('sum',sum),('median',median),('max',max)]:
                emit(sub,'abs_step_'+tag,*[func(v) for v in both])
            for limit in (1,5):
                emit(sub,'over'+str(limit),*[sum(d>limit for d in v) for v in both])
    for panel in ('frames','reflection-frames'):
        items = load(p,panel)
        for group in ('all','before','immediate','historical','later'):
            def span(t):
                if t<0:
                    return 'before'
                if t<100:
                    return 'immediate'
                return 'historical' if t<=600 else 'later'
            rows = [r for r in items if group=='all' or span(float(r['ms']))==group]
            if not rows:
                continue
            for guide in ('fixed','spectrum'):
                matched = [r for r in rows if r[guide]]
                if not matched:
                    continue
                sub = panel+'-'+group+'-'+guide
                both = [[abs(float(r[v])-float(r[guide])) for r in matched] for v in ('dev4','dev5')]
                for tag,func in [('n',len),('sum',sum),('max',max)]:
                    emit(sub,'abs_error_'+tag,*[func(v) for v in both])
    for panel in ('handoffs','reflection-handoffs'):
        rows = [r for r in load(p,panel) if r['raw_max']]
        if not rows:
            continue
        both = [[float(r[k]) for r in rows] for k in ('prior_raw_max','raw_max')]
        emit(panel,'largest_return',*[max(a) for a in both])
        for limit in (1,5):
            emit(panel,'over'+str(limit),*[sum(x>limit for x in a) for a in both])
    with (p/'totals.csv').open('w',newline='') as stream:
        w = csv.DictWriter(stream,fieldnames=list(result[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(result)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    main(parser.parse_args().out)
