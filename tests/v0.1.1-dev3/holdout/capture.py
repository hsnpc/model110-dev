"""Blinded recorded turns and within-source free-reed controls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.signal import firwin, resample_poly
import soundfile as sf

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
sys.path.insert(0, str(DEV/'tests/motion9/recorded'))
from run import source_reference

ROSTER_SHA = '622df036e4943f8e0a15427a7cdce112cb90f3191a56114cb4907626beaf73ca'
PROFILES = ('standard', 'prostrong', 'basic')
PATHS = ('dry', 'turn', 'vib', 'vibturn', 'beat', 'beatturn')
A4 = (390., 415., 432., 437.6, 440., 442., 463.3, 490.)
DETUNE = (-50.3, -49.7, -23.1, -8.7, 11.6, 34.5, 49.7, 50.3)
SIZES = (.5, 1., 3., 5., 10., 20., 40., 49.7, 50.3, 56., 20., 10.)
LEAD, START, STOP = .39, .105, .565
BREAKS = (START, .291, .318, STOP)
STEPS = (0., -.72, -.72, 1.)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    with path.open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def save(path, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def schedule(audio):
    roster = HERE/'roster.csv'
    assert sha(roster.read_bytes()) == ROSTER_SHA
    dig = {r['id']: r['sha256'] for r in read(audio/'sources.csv')}
    catalog = {r['id']: r for r in read(audio/'catalog.csv')}
    frozen, reeds = [], []
    for r in read(roster):
        z = catalog[r['id']]
        assert (r['family'], r['upstream_sha256']) == (z['family'], dig[z['id']])
        frozen.append(z)
    for name in sorted(catalog):
        if catalog[name]['family'] == 'Free reed':
            reeds.append(catalog[name])
    assert len(frozen) == len({dig[z['id']] for z in frozen}) == 43
    assert len({z['clip_sha256'] for z in frozen}) == 43
    assert len(reeds) == 61
    rows = []
    for panel, clips in [('frozen', frozen), ('reed', reeds)]:
        for i, z in enumerate(clips):
            assert not z['review'] and float(z['available_ms']) >= 1198
            for k in (range(2) if panel == 'frozen' else [i % 2]):
                j = (i if panel == 'frozen' else 71 + i)
                idx = (j if panel == 'frozen' else j // 2)
                sign = (-1 if (k + idx // 3) % 2 else 1)
                ref = A4[(j + (3*k if panel == 'frozen' else 0)) % 8]
                off = DETUNE[(5*j + 2*(j//8) + 3*idx//7 + k) % 8]
                amp = SIZES[(5*idx + idx//12) % len(SIZES)] * sign
                grid = ref * 2**((int(z['midi'])-69)/12 + off/1200)
                # Keep the widest spacing within 12 cents on either side.
                spread = min(12., 1200*np.log2(1+(2.3+.38*((idx+k)%6))/grid))
                rows.append(dict(key=len(rows), panel=panel, id=z['id'], family=z['family'],
                    upstream=dig[z['id']], clip_sha=z['clip_sha256'], instrument=z['instrument'],
                    midi=int(z['midi']), band=z['band'], ref=ref, off=off, grid=grid, amp=amp,
                    rate=(44100, 48000)[k], align=(5*j+3*k+j//4)%9,
                    vib_rate=(1.9, 2.27, 2.63, 3.1)[(idx+k)%4], phase=((7*j+5*k)%17)/17,
                    voices=2+(idx+k)%2, spread=spread))
    assert len(rows) == 147
    return rows, catalog


def render(row, z, audio):
    """Return the exact contribution of each imposed pitch curve and clock."""
    file = audio/z['clip']
    assert sha(file.read_bytes()) == row['clip_sha']
    x, sr = sf.read(file)
    assert sr == int(z['sr']) and x.ndim == 1
    rate = row['rate']
    speed = row['ref']/440 * np.exp2(row['off']/1200.)
    cutoff = .78 * min(1, rate/(sr*speed*1.08))
    x = np.convolve(x, firwin(193, cutoff, window=('kaiser', 8.6)), 'same')
    x *= min(1., .9/max(abs(x)))
    up = resample_poly(x, 8, 1, window=('kaiser', 8.6))
    spec_t, guide = source_reference(x, sr, z)

    def voice(move, delay=0.):
        ratio = np.exp2(move/1200.)
        clock = np.r_[0., np.cumsum(.5*(ratio[1:]+ratio[:-1]))]/rate - LEAD - delay
        u = 8*(int(z['onset_clip_sample']) + sr*speed*clock)
        i = u.astype(int)
        assert i.min() >= 1 and i.max()+2 < len(up)
        w = u-i
        a, b, c, d = up[i-1], up[i], up[i+1], up[i+2]
        y = b + .5*w*((c-a) + w*((2*a-5*b+4*c-d)+w*(-a+3*b-3*c+d)))
        return y, clock

    cases = {}
    for path in PATHS:
        t = np.arange(-round(LEAD*rate), round((1.03 if path == 'dry' else .96)*rate))/rate
        center = row['amp'] * np.interp(t, BREAKS, STEPS) if path.endswith('turn') else np.zeros_like(t)
        swing = np.zeros_like(t)
        if path.startswith('vib'):
            fade = .5-.5*np.cos(np.pi*np.clip((t-.100)/.085, 0., 1.))
            swing = 17*fade*np.sin(2*np.pi*(row['vib_rate']*t+row['phase']))
        move = center + swing
        pcm, clock = voice(move)
        lo = hi = 0.
        if path.startswith('beat'):
            # Differential speeds start at the attack. Stagger the second
            # and third voices by a fraction of a nominal cycle.
            direction = 1 if row['phase'] < .5 else -1
            diff = row['spread'] * direction
            second, _ = voice(move + diff*(t >= 0), (.1 + .7*row['phase'])/row['grid'])
            g2 = .94*np.exp(-.43*np.maximum(t, 0.))
            pcm = pcm + g2*second
            voices = [0., diff]
            if row['voices'] == 3:
                third, _ = voice(move-.69*diff*(t >= 0), (.83-.5*row['phase'])/row['grid'])
                pcm += .69*np.exp(-.89*np.maximum(t, 0.))*third
                voices.append(-.69*diff)
            pcm /= sum([1., .94, .69][:row['voices']])
            lo, hi = min(voices), max(voices)
        cases[path] = ((pcm * 10**(-42/20)).astype('<f4'), t, center, swing, clock, lo, hi)
    return cases, spec_t/speed, guide


def collect(row, z, args, exe):
    rate = row['rate']
    pad = round({48000: 1144, 44100: 1050}[rate]*row['align']/9)
    cases, spec_t, guide = render(row, z, args.audio)
    labels, jobs, items, arrays = [], [], [], {}
    with tempfile.TemporaryDirectory(dir=args.work) as folder:
        for path, (pcm, *_) in cases.items():
            blob = bytes(pad*4)+pcm.tobytes()
            file = Path(folder)/path
            file.write_bytes(blob)
            digest = sha(blob)
            for mode in PROFILES:
                jobs.append(f"{rate} {row['ref']} {mode} mic\t{file}\n")
                labels.append((mode, path, digest))
        raw = subprocess.check_output([exe], input=''.join(jobs).encode()).strip().split(b'\n\n')
    for (mode, path, digest), data in zip(labels, raw, strict=True):
        a = np.loadtxt(io.BytesIO(data), delimiter=',', skiprows=1)
        assert np.isfinite(a).all() and np.all(np.diff(a[:, 0]) > 0)
        t = (a[:, 0]-pad)/rate - LEAD
        y = np.full(len(t), np.nan)
        valid = a[:, 1] == 1
        y[valid] = 1200*np.log2(a[valid, 2]/row['grid'])
        pcm, tt, cen, vib, clock, lo, hi = cases[path]
        where = np.interp(t, tt, clock)
        where = np.where(abs(where-t) < 1e-8, t, where)
        src = np.interp(where, spec_t, guide, left=np.nan, right=np.nan)
        key = f"{row['key']}_{mode}_{path}"
        if path.endswith('turn'):
            base = {'turn': 'dry', 'beatturn': 'beat', 'vibturn': 'vib'}[path]
            dry = arrays[f"{row['key']}_{mode}_{base}"][1]
            # Leave one 256-sample gain block before the first changed input.
            before = t < START - 256/rate
            np.testing.assert_array_equal(y[before], dry[:len(t)][before])
        arrays[key] = np.stack([t, y, a[:, 3], np.interp(t, tt, cen), np.interp(t, tt, vib),
                                where, src, a[:, 5], np.full_like(t, lo), np.full_like(t, hi)])
        items.append(dict(key=row['key'], mode=mode, path=path, pad=pad, pcm_sha=digest,
                          frames=len(t), raw_sha=sha(data)))
    return items, arrays


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for option in ('app', 'audio', 'core', 'work'):
        p.add_argument('--'+option, required=True, type=Path)
    p.add_argument('--jobs', default=2, type=int)
    args = p.parse_args()
    args.work.mkdir(exist_ok=True, parents=True)
    exe = args.work/'player'
    player = DEV/'tests/v0.1.1-dev2/reversals/jobs.cpp'
    subprocess.run(['g++', '-std=c++17', '-O3', '-Wall', '-Wextra', '-Werror',
                    '-I'+str(args.app/'app/src/main/cpp'), player, args.core,
                    '-pthread', '-o', exe], check=True)
    plan, catalog = schedule(args.audio)
    save(args.work/'plan.csv', plan)
    save(args.work/'build.csv', [dict(core=sha(args.core.read_bytes()), player=sha(exe.read_bytes()),
                                  roster=ROSTER_SHA, generator=sha(HERE.joinpath('capture.py').read_bytes()))])
    items, arrays = [], {}
    with ThreadPoolExecutor(args.jobs) as pool:
        def one(row):
            return collect(row, catalog[row['id']], args, exe)
        for i, (rows, block) in enumerate(pool.map(one, plan), 1):
            items.extend(rows)
            arrays.update(block)
            if i % 10 == 0 or i == len(plan):
                print(i, len(plan), len(items), flush=True)
    assert len(items) == len(arrays) == 2646
    save(args.work/'streams.csv', items)
    np.savez_compressed(args.work/'traces.npz', **arrays)


if __name__ == '__main__':
    main()
