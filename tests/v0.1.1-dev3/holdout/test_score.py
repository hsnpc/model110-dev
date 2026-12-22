"""Checks for the held endpoint, guide masks and mixture limits."""
import numpy as np
from score import score, dry_reference

t = np.arange(.0, .96, .02)
x = np.zeros((10, len(t)))
x[0] = x[5] = t
zero = np.zeros_like(t)
x[1] = x[3] = np.interp(t, [.125, .565], [0., 10.])
a = score(x, zero, 10., 'turn')
assert a['strict'] and a['hold5'] and not a['departed']
x[1, -1] += 1.000001
assert not score(x, zero, 10., 'turn')['strict']
x[1, -3:] += 5.001
b = score(x, zero, 10., 'turn')
assert b['departed'] and not b['hold5']
x[1] = x[3]+7.
x[9] = 2.
c = score(x, zero, 10., 'beatturn')
assert c['hold5'] and not c['excursions'] and c['opposed'] == ''
x[1] += .000001
assert score(x, zero, 10., 'beatturn')['excursions']
x[1] = np.nan
d = score(x, zero, 10., 'turn')
assert not d['hold5'] and d['n'] == d['absent'] and not d['pairs']
x[1] = 3.
x[1, 3] = np.nan
x[1, 5] = 60.
assert np.isnan(dry_reference(x, [.05, .07, .09, .10])).all()
x[1] = 0.
x[3] = 0.
x[4] = np.sin(t*10)*17
x[9] = 0.
x[1] = x[4]
v = score(x, zero, 10., 'vib')
assert v['abs_sum'] < 1e-9 and v['center_sum'] > 10.
print('Holdout scoring checks passed')

from center import center
from capture import BREAKS, STEPS
x[1] = x[4]
control = x.copy()
for clock in ('simultaneous', 'source'):
    x[3] = 10*np.interp(t, BREAKS, STEPS)
    x[1] = x[4]+x[3]
    c = center(x, control, 10., clock)
    assert c['strict'] and c['abs_sum'] < 1.e-10
    x[1] = x[4]
    assert not center(x, control, 10., clock)['hold5']
print('Center comparison checks passed')

from troughs import minima
control[7] = x[7] = .01
x[7, 23] = .003
dips, near = minima(x, control)
assert dips == [23] and near.sum() == 5
control[7, 23] = .003
assert not minima(x, control)[0]
print('Local minimum checks passed')
