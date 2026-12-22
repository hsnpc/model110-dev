"""Paired holdout comparison with exact callback and input alignment."""
import argparse
from pathlib import Path

import numpy as np

from capture import read, save, PATHS
from score import OBS_START, OBS_END, dry_reference, evaluate, load, summary, zipped

POSITIVE = ('strict', 'hold5', 'arrived', 'first_leg', 'last_leg', 'both', 'verified5')
NEGATIVE = ('departed', 'excursions', 'post_excursions')


def same(a, b):
    return (a == b) | (np.isnan(a) & np.isnan(b))


def number(z):
    return float(z) if np.isfinite(z) else ''


def check_inputs(old, new):
    assert read(old/'plan.csv') == read(new/'plan.csv')
    a, b = read(old/'streams.csv'), read(new/'streams.csv')
    assert len(a) == len(b) == 2646
    assert read(old/'build.csv')[0]['roster'] == read(new/'build.csv')[0]['roster']
    for u, v in zip(a, b, strict=True):
        h, k = u.pop('raw_sha'), v.pop('raw_sha')
        assert u == v
        yield dict(**u, dev2=h, dev3=k)


def landmarks(x, dry, path):
    t, y, _, center, vib, clock, guide, _, lo, hi = x
    fixed = dry_reference(dry, clock)
    use = (t >= OBS_START) & (t < OBS_END)
    shift = center + vib
    corrected = y-shift
    coarse = abs(corrected-np.clip(corrected, lo, hi)) > 50.
    pair = use & np.isfinite(y) & (abs(fixed) <= 50.) & ~coarse
    def err(ref):
        delta = corrected-ref
        return abs(delta-np.clip(delta, lo, hi))
    return dict(fixed=fixed, guide=guide, shift=shift, coarse=coarse, pair=pair, use=use,
                span=err(fixed), partial=err(guide), center=abs(y-fixed-center))


def frame_comparison(z, stream, old, new, dry):
    path = stream['path']
    a, b = landmarks(old, dry, path), landmarks(new, dry, path)
    # Every excitation/control sample and reference coordinate must match.
    for i in (0, 3, 4, 5, 6, 8, 9):
        np.testing.assert_array_equal(old[i], new[i])
    changes = ~same(old[1], new[1])
    target = ~same(old[2], new[2])
    power = ~same(old[7], new[7])
    assert not np.any(changes | target | power) or stream['dev2'] != stream['dev3']
    mode = stream['mode']
    both = a['pair'] & b['pair']
    common = a['use'] & np.isfinite(old[1]) & np.isfinite(new[1])
    supported = common & (abs(a['fixed']) <= 50.)
    partial = common & (abs(a['guide']) <= 50.)
    seen = np.isfinite(old[1])
    voiced = np.isfinite(new[1])
    ident = dict(key=z['key'], panel=z['panel'], family=z['family'], id=z['id'], rate=z['rate'],
                 mode=mode, path=path)
    diff = dict(**ident, frames=len(changes), raw_changed=int(stream['dev2'] != stream['dev3']),
                changed=changes.sum(), target=target.sum(), power=power.sum(),
                gained=(~seen & voiced).sum(), lost=(seen & ~voiced).sum(),
                new_coarse=(common & b['coarse'] & ~a['coarse']).sum(),
                old_coarse=(common & a['coarse'] & ~b['coarse']).sum(),
                shared=both.sum(), shared2=a['span'][both].sum(), shared3=b['span'][both].sum(),
                all_dry=supported.sum(), all_dry2=a['span'][supported].sum(), all_dry3=b['span'][supported].sum(),
                partial=partial.sum(), partial2=a['partial'][partial].sum(), partial3=b['partial'][partial].sum())
    rows = []
    for i in np.flatnonzero(changes | power | target):
        rows.append(dict(**ident, idx=i, at_ms=old[0, i]*1000,
            dev2=number(old[1, i]), dev3=number(new[1, i]),
            target2=old[2, i], target3=new[2, i], rms2=old[7, i], rms3=new[7, i],
            center=old[3, i], swing=old[4, i], lo=old[8, i], hi=old[9, i],
            dry=number(a['fixed'][i]), partial=number(a['guide'][i]),
            shared=int(both[i]), dry_supported=int(supported[i]), partial_supported=int(partial[i]),
            err2=number(a['span'][i]), err3=number(b['span'][i]),
            spectral2=number(a['partial'][i]), spectral3=number(b['partial'][i])))
    return diff, rows


