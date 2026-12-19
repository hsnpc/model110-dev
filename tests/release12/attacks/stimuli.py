"""Independent MONO transitions. Offline fixture generation only."""
import csv
import hashlib
import math
from fractions import Fraction
from functools import lru_cache

import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

from reference import motion


SPLITS = ('development', 'holdout')
# Each row is one matched instrument category. Separate bank instruments by split.
BANKS = (
    ('tines', 'Mbira', 'Kalimba', 72),
    ('bars', 'VibraphoneSustain', 'Marimba', 64),
    ('plucked', 'Harp', 'ClassicalGuitar', 65),
    ('plucked', 'ElectricGuitar', 'ViolinPizz', 57),
    ('piano', 'FeltUpright', 'KawaiUpright', 80),
    ('wind', 'Flute', 'Clarinet', 74),
    ('bowed', 'ViolinArco', 'ViolaArco', 69),
    ('bars', 'Xylophone', 'Glockenspiel', 90),
)
LEADS = (150, 225, 295, 357, 451, 530, 740, 1200)
LEVELS = (-9, -6, -3, 0, 3, 6, 9, 12)
CENTS = (-32, -17, 5, 14, 29, -4, 22, -26)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_index(audio):
    def read(name):
        with (audio / name).open() as f:
            return {row['id']: row for row in csv.DictReader(f)}
    sources = read('sources.csv')
    banks = {}
    for row in read('catalog.csv').values():
        if row['review'] or float(row['available_ms']) < 900:
            continue
        shift = float(row['ref_delta_c'])
        measured = float(row['line_hz'])
        key = int(row['midi'])
        expected = 440 * 2 ** ((key - 69 + shift / 100) / 12)
        if (abs(shift) >= 38 or float(row['line_db_relative']) <= -19 or
                measured <= 0 or abs(1200 * math.log2(measured / expected)) >= 17):
            continue
        row['origin'] = sources[row['id']]['sha256']
        banks.setdefault(row['instrument'], []).append(row)
    return banks


@lru_cache(maxsize=140)
def load(path, sha):
    assert digest(path.read_bytes()) == sha
    pcm, sr = sf.read(path)
    assert pcm.ndim == 1
    return pcm, sr


def start(split, index, kind, family, lead_ms, level_db, ref, sr):
    seed = 120000 + index + 1000 * split
    rng = np.random.default_rng(seed)
    first = round(sr * (0.071 + rng.uniform(0, .033)))
    onset = first + round(sr * lead_ms / 1000)
    row = dict(case=f'{SPLITS[split][0]}{index:03}', split=SPLITS[split], seed=seed,
               kind=kind, family=family, lead_ms=lead_ms, level_db=level_db,
               a4=ref, sr=sr, first=first, onset=onset)
    return row, rng, np.arange(onset + round(.56 * sr))


def finish(row, y, prior, guide, upper=0, lower=0):
    y = y * min(1., .68 / max(abs(y.min()), abs(y.max())))
    y = y.astype('<f4')
    row.update(prior=prior, guide=guide, upper=upper, lower=lower, pcm_sha256=digest(y.tobytes()))
    return row, y


