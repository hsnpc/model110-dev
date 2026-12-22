"""Compare archived, matched pitch-shift streams against nominal and spectral guides."""
from collections import Counter, defaultdict
import csv
import gzip
import math
from baseline import D, F, read


def matched(root):
    info = {r['id']: r for r in read(D/'validation/range/catalog.csv')}
    manifest = {(r['case'],r['mode']):r for r in read(root/'probes/trials.csv')}
    table = defaultdict(Counter)
    differences = []
    with gzip.open(F/'probes/frames.csv.gz','rt',newline='') as a, \
         gzip.open(root/'probes/frames.csv.gz','rt',newline='') as b:
        previous, current = csv.reader(a), csv.reader(b)
        assert next(previous)==next(current)==['case','mode','ms','status','hz','target_hz']
        for x,y in zip(previous,current,strict=True):
            assert x[:3]==y[:3]
            token = (x[0],x[1])
            job = manifest[token]
            meta = info[job['id']]
            assert not meta['review']
            for side,v in zip(('17','18'),(x,y)):
                stat = table[token]
                stat['frames'+side] += 1
                if v[3]=='-':
                    stat['blank'+side] += 1
                    continue
                error = 1200 * math.log2(float(v[4]) / float(job['aim_hz']))
                # The archived guide rounds Hz to six decimals. Allow for rounding only
                # when confirming a marginal status. Keep the original labels unchanged.
                if abs(abs(error)-50) > 1e-3:
                    assert (v[3]=='+')==(abs(error)<50)
                stat['nominal'+side] += int(v[3]=='+')
                stat['nominal_wrong'+side] += int(v[3]!='+')
                stat['octave'+side] += int(v[3] in 'dDuU')
                shifted = error - float(meta['ref_delta_c'])
                stat['adjusted'+side] += int(abs(shifted)<50)
                stat['adjusted_wrong'+side] += int(abs(shifted)>=50)
                stat['adjusted_octave'+side] += int(min(abs(abs(shifted)-q) for q in (1200,2400))<100)
            if x==y:
                continue
            stat['changes'] += 1
            stat['status_changes'] += int(x[3]!=y[3])
            stat['target_changes'] += int(x[5]!=y[5])
            if x[3]!=y[3] or x[5]!=y[5]:
                differences.append(dict(case=x[0], mode=x[1], ms=x[2], status17=x[3], status18=y[3],
                    hz17=x[4], hz18=y[4], target17=x[5], target18=y[5], ref_delta_c=meta['ref_delta_c']))
    assert len(table)==len(manifest)==10504
    totals = defaultdict(Counter)
    for token,x in table.items():
        job=manifest[token]
        meta=info[job['id']]
        assert len(job['track'])==x['frames18']==x['frames17']
        assert job['track'].count('+')==x['nominal18']
        for label in ('all', job['suite'], job['mode'], meta['family'], meta['band']):
            totals[label].update(x)
    names = [kind+side for kind in ('frames','nominal','adjusted','nominal_wrong','adjusted_wrong',
                                    'octave','adjusted_octave','blank') for side in ('17','18')]
    names += ['changes','status_changes','target_changes']
    rows = [dict(group=k,**{name:v[name] for name in names}) for k,v in totals.items()]
    return rows, differences
