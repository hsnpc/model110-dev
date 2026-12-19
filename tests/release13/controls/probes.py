"""Paired bass and fourth-partial controls. The synthesis uses no application output."""
from dataclasses import dataclass, asdict
from hashlib import sha256

import numpy as np


# MIDI root, live A4 in Hz, source detuning in cents. No synthetic root repeats
# across the two partitions. Include low and high reference endpoints.
BASS = {
    'development': [(12, 390, 14), (12, 440, 0), (17, 434, -23),
                    (21, 440, 9), (24, 490, -19), (26, 440, 18),
                    (31, 430, -12), (33, 440, -21), (36, 440, 0),
                    (41, 440, -15), (45, 452, 24), (48, 440, -6)],
    'reserved': [(12, 490, -9), (23, 423, 26), (34, 460, -25), (44, 404, 7)],
}
UPPER = {
    'development': [(43, 440, 12), (48, 440, 19), (53, 440, -6),
                    (59, 452, 28), (60, 440, -20), (65, 440, -19),
                    (69, 440, 0), (76, 438, -21), (81, 440, 12), (84, 490, -27)],
    'reserved': [(49, 426, -9), (58, 405, 11), (73, 440, -18), (83, 480, 14)],
}


@dataclass(frozen=True)
class Scene:
    case: str
    split: str
    group: str
    pair: str
    sample_rate: int
    reference: int
    midi: int
    cents: int
    root: float
    guide: float
    rival: float
    previous: float
    onset: int
    end: int
    transition: bool
    pickup: bool

    def row(self, y):
        return dict(**asdict(self), samples=len(y), pcm_sha256=sha256(y).hexdigest(),
                    scored_pcm_sha256=sha256(y[self.onset:self.end]).hexdigest())


def envelope(t, attack, life):
    x = np.maximum(t, 0)
    return -np.expm1(-x / attack) * np.exp(-x / life)


def phase(t, freq, p):
    return np.sin((2 * np.pi * freq) * t + p)


def render(split, midi, reference, cents, number, kind):
    """The sparse pairs share exactly the same scored PCM after the final onset."""
    f = reference * 2 ** ((midi - 69 + cents / 100) / 12)
    sr = (44100, 48000, 48000, 44100)[number % 4]
    pad = (0, 421, 1536, 73, 1749, 512)[number % 6]
    at = round(sr * (0.84 + 0.037 * (number % 3))) + pad
    end = at + round(sr * 0.50)
    t = (np.arange(end + round(sr * 0.05)) - at) / sr
    offset = 0.51 + 0.024 * (number % 4)
    lead = 0.68 + 0.25 * (number % 4)
    gain = (0.015, 0.008, 0.026, 0.019)[number % 4]
    seed = (number + 1) * 0.457
    prefix = f'{kind}{number:02}'

    def scene(group, x, guide, rival, previous, pair, transition, pickup):
        meta = Scene(prefix + '_' + group, split, group, prefix + '_' + pair,
                     sr, reference, midi, cents, f, guide, rival, previous,
                     at, end, transition, pickup)
        y = np.asarray(gain * x, dtype='<f4')
        assert np.isfinite(y).all() and np.abs(y).max() < .5
        return meta, y

    if kind == 'bass':
        # A heavily attenuated fundamental and several stiff-string components.
        x = np.zeros_like(t)
        for k, amp in enumerate((.014, .18, .62, .85, 1., .71, .31, .18), 1):
            b = (1 + number % 4) * 0.000017
            hz = f * k * np.sqrt((1 + b * k * k) / (1 + b))
            x += amp * envelope(t, .006, 1.65 - .065*k) * phase(t, hz, seed*k*k)
        yield scene('weak_root', x, f, 2*f, 0, 'weak', False, True)
        for orders in ((2, 3), (4, 5, 6)):
            label = ''.join(str(k) for k in orders)
            # Fixed levels after the initial ramp allow a controlled history test.
            # The last line is loudest in both scenes. Causal pre-gain is retained.
            for stagger in (False, True):
                x = np.zeros_like(t)
                for j, k in enumerate(orders):
                    age = offset * (len(orders) - 1 - j) / (len(orders) - 1) if stagger else 0.
                    env = np.minimum(np.maximum((t + age) / .005 + (0 if k == orders[-1] else 1), 0), 1)
                    weight = 1.1 if k == orders[-1] else (.47 + j * .14)
                    x += weight * env * phase(t, f*k, seed*k)
                group = ('separate_' if stagger else 'missing_') + label
                guide, rival = (orders[-1]*f, f) if stagger else (f, orders[-1]*f)
                yield scene(group, x, guide, rival, orders[-2]*f if stagger else 0.,
                            label, stagger, number % 4 == 0)
    else:
        # Same decaying root and same initial fourth partial in both conditions.
        # Half of the genuine new plucks coincide with 4f, the rest are detuned.
        b = .000008 * (1 + number % 3)
        x = np.zeros_like(t)
        for k, amp in enumerate((1., .57, .36, .15, .10), 1):
            freq = k * f * np.sqrt((1 + b * k*k) / (1 + b))
            x += amp * envelope(t + offset, .005, lead + .05*k) * phase(t, freq, seed*k)
        fourth = 4*f * np.sqrt((1 + b * 16) / (1 + b))
        top = 4*f * 2 ** ((0 if number % 2 == 0 else (-18 if number % 4 == 1 else 24)) / 1200)
        burst = (1.3 + (number % 3)*.40) * envelope(t, .012, .88)
        swell = x + burst * phase(t, fourth, seed*4)
        yield scene('fourth_swell', swell, f, fourth, f, 'high', False, number % 4 == 0)
        high = phase(t, top, .2 - seed)
        for k, amp in ((2, .25), (3, .14)):
            freq = top*k * np.sqrt(1 + .00014 * (k*k-1))
            if freq < .41*sr:
                high += amp * phase(t, freq, seed*k)
        pluck = x + burst * high
        yield scene('upper_pluck', pluck, top, f, f, 'high', True, number % 4 == 0)
        # Positive control with the very same upper attack and a rapidly muted prior string.
        decay = np.exp(-np.maximum(t, 0) / .008)
        yield scene('damped_pluck', x * decay + burst * high, top, f, f, 'damped', True, number % 4 == 0)


def scenes():
    for kind, bank in [('bass', BASS), ('upper', UPPER)]:
        number = 0
        for split, notes in bank.items():
            for note in notes:
                yield from render(split, *note, number, kind)
                number += 1


def verify(items):
    assert len(items) == 122 and len(set(r['pcm_sha256'] for r in items)) == 122
    assert len({r['case'] for r in items}) == 122
    for pair in {r['pair'] for r in items}:
        rows = [r for r in items if r['pair'] == pair]
        assert len({r['split'] for r in rows}) == 1
        if pair.endswith(('_23', '_456')):
            assert len(rows) == 2 and rows[0]['scored_pcm_sha256'] == rows[1]['scored_pcm_sha256']
            assert rows[0]['guide'] == rows[1]['rival'] and rows[1]['guide'] == rows[0]['rival']
    split = [{r['root'] for r in items if r['split'] == name} for name in BASS]
    assert split[0].isdisjoint(split[1])