def settings(i, split):
    return (440, 390, 440, 490, 435, 440, 465, 440)[(i + 3 * split) % 8], (44100, 48000)[(i // 2 + split) % 2]


def recorded(audio, banks, split, supplement=False):
    # Each transition uses different source performances or the same note replayed.
    ids = [*range(64, 72), 1, 8, 16, 32, 40, 41] if supplement else range(72)
    for trial, i in enumerate(ids):
        family, a, b, key = BANKS[i // 8 if i < 64 else 2]
        bank = (a, b)[split]
        j = i % 8
        step = (1, -2, 2, -1, 12, (7, -5, -12, 5)[i // 8 % 4], -2, 0)[j]
        # Cycle accompaniment separately from the interval to avoid a level confound.
        lead = LEADS[(3 * j + i // 8 + split) % 6]
        level = LEVELS[(5 * j + 3 * (i // 8) + split) % 8]
        ref, sr = settings(i + i // 8, split)
        kind = ('real_repeat' if step == 0 else 'real_return' if j == 6 else
                'real_octave' if abs(step) == 12 else 'real_other' if abs(step) > 2 else 'real_step')
        goal = key + step
        if i >= 64:
            kind, family, goal = 'real_bass', 'bass', (28, 30, 31, 33, 35, 36, 38, 40)[j]
        if supplement:
            kind = 'filtered_bass' if i >= 64 else 'long_lead'
            if kind == 'long_lead':
                lead = (760, 865, 950, 1020, 1120, 1200)[trial - 8]
                ref = 390
        row, rng, n = start(split, i, kind, family, lead, level, ref, sr)
        if supplement:
            row['case'] = f'{SPLITS[split][0]}{160 + trial:03}'
            if kind == 'filtered_bass':
                row['paired_with'] = f'{SPLITS[split][0]}{i:03}'
        row.update(bank=bank, interval=goal - key)
        y = rng.normal(0, .000008, len(n))
        cents = CENTS[(i // 8 + 3 * j) % 8]
        targets = [(bank, key, cents, row['first'], 0)]
        if kind == 'real_return':
            early = round(sr * .242)
            row['onset'] += early
            n = np.arange(len(n) + early)
            y = rng.normal(0, .000008, len(n))
            targets = [(bank, goal, cents, row['first'], -3), (bank, key, cents, row['first'] + early, 0)]
        arriving = ('ElectricBass', 'DoubleBassPizz')[split] if i >= 64 else bank
        targets.append((arriving, goal, cents if kind in ('real_return', 'real_repeat')
                         else CENTS[(i // 8 + 3 * j + 1) % 8], row['onset'], level))
        row['arrival_bank'] = arriving
        guides = []
        for k, (inst, midi, detune, place, db) in enumerate(targets):
            # Resample the nearest screened acoustic note. Keep the actual line as guide.
            select = midi + (3 if kind == 'long_lead' and k == 0 else 0)
            source = min(banks[inst], key=lambda x: (abs(select - int(x['midi'])), x['id']))
            path = audio / source['clip']
            raw, fs = load(path, source['clip_sha256'])
            desired = ref * 2 ** ((midi - 69 + detune / 100) / 12)
            factor = Fraction(sr / fs * float(source['line_hz']) / desired).limit_denominator(512)
            # Limit input to the intended note. Suppress a possible splice at its end.
            first = int(source['onset_clip_sample'])
            note = resample_poly(raw[first:], factor.numerator, factor.denominator)
            assert len(note) > .16 * sr
            note[:round(.0004 * sr)] *= np.linspace(0, 1, round(.0004 * sr))
            note[-round(.025 * sr):] *= np.linspace(1, 0, round(.025 * sr))
            note /= np.sqrt(np.mean(np.square(note[:round(.14 * sr)])))
            decay = (.24, .47, .89, 1.44)[(i + split + i // 8) % 4] if k < len(targets) - 1 else 2.4
            if kind == 'long_lead' and k == 0:
                decay = 2.2
                assert len(note) / sr > lead / 1000 + .1
            note *= .026 * 10 ** (db / 20) * np.exp(-np.arange(len(note)) / (sr * decay))
            if kind == 'filtered_bass' and k == 1:
                guide = float(source['line_hz']) * sr / (fs * float(factor))
                sos = butter(10, 1.51 * guide, fs=sr, btype='highpass', output='sos')
                filtered = sosfilt(sos, note)
                # Measure narrowband attenuation well after filter startup.
                idx = np.arange(round(.13 * sr), round(.49 * sr))
                window = np.hanning(len(idx)) * np.exp(2j * np.pi * idx * guide / sr)
                for h in (1, 2):
                    w = window * np.exp(2j * np.pi * idx * (h - 1) * guide / sr)
                    row[f'change_{h}f_db'] = 20 * math.log10(abs(w @ filtered[idx]) / abs(w @ note[idx]))
                note = filtered
            if kind == 'long_lead' and k == 0:
                a = row['onset'] - place
                idx = note[a:a + round(.08 * sr)]
                row['tail_rms_db'] = 20 * math.log10(max(1e-12, np.sqrt(np.mean(idx ** 2))))
            count = min(len(note), len(y) - place)
            y[place:place + count] += note[:count]
            guides.append(float(source['line_hz']) * sr / (fs * float(factor)))
            row[f'source{k}'] = source['id']
            row[f'sha{k}'] = source['origin']
            row[f'pitch{k}'] = guides[-1]
            row[f'decay{k}'] = decay
        yield finish(row, y, guides[-2], guides[-1])


def synthetic(split):
    for i in range(88):
        j = i % 8
        if i < 16:
            kind = 'sparse'
        elif i < 48:
            kind = ('octave', 'octave_swell', 'bright_low', 'high_strike')[(i - 16) // 8]
        elif i < 60:
            kind = ('false_bass', 'bass', 'missing_1f', 'late_bass')[(i - 48) // 3]
            j = (i - 48) % 3
        else:
            kind = ('ring', 'beat', 'trough', 'bend', 'vibrato', 'repluck', 'swell')[(i - 60) // 4]
            j = (i - 60) % 4
        ref, sr = settings(j + split, split)
        lead = LEADS[(j * 3 + split + 3 * (i // 8 if i < 16 else 0)) % 8]
        level = LEVELS[(j * 5 + split + 2 * (i // 8 if i < 16 else 0)) % 8]
        if 16 <= i < 48:
            level = (-4, -1, 1, 4, 6, 8, 10, 12)[(j + 3 * split) % 8]
        if i >= 48:
            lead = (586, 744, 1200, 403)[j]
            level = (0, 6, 3, -3)[j]
        # Same phase, onset and noise for sibling cases, different seeds between splits.
        group = i if i < 16 else 16 + j if i < 32 else 32 + j if i < 48 else 48 + j if i < 60 else 60 + j
        row, rng, n = start(split, group + 72, kind, 'synthetic', lead, level, ref, sr)
        row['case'] = f'{SPLITS[split][0]}{i + 72:03}'
        u = (n - row['onset']) / sr
        t = (n - row['first']) / sr
        gain = 10 ** (level / 20)
        phase = rng.uniform(-np.pi, np.pi, 30)
        y = rng.normal(0, 1.2e-5, len(n))

        def env(x, tau):
            a = np.maximum(x, 0.)
            return (1 - np.exp(-a * 455)) * np.exp(-a / tau)

        def line(hz, which):
            return np.sin(2 * np.pi * hz * t + phase[which])

        upper = lower = 0.
        f = (196.3, 261.1, 332.3, 445.4, 522.4, 571.9, 696.2, 879.1)[j] * (1.012 if split else 1)
        g = f
        if kind == 'sparse':
            g = (302.3, 389.2, 521.8, 697.9, 878.4, 881.8, 1143.7, 1146.3)[j] * (1.0008 if split else 1)
            delta = (2, -2, 1, -1, 2, -5, 7, 1)[j] * (1 if i < 8 else -1)
            f = g / 2 ** ((100 * delta + CENTS[j] * .53) / 1200)
            weak = (.0, .012, .03, .071)[j % 4]
            y += .059 * env(t, .94) * (line(f, 0) + .054 * line(f * 2, 1))
            y += .059 * gain * env(u, .59) * (line(g, 2) + weak * line(g * 2, 3) + .4 * weak * line(g * 3, 4))
        elif kind in ('octave', 'octave_swell'):
            upper = 2 * f
            y += .063 * env(t, 1.14) * (line(f, 0) + .22 * line(upper, 1) + .112 * line(3 * f, 2))
            y += .063 * gain * env(u, .47) * line(upper, 1)
            if kind == 'octave':
                g = upper
                y += .063 * gain * env(u, .46) * (.31 * line(2 * g, 4) + .16 * line(3 * g, 5))
        elif kind in ('bright_low', 'high_strike'):
            base = (236.2, 273.1, 317.4, 252.2, 395.4, 453.1, 296.1, 221.3)[j] * (1.028 if split else 1)
            f = base * 2 ** ((2, -2, 1, -1)[j % 4] / 12)
            ratio = (4.013, 4.37, 5.78, 6.28, 6.72, 7.56, 8.29, 9.33)[j] + .13 * split
            upper = base * ratio
            y += .064 * env(t, .89) * (line(f, 0) + .081 * line(2 * f, 1))
            # An unpitched brief contact click is common to the two alternatives.
            y += rng.standard_normal(len(y)) * .008 * env(u, .006)
            y += .058 * gain * env(u, (.074, .13, .18, .26)[j % 4]) * line(upper, 2)
            if kind == 'bright_low':
                g = base
                y += .053 * gain * env(u, .58) * (line(g, 3) + .017 * line(g * 2, 4))
            else:
                g = upper
                y += .058 * gain * env(u, .19) * (.23 * line(upper * 2, 5) + .083 * line(upper * 3, 6))
        elif i < 60:
            tones = ((260., 302., 390.), (329., 493.), (390., 522.))[j]
            scale = 1 if not split else 1.033
            f, g = tones[-2] * scale, tones[-1] * scale
            lower = (43.32, 164.51, 130.35)[j] * scale
            for k, freq in enumerate(tones[:-1]):
                z = t - k * .256
                y += .054 * env(z, 1.45) * (line(freq * scale, k) + .067 * line(2 * freq * scale, k + 4))
            if kind == 'false_bass':
                y += .054 * gain * env(u, .71) * line(g, 3)
            else:
                g = lower
                for h, amp in enumerate((.91, .79, .61, .48, .37, .38, .23, .18, .21, .15), 1):
                    if h == 1 and kind == 'missing_1f':
                        continue
                    delay = ((h % 4) * .018 if h > 1 else .082) if kind == 'late_bass' else 0.
                    y += .037 * gain * env(u - delay, .68) * amp * line(g * h, h + 10)
        else:
            row['sweep_cents'] = (-43, 38, 71, -68)[j] if kind == 'bend' else 0
            pitch = f * 2 ** (motion(row, u) / 1200)
            angle = 2 * np.pi * np.cumsum(np.broadcast_to(pitch, u.shape)) / sr
            body = sum(amp * np.sin(h * angle + phase[h]) for h, amp in enumerate((1., .42, .26, .18, .11), 1))
            envelope = .054 * env(t, 1.57)
            if kind == 'beat':
                # Two physically stationary close fundamentals. Keep one nominal guide.
                gap = (1.65, 2.32, 3.09, 4.23)[j]
                body += .947 * sum(amp * np.sin(h * (angle + 2 * np.pi * gap * u) + phase[h])
                                   for h, amp in enumerate((1., .42, .26, .18, .11), 1))
            if kind == 'trough':
                envelope *= .035 + .965 * np.sin(np.pi * (1.3 + .59 * j) * u) ** 2
            y += body * envelope
            if kind == 'repluck':
                y += .054 * gain * env(u, .81) * (line(f, 8) + .29 * line(f * 2, 9) + .15 * line(f * 3, 10))
            if kind == 'swell':
                h = j + 3
                upper = f * h
                y += .059 * gain * env(u, .37) * np.sin(h * angle + (phase[h] if h <= 5 else phase[6]))
        yield finish(row, y, f, g, upper, lower)
