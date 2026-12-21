"""Counterbalanced pitch travel through amplitude minima on held-out recordings."""
import argparse
import csv
import gzip
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.signal import firwin, resample_poly
import soundfile as sf

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
M = DEV / "tests/motion9"
sys.path.insert(0, str(M / "recorded"))
import run as rec

MODES = ("standard", "prostrong", "basic")
RATES = (48000, 44100)
REFS = (390, 415, 432, 442, 466, 490)
OFFSETS = (-37.7, 19.2, 49.7, -49.3, 36.5, -25.1)
N = len(REFS)
LEAD = .4
END = .99
VALLEY = .4


def driver(app, lib, folder):
    text = (M / "synthetic/probe.cpp").read_text()
    text = text.replace('mode!="strong"', 'mode!="basic" && mode!="prostrong"')
    text = text.replace('mode=="strong"', 'mode!="standard"')
    text = text.replace('strong?-68.0', 'mode=="basic"?-68.0')
    assert text.count('basic') == 2 and text.count('prostrong') == 1
    src = folder / 'composite.cpp'
    dst = folder / 'probe'
    src.write_text(text)
    subprocess.run([os.getenv("CXX", "g++"), "-std=c++17", "-O3", "-Wall", "-Wextra",
                    "-Werror", "-I"+str(app/'app/src/main/cpp'), src, lib,
                    "-pthread", "-o", dst], check=True)
    return dst


