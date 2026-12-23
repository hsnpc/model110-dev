"""Sensitivity of low-piano comparisons to the inharmonicity of recorded strings."""
from functools import lru_cache
import itertools
from math import log2, sqrt
from statistics import median

from reference import read, write
from compare import suite


def cents(a, b):
    return 1200 * log2(a / b)


def fit(orders, partials):
    # For a stiff string, (f_n / n)^2 is affine in n^2 - 1. A median
    # pair slope reduces leverage from ambiguous individual upper orders.
    y = {i: partials[i]**2 for i in orders}
    slope = median((y[j]-y[i]) / (j*j-i*i) for i, j in itertools.combinations(orders, 2))
    intercept = median(y[i] - slope*(i*i-1) for i in orders)
    if not 0 <= slope < intercept:
        return None
    root = sqrt(intercept)
    coefficient = slope / (intercept - slope)
    residual = median(abs(cents(partials[i], sqrt(intercept + slope*(i*i-1)))) for i in orders)
    return root, coefficient, residual


def estimate(signal, ms, nominal, spectrum):
    pair = [spectrum(signal, round(48*ms), span, nominal) for span in (160, 240)]
    a, b = pair
    orders = sorted(i for i in a.keys() & b.keys() if i > 1 and abs(cents(a[i], b[i])) <= 5)
    result = dict(orders=' '.join(map(str, orders)), reason='coverage', f1_160_hz='', f1_240_hz='',
                  b_160='', b_240='', max_median_residual_c='', lower_hz='', upper_hz='', guide_hz='')
    if len(orders) < 5 or orders[0] > 4 or orders[-1] - orders[0] < 4:
        return result
    estimates = []
    for omit in [None, *orders]:
        used = [i for i in orders if i != omit]
        for parts in pair:
            value = fit(used, parts)
            if value is None:
                result.update(reason='nonphysical')
                return result
            estimates.append(value)
    roots = [r for r, _, _ in estimates]
    lower, upper = min(roots), max(roots)
    residual = max(e for _, _, e in estimates)
    result.update(f1_160_hz=roots[0], f1_240_hz=roots[1], b_160=estimates[0][1], b_240=estimates[1][1],
                  max_median_residual_c=residual, lower_hz=lower, upper_hz=upper)
    if residual > 2:
        result.update(reason='residual')
    elif cents(upper, lower) > 3:
        result.update(reason='spread')
    elif max(abs(cents(v, nominal)) for v in roots) > 50:
        result.update(reason='range')
    else:
        result.update(reason='usable', guide_hz=sqrt(roots[0] * roots[1]))
    return result


def audit(dest, signal, spectrum):
    @lru_cache(maxsize=1024)
    def guide(clip, ms):
        meta = suite.catalog[clip]
        x = signal(clip)[:round(48*float(meta['available_ms']))]
        nominal = 440 * 2**((int(meta['midi'])-69) / 12)
        return estimate(x, ms, nominal, spectrum)

    rows = []
    for e in read(dest/'changed.csv'):
        left, right = float(e['dev4_hz']), float(e['dev5_hz'])
        if e['family'] != 'Piano' or min(left, right) > 132:
            continue
        rate = int(e['rate'])
        t = 1000 * ((int(e['sample']) - int(e['pad']))/rate - .5)
        hop = 1000 * (1050 if rate == 44100 else 1144) / rate
        for where, ms in [('callback', t), ('center', t - 1.5*hop)]:
            result = guide(e['id'], ms)
            f = result['guide_hz']
            direction = 'unsupported'
            if f:
                # The two interval endpoints bracket all estimates. Absolute
                # errors can only exchange rank at the logarithmic midpoint.
                errors = [abs(cents(right, g)) - abs(cents(left, g))
                          for g in (result['lower_hz'], result['upper_hz'])]
                direction = 'closer' if max(errors) < 0 else 'farther' if min(errors) > 0 else 'mixed'
            rows.append(dict(**e, center=where, fit_ms=round(ms, 4), **result,
                             dev4_c=cents(left, f) if f else '', dev5_c=cents(right, f) if f else '',
                             direction=direction))
    if rows:
        write(dest/'piano-fit.csv', rows)
