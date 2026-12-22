"""Paired evaluation of imposed motion against a dry callback trace and partial evidence."""
import argparse
import csv
import gzip
from pathlib import Path

import numpy as np

from capture import BREAKS, STEPS, PROFILES, PATHS, STOP, read, save

OBS_START, OBS_END = .185, .96


def triple(mask):
    return np.flatnonzero(mask[2:] & mask[1:-1] & mask[:-2]) + 2


def held(mask, end):
    return int(mask[end].mean() >= .90 and mask[end][-3:].all())


def dry_reference(dry, where):
    # Do not cross unsupported or distant dry frames.
    y = np.where(abs(dry[1]) <= 50., dry[1], np.nan)
    return np.interp(where, dry[0], y, left=np.nan, right=np.nan)


def score(x, ref, amp, path):
    t, y, _, center, vib, _, _, _, lo, hi = x
    moving = path.endswith('turn')
    mixture = path.startswith('beat')
    use = (t >= OBS_START) & (t < OBS_END)
    post = (t >= STOP) & use
    end = (t >= STOP+.10) & post
    assert end.sum() >= 10
    target = ref + center + vib
    e = y-target
    span = np.maximum(np.maximum(lo-e, e-hi), 0.)
    supported = use & (abs(ref) <= 50.)
    voiced = use & np.isfinite(y)
    wrong = voiced & (abs(y-center-vib - np.clip(y-center-vib, lo, hi)) > 50)
    pair = supported & voiced & ~wrong
    ok5 = pair & (span <= 5.)
    strict = pair & (span <= min(1., abs(amp)/4))
    hit = triple(post & strict)
    arrival = (t[hit[0]] - STOP)*1000 if len(hit) else ''
    depart = int(bool(len(hit) and len(triple(post & ~strict & (t > t[hit[0]])))))
    dy, dt = np.diff(y), np.diff(target)
    adj = pair[1:] & pair[:-1]
    jump = adj & (abs(dy) > 5.)
    conflict = jump & (dy*dt < 0.)
    # A mixture has a component span. There is no unique instantaneous
    # target, center, or direction metric for a beating voice.
    result = dict(n=use.sum(), voiced=voiced.sum(), absent=(use & ~voiced).sum(),
                  coarse=wrong.sum(), supported=supported.sum(), pairs=pair.sum(),
                  abs_sum=span[pair].sum(), end_supported=held(supported, end),
                  hold5=held(ok5, end), excursions=int(bool(len(triple(pair & ~ok5)))),
                  post_excursions=int(bool(len(triple(post & pair & ~ok5)))),
                  adjacent=adj.sum(), jumps=jump.sum())
    single = dict(center_sum=abs(y-ref-center)[pair].sum(), opposed=conflict.sum(),
                  opposed_gt1=(conflict & (abs(dt)>1.)).sum(),
                  step_sum=abs(dy-dt)[adj].sum(), step5=(adj & (abs(dy-dt)>5.)).sum())
    # A stall near zero may appear to pass a loose hold on small moves.
    # Check both signed legs independently, using the same three-frame dwell.
    crosses = []
    for j in (0, 2):
        half = STEPS[j+1]/2
        frac = (half-STEPS[j])/(STEPS[j+1]-STEPS[j])
        start = BREAKS[j] + frac*(BREAKS[j+1]-BREAKS[j])
        until = BREAKS[j+2] if j == 0 else OBS_END
        leg = pair & (t >= start) & (t < until)
        proper_side = (y-ref-amp*half)*np.sign(amp*half) >= 0
        crosses.append(int(bool(len(triple(leg & proper_side)))))
    stop = dict(strict=held(strict, end), arrived=int(bool(len(hit))), arrival_ms=arrival, departed=depart,
                first_leg=crosses[0], last_leg=crosses[1], both=int(all(crosses)),
                verified5=int(all(crosses)) * held(ok5, end))
    result.update({k: '' if mixture else v for k, v in single.items()})
    result.update({k: v if moving and path == 'turn' else '' for k, v in stop.items()})
    return result


def aggregate(rows):
    def value(k):
        values = [float(z[k]) for z in rows if z[k] != '']
        return sum(values) if values else None
    def ratio(k, denom):
        v, n = value(k), value(denom)
        return round(v/n, 6) if v is not None and n else ''
    keys = ('n voiced absent coarse supported pairs end_supported hold5 excursions post_excursions '
            'adjacent jumps opposed opposed_gt1 step5 strict arrived departed first_leg last_leg both verified5').split()
    out = dict(trials=len(rows), mae_c=ratio('abs_sum', 'pairs'), center_mae_c=ratio('center_sum', 'pairs'),
               step_mae_c=ratio('step_sum', 'adjacent'))
    for k in keys:
        v = value(k)
        out[k] = int(v) if v is not None else ''
    return out


def summary(rows):
    result = []
    for panel in ('frozen', 'reed'):
        group = [z for z in rows if z['panel'] == panel]
        for family in ['ALL', *sorted({z['family'] for z in group})]:
            for path in PATHS:
                for ref in ('fixed', 'own', 'partial'):
                    selected = [z for z in group if z['path'] == path and z['guide'] == ref
                                and (family == 'ALL' or z['family'] == family)]
                    result.append(dict(panel=panel, family=family, path=path, guide=ref, **aggregate(selected)))
    return result


def evaluate(plan, traces, baseline):
    rows = []
    for z in plan:
        for mode in PROFILES:
            prefix = z['key']+'_'+mode+'_'
            dry = baseline[prefix+'dry']
            own = traces[prefix+'dry']
            for path in PATHS:
                x = traces[prefix+path]
                refs = {'fixed': dry_reference(dry, x[5]), 'own': dry_reference(own, x[5]), 'partial': x[6]}
                for name, ref in refs.items():
                    rows.append(dict(key=z['key'], panel=z['panel'], family=z['family'], id=z['id'],
                                     rate=z['rate'], mode=mode, path=path, guide=name,
                                     **score(x, ref, float(z['amp']), path)))
    return rows


def load(work):
    with np.load(work/'traces.npz') as npz:
        return dict(npz)


def zipped(path, rows):
    with gzip.open(path, 'wt', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def baseline(work, out):
    out.mkdir(exist_ok=True, parents=True)
    obs = load(work)
    rows = evaluate(read(work/'plan.csv'), obs, obs)
    table = summary(rows)
    zipped(out/'dev2.csv.gz', rows)
    save(out/'dev2-summary.csv', table)
    for z in table:
        if z['guide'] == 'fixed' and z['family'] == 'ALL':
            print(*(z[k] for k in 'panel path trials mae_c center_mae_c opposed step5 strict hold5 excursions'.split()))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dev2', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    baseline(args.dev2, args.out)
