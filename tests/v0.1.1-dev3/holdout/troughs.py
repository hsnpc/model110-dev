"""Stationary mixtures near reproducible, local level minima."""
import argparse
from pathlib import Path

import numpy as np

from capture import PROFILES, read, save
from score import OBS_START, OBS_END, load, triple, zipped
from holdout_pair import landmarks


def minima(x, dry):
    t = x[0]
    n = len(t)
    np.testing.assert_array_equal(t, dry[0, :n])
    level = 20*np.log10(np.maximum(x[7], 1.e-12))
    reference = 20*np.log10(np.maximum(dry[7, :n], 1.e-12))
    contrast = level-reference
    active = (t >= OBS_START) & (t < OBS_END)
    dips = []
    for k in np.flatnonzero(active & (contrast <= -4.) & (reference >= -75.)):
        if k < 4 or k+4 >= n:
            continue
        if contrast[k] > contrast[k-1] or contrast[k] >= contrast[k+1]:
            continue
        if min(contrast[k-4:k].max(), contrast[k+1:k+5].max()) >= contrast[k]+4.:
            dips.append(k)
    near = np.zeros(n, dtype=bool)
    for k in dips:
        near[k-2:k+3] = True
    return dips, active & near


def describe(x, dry, zone):
    obs = landmarks(x, dry, 'beat')
    valid = obs['pair'] & zone
    bad = valid & (obs['span'] > 5.)
    place = np.isfinite(x[1]) & zone
    reason = obs['coarse'] & place
    return dict(pairs=valid.sum(), supported=int(bool(len(triple(valid)))),
                gap=(zone & ~place).sum(), coarse=reason.sum(), abs_sum=obs['span'][valid].sum(),
                exceed=bad.sum(), excursion=int(bool(len(triple(bad)))))


def evaluate(plan, old, new):
    rows = []
    for z in plan:
        for mode in PROFILES:
            prefix = z['key']+'_'+mode+'_'
            case = prefix+'beat'
            base = prefix+'dry'
            dips, zone = minima(old[case], old[base])
            # RMS is a property of this controlled input. A new build
            # changing the mask requires investigation.
            np.testing.assert_array_equal(old[case][7], new[case][7])
            np.testing.assert_array_equal(old[base][7], new[base][7])
            a = describe(old[case], old[base], zone)
            b = describe(new[case], old[base], zone)
            row = dict(key=z['key'], panel=z['panel'], family=z['family'], id=z['id'], mode=mode,
                       minima=len(dips), marked=int(bool(dips)), near=zone.sum(),
                       indices=' '.join(map(str, dips)))
            for k in a:
                row[k+'2'] = a[k]
                row[k+'3'] = b[k]
            row['new_excursion'] = int(b['excursion'] > a['excursion'])
            row['removed_excursion'] = int(b['excursion'] < a['excursion'])
            rows.append(row)
    return rows


def summarize(rows):
    groups = []
    for panel in ('frozen', 'reed'):
        for family in ['ALL', *sorted({z['family'] for z in rows if z['panel'] == panel})]:
            group = [z for z in rows if z['panel'] == panel and (family == 'ALL' or z['family'] == family)]
            result = dict(panel=panel, family=family, trials=len(group))
            for k in list(rows[0])[5:]:
                if k != 'indices':
                    result[k] = sum(z[k] for z in group)
            for version in ('2', '3'):
                n = result['pairs'+version]
                result['mae'+version] = round(result['abs_sum'+version]/n, 6) if n else ''
            groups.append(result)
    return groups


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for option in ('dev2', 'dev3', 'out'):
        p.add_argument('--'+option, type=Path, required=True)
    args = p.parse_args()
    plan = read(args.dev2/'plan.csv')
    assert read(args.dev3/'plan.csv') == plan
    rows = evaluate(plan, load(args.dev2), load(args.dev3))
    zipped(args.out/'troughs.csv.gz', rows)
    save(args.out/'troughs-summary.csv', summarize(rows))
