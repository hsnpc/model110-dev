"""Check imposed center motion against matching non-turning vibrato and beat controls."""
import argparse
from pathlib import Path
import numpy as np

from capture import PROFILES, read, save
from score import held, load, triple, OBS_START, OBS_END, STOP, zipped


def center(x, control, amp, clock):
    t, y, _, displacement, vib, when, _, _, lo, hi = x
    tc, v, _, _, cvib, wc, _, _, a, b = control
    assert np.array_equal(t, tc)
    # Gaps stay unscored under resampling. With multiple voices, subtract
    # the entire control span so that a change of voice alone stays valid.
    valid = abs(v-cvib-np.clip(v-cvib, a, b)) <= 50.
    residual = np.where(valid, v-cvib, np.nan)
    if clock == 'source':
        assert np.all(np.diff(wc)>0.)
        target = np.interp(when, wc, residual, left=np.nan, right=np.nan)
    else:
        target = residual
    use = (t >= OBS_START) & (t < OBS_END)
    end = (t >= STOP+.10) & use
    dy = y-displacement-vib
    pair = use & np.isfinite(target) & (abs(dy-np.clip(dy, lo, hi)) <= 50.)
    error = np.maximum(abs(dy-target)-(hi-lo), 0.)
    tight = pair & (error <= min(1., abs(amp)/4))
    passing = pair & (error <= 5.)
    turn = pair & (t >= STOP)
    hit = triple(turn & tight)
    return dict(pairs=pair.sum(), abs_sum=error[pair].sum(), end_pairs=(pair & end).sum(),
                end_abs_sum=error[pair & end].sum(), supported=held(pair, end),
                arrived=int(bool(len(hit))), strict=held(tight, end), hold5=held(passing, end))


def evaluate(plan, obs, ref):
    rows = []
    for z in plan:
        for mode in PROFILES:
            prefix = z['key']+'_'+mode+'_'
            for path in ('vib', 'beat'):
                for name, source in [('fixed', ref), ('own', obs)]:
                    for clock in ('simultaneous', 'source'):
                        score = center(obs[prefix+path+'turn'], source[prefix+path], float(z['amp']), clock)
                        rows.append(dict(key=z['key'], panel=z['panel'], family=z['family'], id=z['id'],
                                         rate=z['rate'], mode=mode, path=path, guide=name, clock=clock, **score))
    return rows


def paired(old, new):
    result = []
    for a, b in zip(old, new, strict=True):
        keys = ('key', 'panel', 'family', 'id', 'rate', 'mode', 'path', 'guide', 'clock')
        assert all(a[k] == b[k] for k in keys)
        row = {k: a[k] for k in keys}
        for k in list(a)[len(keys):]:
            row[k+'2'], row[k+'3'] = a[k], b[k]
            if k in ('arrived', 'strict', 'hold5'):
                row['gain_'+k] = int(b[k]>a[k])
                row['loss_'+k] = int(b[k]<a[k])
        result.append(row)
    return result


def summarize(rows):
    result = []
    for panel in ('frozen', 'reed'):
        for path in ('vib', 'beat'):
            for guide in ('fixed', 'own'):
                for clock in ('simultaneous', 'source'):
                    row = dict(panel=panel, path=path, guide=guide, clock=clock)
                    group = [z for z in rows if all(row[k]==z[k] for k in row)]
                    row['trials'] = len(group)
                    for k in list(group[0])[9:]:
                        row[k] = sum(z[k] for z in group)
                    for prefix in ('', 'end_'):
                        for suffix in ('2', '3'):
                            row[prefix+'mae'+suffix] = round(row[prefix+'abs_sum'+suffix] /
                                                              row[prefix+'pairs'+suffix], 6)
                    result.append(row)
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for option in ('dev2', 'dev3', 'out'):
        p.add_argument('--'+option, type=Path, required=True)
    args = p.parse_args()
    plan = read(args.dev2/'plan.csv')
    assert read(args.dev3/'plan.csv') == plan
    old, new = load(args.dev2), load(args.dev3)
    rows = paired(evaluate(plan, old, old), evaluate(plan, new, old))
    zipped(args.out/'center.csv.gz', rows)
    save(args.out/'center-summary.csv', summarize(rows))
