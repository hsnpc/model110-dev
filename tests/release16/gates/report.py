"""Verify the complete ablation partition, rescore changes and build per-site evidence."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import re
import sys

dev = Path(__file__).resolve().parents[3]
base, out = map(Path, sys.argv[1:3])

def read(path):
    with path.open(newline='') as file:
        yield from csv.DictReader(file)

def save(name, records):
    records = list(records)
    with (out / name).open('w', newline='') as file:
        writer = csv.DictWriter(file, list(records[0]))
        writer.writeheader()
        writer.writerows(records)

def delta(a, b):
    def flags(t):
        return ('+++' in t, not t.strip('-'), bool(t.strip('+-')),
                bool(re.search('[^+-]{3}', t)), bool(re.search(r'([duDU])\1\1', t)))
    assert len(a) == len(b) and set(a+b) <= set('x+-udUD')
    d = Counter(track_changed=int(a != b))
    for name, x, y in zip(('hit','silent','wrong','run','oct3'), flags(a), flags(b)):
        d[name+'_added'] = int(y and not x)
        d[name+'_removed'] = int(x and not y)
    d['both_hits'] = d['earlier'] = d['later'] = 0
    if '+++' in a and '+++' in b:
        d['both_hits'] = 1
        d['earlier'] = int(a.index('+++') > b.index('+++'))
        d['later'] = int(a.index('+++') < b.index('+++'))
    d['blank_delta'] = b.count('-') - a.count('-')
    d['correct_delta'] = b.count('+') - a.count('+')
    d['wrong_delta'] = -d['correct_delta'] - d['blank_delta']
    return d

clips = {r['id']:r for r in read(base/'catalog.csv')}
trials = list(read(base/'native/trials.csv')) + list(read(base/'probes/trials.csv'))
trace = list(read(out/'trace.csv'))
assert len(trace) == len(trials) == 16998
sites = {int(r['line']):r for r in read(dev/'validation/v015/gates/coverage.csv')
         if r['isolated_probe'] == 'none'}
bounds = {217,221}
assert len(sites) == 34
exposed = {}
aspects = defaultdict(Counter)
totals = defaultdict(Counter)
matrix = defaultdict(Counter)
changes = []
selected = defaultdict(Counter)
flags = list(delta('+','+'))

def cohort(i):
    r = trials[i]
    return 'transformed' if i >= 6494 else ('review' if clips[r['id']]['review'] else 'screened')

for i, (a, r) in enumerate(zip(trace,trials)):
    assert int(a['index']) == i and a['track'] == r['track'] and a['third_ms'] == r['third_ms']
    for item in a['exits'].split():
        k, n, near, hops, start = map(int, item.split(','))
        assert 0 <= hops <= near <= n and start > 0 and k != 1955
        if k not in sites:
            continue
        group = cohort(i)
        d = Counter(exposed=1, exits=n, near_cases=int(near>0), near_exits=near, near_hops=hops)
        totals[k].update(d)
        aspects[k,group].update(d)
        matrix[k,group,r['mode'],clips[r['id']]['family']].update(d)
        if k not in bounds:
            assert (i,k) not in exposed
            exposed[i,k] = near

assert len(exposed) == 174646 and set(totals) == sites.keys()
for part in ('focus','raw','shifted','other','pairs'):
    plans = read(out/(part+'_plan.csv'))
    results = read(out/(part+'.csv'))
    for p, q in zip(plans, results, strict=True):
        assert all(p[key] == q[key] for key in p)
        i,k,j = (int(p[key]) for key in ('index','site','second'))
        a, r = trace[i], trials[i]
        group = cohort(i)
        family = clips[r['id']]['family']
        d = delta(a['track'], q['track'])
        d['replays'] = 1
        d['stream_changed'] = int(a['hash96'] != q['hash96'])
        assert d['stream_changed'] >= d['track_changed']
        if part in ('other','pairs'):
            selected[part,k,j,group].update(d)
        else:
            assert not j and k not in bounds
            exposed.pop((i,k))
            totals[k].update(d)
            aspects[k,group].update(d)
            matrix[k,group,r['mode'],family].update(d)
        if d['track_changed']:
            changes.append(dict(index=i, site=k, second=j, panel=group, part=part, mode=r['mode'],
                                family=family, instrument=r['instrument'], note=r['note'], case=r['case'],
                                original=a['track'], bypass=q['track'], **d))
assert not exposed
fields = ['exposed','exits','near_cases','near_exits','near_hops','replays','stream_changed'] + flags

def metrics(c):
    return {f:c[f] for f in fields}

def line(k, r):
    c = totals[k]
    assert c['exposed'] == c['replays'] or k in bounds
    observed_effect = ('contract' if k in bounds else
                   'loss or new run' if c['hit_removed'] or c['run_added'] or c['oct3_added'] else
                   'other track change' if c['track_changed'] else
                   'no coarse effect' if c['stream_changed'] else 'no stream effect')
    return dict(site=k, reason=r['reason'], observed_effect=observed_effect, **metrics(c))

save('sites.csv', (line(k,r) for k,r in sites.items()))
save('by-panel.csv', (dict(site=k, panel=g, **metrics(d)) for (k,g),d in sorted(aspects.items())))
save('by-family.csv', (dict(site=k, panel=g, mode=m, family=f, **metrics(d))
                       for (k,g,m,f),d in sorted(matrix.items())))
save('selected.csv', (dict(part=p, site=k, second=j, panel=g, **metrics(d))
                      for (p,k,j,g),d in sorted(selected.items())))
save('changed-tracks.csv', sorted(changes, key=lambda x:(x['site'],x['second'],x['index'])))
print('Validated all 34 sites and 174,646 isolated replays.',
      sum(c['replays'] for c in selected.values()),'additional replays.')