def choose(audio):
    old = {r['id'] for r in rec.read(M / 'recorded/manifest.csv')}
    rows = [r for r in rec.read(audio / 'catalog.csv') if r['id'] not in old and
            not r['review'] and float(r['available_ms']) >= 1190 and int(r['midi']) <= 107]
    selected = []
    for fi, family in enumerate(sorted({r['family'] for r in rows})):
        group = [r for r in rows if r['family'] == family]
        used = []
        for j in range(N):
            def rank(r):
                return (sum(a['band'] == r['band'] for a in used),
                        sum(a['instrument'] == r['instrument'] for a in used),
                        sha256(('composite16.' + r['id']).encode()).hexdigest())
            x = min(group, key=rank)
            group.remove(x)
            used.append(x)
            selected.append((x, REFS[(fi + j) % N], OFFSETS[j], RATES[(fi//2+j)%2],
                             1 if (fi+j//2)%2 else -1))
    assert len(selected) == 48
    return selected


def render_source(audio, row, off, ref, sr):
    path = audio / row['clip']
    assert rec.digest(path) == row['clip_sha256']
    x, rate = sf.read(path)
    assert rate == int(row['sr']) and x.ndim == 1
    # Same anti-aliasing guard on all six related inputs. Common gain.
    x = np.convolve(x, firwin(193, .76*min(1.,sr/rate), window=('kaiser', 8.6)), 'same')
    x *= min(1., .9 / np.max(abs(x)))
    up = resample_poly(x, 16, 1, window=('kaiser', 8.6))
    onset = int(row['onset_clip_sample'])
    speed = ref/440 * 2**(off/1200)
    nominal = ref * 2**((int(row['midi'])-69)/12 + off/1200)
    t = np.arange(-round(sr*LEAD), round(sr*END)) / sr
    valley = (1-.96*np.cos(2*np.pi*2.5*(t-VALLEY))) / 1.96

    def render(c, am=True):
        f = np.exp2(c/1200)
        mapped = np.r_[0., np.cumsum(.5*(f[:-1]+f[1:]))] / sr - LEAD
        u = 16*(onset + mapped*speed*rate)
        i = np.floor(u).astype(int)
        assert i[0] >= 1 and i[-1]+2 < len(up)
        w = u-i
        a,b,d,e = up[i-1],up[i],up[i+1],up[i+2]
        y = b+.5*w*((d-a)+w*((2*a-5*b+4*d-e)+w*(-a+3*b-3*d+e)))
        if am:
            # Keep the attack intact, ramp into a trough 400 ms after onset.
            y *= np.where(t >= .2, valley, 1)
        assert np.max(np.abs(y)) < 1.
        return y.astype('<f4'), mapped
    return nominal, t, valley, render


def traces(exe, pcm, sr, ref):
    payload = pcm.tobytes()
    for mode in MODES:
        data = subprocess.check_output([exe, str(sr), str(ref), mode, 'mic'], input=payload)
        a = np.loadtxt(io.BytesIO(data), delimiter=',')
        assert a.shape[1] == 30 and np.isfinite(a).all()
        yield mode, sha256(payload).hexdigest(), sha256(data).hexdigest(), a


def num(v):
    return round(float(v),6) if np.isfinite(v) else ''


def near_at(t, c, mapped):
    pos = np.where(np.abs(mapped-t)<1e-9, t, mapped)
    return rec.interpolate(t, c, pos)


def score(t, warped, base, dry, c, valley, ref_c, first, end, amp):
    post = t >= first
    ok = np.isfinite(warped)
    near = ok & (abs(warped - ref_c - c) <= 50)
    paired = near & (abs(base-ref_c) <= 50)
    delta = warped - base
    cross_mask = paired & post & (delta * np.sign(amp) >= abs(amp)*.5)
    cross = rec.first3(cross_mask) if amp else None
    settled = post & (t >= end+.1) & paired & (abs(delta - c) <= min(1,abs(amp)*.25))
    stop = rec.first3(settled) if amp else None
    v = (t>=.3) & (valley<=.20)
    dry_pair = near & (abs(dry-ref_c) <= 50)
    aberr = abs(warped - dry - c)
    return dict(post_frames=sum(post), blank=sum(post & ~ok), off=sum(post & ok & ~near),
                octave=sum(post & ok & (abs(abs(warped-ref_c-c)-1200)<=60)),
                valid_pairs=sum(post & paired),
                cross_ms=num(1000*(t[cross]-(first+end)/2)) if cross is not None else '',
                settle_ms=num(1000*(t[stop+2]-end)) if stop is not None else '',
                valley_frames=sum(v), valley_paired=sum(v & dry_pair),
                valley_blank=sum(v & ~ok), valley_off=sum(v & ok & ~near),
                valley_over5_vs_dry=sum(v & dry_pair & (aberr>5)),
                valley_peak_vs_dry=num(np.max(aberr[v & dry_pair], initial=0)) if any(v & dry_pair) else '')


def run(args, exe):
    rows = []
    with gzip.open(args.out/'hops.csv.gz','wt',newline='') as file:
        sink = csv.writer(file)
        sink.writerow('id profile path ts_cue_s guide_c dry_c fixed_c measured_c am'.split())
        for i,(row,ref,off,sr,direction) in enumerate(choose(args.audio)):
            nominal, clock, am, synth = render_source(args.audio,row,off,ref,sr)
            control = {}
            for name,start,stop,amp in [('dry', .3,.3,0), ('fixed',.3,.3,0),
                    ('trough', .4,.6,3*direction), ('fast',.36,.44,18*direction),
                    ('slow',.22,.78,12*direction), ('late',.68,.80,5*direction)]:
                c = np.interp(clock,[start,stop],[0,amp])
                pcm, mapped = synth(c, name != 'dry')
                for mode, digest, stream, a in traces(exe,pcm,sr,ref):
                    t = a[:,0]/sr-LEAD
                    measured = rec.as_cents(a,nominal)
                    if name in ('dry','fixed'):
                        control[name,mode] = a
                    else:
                        before = t < start
                        np.testing.assert_array_equal(a[before],control['fixed',mode][before])
                    at = np.interp(t, clock, mapped)
                    expected = np.interp(t, clock, c)
                    v = np.interp(t, clock, am)
                    dry = near_at(t,rec.as_cents(control['dry',mode],nominal),at)
                    base = near_at(t,rec.as_cents(control.get(('fixed',mode),a),nominal),at)
                    metrics = score(t,measured,base,dry,expected,v,float(row['ref_delta_c']),start,stop,amp)
                    rows.append(dict(id=row['id'],family=row['family'],band=row['band'],instrument=row['instrument'],
                        mode=mode,reference=ref,off_c=off,sr=sr,path=name,change_c=amp,
                        pcm_sha256=digest,stream_sha256=stream,**metrics))
                    for k in np.flatnonzero(t>=.2):
                        sink.writerow([row['id'],mode,name,*map(num,(t[k],expected[k],dry[k],base[k],
                                                                     measured[k],v[k] if name!='dry' else 1))])
            if i%8==7:
                print(i+1, 'sources', flush=True)
    assert len(rows) == 864
    rec.csv_write(args.out/'trials.csv',rows)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('app','core','audio','out'):
        p.add_argument('--'+k, type=Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        exe = driver(args.app, args.core, Path(tmp))
        run(args,exe)
        identity = dict(core=rec.digest(args.core),probe=rec.digest(exe),source=rec.digest(Path(__file__)),
                        motion9=rec.digest(Path(rec.__file__)),numpy=np.__version__)
        (args.out/'identity.json').write_text(json.dumps(identity,indent=2)+'\n')