def keyed(a, b):
    keys = ('key', 'panel', 'family', 'id', 'rate', 'mode', 'path', 'guide')
    assert all(a[k] == b[k] for k in keys)
    row = {k: a[k] for k in keys}
    for k in POSITIVE+NEGATIVE:
        row['gain_'+k] = int(a[k] != '' and (b[k]>a[k] if k in POSITIVE else b[k]<a[k]))
        row['loss_'+k] = int(a[k] != '' and (b[k]<a[k] if k in POSITIVE else b[k]>a[k]))
    both = a['arrival_ms'] != '' and b['arrival_ms'] != ''
    row['earlier'] = int(both and b['arrival_ms'] < a['arrival_ms'])
    row['later'] = int(both and b['arrival_ms'] > a['arrival_ms'])
    row['arrival_delta_ms'] = b['arrival_ms']-a['arrival_ms'] if both else ''
    return row


def stats(keyed_rows, comparisons):
    # All direction tests use the fixed dry guide. The other two references
    # are exported separately for sensitivity checks.
    groups = []
    for panel in ('frozen', 'reed'):
        families = sorted({z['family'] for z in comparisons if z['panel'] == panel})
        for family in ['ALL', *families]:
            for path in PATHS:
                def subset(rows):
                    return [z for z in rows if z['panel'] == panel and z['path'] == path
                            and (family == 'ALL' or family == z['family'])]
                diffs = subset(comparisons)
                scores = [z for z in subset(keyed_rows) if z['guide'] == 'fixed']
                assert len(diffs) == len(scores) > 0
                result = dict(panel=panel, family=family, path=path, trials=len(diffs),
                              streams_changed=sum(bool(d['changed']) for d in diffs),
                              sources_changed=len({d['id'] for d in diffs if d['changed']}))
                for key in list(diffs[0])[7:]:
                    result[key] = sum(d[key] for d in diffs)
                for key in list(scores[0])[8:-1]:
                    result[key] = sum(s[key] for s in scores)
                for metric in ('shared', 'all_dry', 'partial'):
                    n = result[metric]
                    for version in ('2', '3'):
                        result[metric+'_mae'+version] = round(result[metric+version]/n, 6) if n else ''
                groups.append(result)
    return groups


def compare(a, b, out):
    out.mkdir(exist_ok=True, parents=True)
    plan = read(a/'plan.csv')
    streams = list(check_inputs(a, b))
    old, new = load(a), load(b)
    assert list(old) == list(new)
    obs2, obs3 = evaluate(plan, old, old), evaluate(plan, new, old)
    diffs, frames = [], []
    for stream in streams:
        z = plan[int(stream['key'])]
        assert z['key'] == stream['key']
        prefix = z['key']+'_'+stream['mode']+'_'
        name = prefix+stream['path']
        diff, changes = frame_comparison(z, stream, old[name], new[name], old[prefix+'dry'])
        diffs.append(diff)
        frames.extend(changes)
    cases = [keyed(x, y) for x, y in zip(obs2, obs3, strict=True)]
    report = stats(cases, diffs)
    if frames:
        save(out/'changed-frames.csv', frames)
    else:
        (out/'changed-frames.csv').write_text('key,panel,family,id,rate,mode,path,idx,at_ms,dev2,dev3\n')
    zipped(out/'stream-comparisons.csv.gz', diffs)
    zipped(out/'paired.csv.gz', cases)
    zipped(out/'dev3.csv.gz', obs3)
    save(out/'dev3-summary.csv', summary(obs3))
    save(out/'paired-summary.csv', report)
    save(out/'dev3-build.csv', read(b/'build.csv'))
    save(out/'dev3-streams.csv', read(b/'streams.csv'))
    if (out/'dev2-summary.csv').exists():
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            result = Path(folder)/'reconstructed.csv'
            save(result, summary(obs2))
            assert result.read_bytes() == (out/'dev2-summary.csv').read_bytes()
    for row in report:
        if row['family'] == 'ALL':
            print(*(row[k] for k in ('panel path streams_changed changed target lost gained shared_mae2 '
                                     'shared_mae3 loss_strict loss_hold5 loss_excursions').split()))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('dev2', 'dev3', 'out'):
        p.add_argument('--'+arg, type=Path, required=True)
    args = p.parse_args()
    compare(args.dev2, args.dev3, args.out)
