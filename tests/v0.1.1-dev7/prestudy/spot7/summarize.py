"""Check measured outcomes and generate a one-row-per-departure ledger."""
import csv
from collections import Counter
from pathlib import Path
import math
import sys

root = Path.cwd()
data = root / 'spot7'
out = root / 'diagnostics'
out.mkdir(exist_ok=True)
results = root / 'InstrumentTuner110_Dev/validation/v0.1.1-dev6'

def rows(path):
    with path.open(newline='') as handle:
        return list(csv.DictReader(handle))

def save(name, data):
    with (out / name).open('w', newline='') as handle:
        writer = csv.DictWriter(handle, list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)

def key(row):
    return (row['id'], row['path'], row['mode'])

trials = rows(data / 'sensitivity.csv')
assert len(trials) == len(set(map(key, trials))) == 1440
native = {key(r): r for r in rows(results/'real/cases.csv')
          if r['version'] == 'dev6' and r['guide'] == 'fixed'}
spectrum = {key(r): r for r in rows(results/'real/cases.csv')
            if r['version'] == 'dev6' and r['guide'] == 'spectrum'}
gap = {key(r): r for r in rows(data/'orders.csv') if r['when'] == 'peak'}
trace = {}
for row in rows(data/'dep.csv'):
    trace.setdefault(key(row), []).append(row)
assert len(gap) == len(trace) == 102
ledger = []
counts = Counter()
for k, g in gap.items():
    r = native[k]
    assert r['departed'] == '1'
    t = float(r['departure_ms'])
    event = [x for x in trace[k] if -.1 < t - float(x['ms']) < 48.5]
    assert len(event) == 3
    assert abs(abs(float(g['referr'])) - float(r['peak_after'])) < 1e-6
    for x in event:
        assert abs(1200*math.log2(float(x['output'])/float(x['enter']))) < 1e-5 or float(x['branch']) != 0
    band = 'over_5' if int(r['over5_run']) else 'over_1_only' if int(r['over1_run']) else 'strict_only'
    counts[band, r['terminal3']] += 1
    direction = math.copysign(1.0, float(g['referr']))
    primary = all(float(g[f])*direction > 1.0 for f in ['referr', 'specerr', 'mis0'])
    timing = primary and float(g['mis1'])*direction > 1.0
    def adjusted(sample):
        return sum(int(float(x['branch']) != 0) for x in sample)
    ledger.append(dict(
        id=k[0], path=k[1], mode=k[2], family=r['family'], move_c=r['amount'],
        tolerance_c=min(1., abs(float(r['amount']))*.25),
        arrival_ms=r['arrival_ms'], confirmed_exit_ms=r['departure_ms'],
        repeated_error=band, final_three_inside=r['terminal3'],
        changed_in_three=adjusted(event),
        changed_100_600=adjusted([x for x in trace[k] if 100 <= float(x['ms']) <= 600]),
        clamp_counter_active=int(any(float(x['clamp']) > 0 for x in event)),
        new_track=int(any(float(x['age']) == 1 for x in event)),
        peak_ms=round(float(g['ms']), 4), frozen_error_c=g['referr'],
        spectral_error_c=g['specerr'], partial_change_error_c=g['mis0'],
        earlier_partial_change_error_c=g['mis1'], cluster_size=g['n0'],
        spectral_follow_up=spectrum[k]['eligible_after'], aligned_at_peak=int(primary),
        aligned_with_one_hop_shift=int(timing)))
ledger.sort(key=lambda r:(-r['aligned_with_one_hop_shift'], -r['aligned_at_peak'],
                          r['final_three_inside'], -abs(float(r['frozen_error_c'])), r['id']))
assert len(set(x['id'] for x in ledger)) == 28
assert len(set((x['id'], x['path']) for x in ledger)) == 51
assert [sum(x[f] > 0 for x in ledger) for f in (
    'changed_in_three','changed_100_600','clamp_counter_active','new_track',
    'aligned_at_peak','aligned_with_one_hop_shift')] == [3,13,32,5,24,14]
assert counts == {('over_5','0'):5, ('over_1_only','0'):29, ('over_1_only','1'):16,
                  ('strict_only','0'):17, ('strict_only','1'):35}
save('ledger.csv', ledger)
summary = []
for k in ['arrived','eligible_after','departed','over1_run','over5_run','terminal3','hold','hold1','hold5','fixed']:
    pairs = [(int(q['dev6_'+k]), int(q['diag_'+k])) for q in trials if q['dev6_'+k] != '']
    summary.append(dict(measure=k, n=len(pairs), dev6=sum(x for x,y in pairs),
                        disabled=sum(y for x,y in pairs), gained=sum(y>x for x,y in pairs),
                        lost=sum(y<x for x,y in pairs)))
assert (summary[-1]['n'], summary[-1]['dev6'], summary[-1]['disabled']) == (811,102,133)
assert (summary[2]['dev6'], summary[2]['disabled']) == (102,137)
save('bound-comparison.csv', summary)
probe = rows(data/'offsets.csv')
assert len(probe) == 396
stats = []
for label in ('up_down','down_up','oca'):
    selected = [r for r in probe if label in r['id'] and (label == 'oca' or float(r['ms']) < 100)]
    for mode in ('standard','prostrong','basic','all'):
        batch = [r for r in selected if mode == 'all' or r['mode'] == mode]
        threshold = 1 if label == 'oca' else 5
        assert len({r['pad'] for r in batch}) == 9
        rec = dict(panel=label, mode=mode, n=len(batch), limit_c=threshold)
        for tag in ('dev5', 'dev6', 'omit_sparse'):
            error = [abs(float(r[tag+'_error_c'])) for r in batch]
            assert all(map(math.isfinite, error))
            rec[tag+'_over'] = sum(x>threshold for x in error)
            rec[tag+'_mae'] = round(sum(error)/len(error), 5)
        assert all(r['dev5_c']==r['omit_sparse_c'] for r in batch)
        stats.append(rec)
assert [(r['n'],r['dev5_over'],r['dev6_over']) for r in stats if r['mode']=='all'] == [(114,88,97),(114,96,108),(54,44,42)]
save('offset-summary.csv', stats)
print('Checked 1,440 trials, 102 departures, and 396 diagnostic readings.')
