#!/usr/bin/env python3
"""Prepare reproducible mono excerpts and independent spectral diagnostics."""
import argparse
import csv
import hashlib
import math
import re
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def note(m):
    return 'C C# D D# E F F# G G# A A# B'.split()[m % 12] + str(m // 12 - 1)


def write(p, rows):
    with p.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def onset(x, sr, f0):
    # For cropping only. The engine always receives unfiltered audio.
    lo = max(15, f0 * .66)
    hi = min(sr * .45, max(f0 * 1.42, min(2200., f0 * 14.)))
    y = signal.sosfilt(signal.butter(3, [lo, hi], 'bandpass', fs=sr, output='sos'), x)
    n = int(round(.005 * sr))
    p = np.mean(y[:len(y)//n*n].reshape(-1, n)**2, axis=1)
    if p.max() < 1e-14:
        raise ValueError("No usable onset")
    above = p > p.max() * .00631  # about -22 dB
    ok = signal.convolve(above.astype(int), np.ones(4, int), 'valid') >= 3
    hit = np.flatnonzero(above[:len(ok)] & ok)
    return int((hit[0] if len(hit) else p.argmax()) * n)


def spectral(x, sr, f0):
    """Independent, label-guided check. Never feeds the tuner."""
    # Use the strongest partial for each of up to 12 orders. Reject peaks
    # near the search edges when interpreting the result, not in the engine.
    top = f0 >= 1000.
    dur = .24 if top else (.40 if f0 >= 170. else .70)
    x = x[:round(sr*dur)]
    n = 2**math.ceil(math.log2(sr*2))
    p = np.abs(np.fft.rfft(np.hanning(len(x))*x, n))
    hz = np.arange(len(p))*sr/n
    peak = float(p[hz >= 20].max())
    def band(lo, hi):
        a = max(1, int(math.ceil(n*lo/sr)))
        b = min(len(p)-1, int(math.floor(n*hi/sr)))
        return p[a:b+1], a
    def line(lo, hi):
        l, a = band(lo, hi)
        k = a + int(l.argmax())
        return hz[k], float(p[k])
    f, v = line(.87*f0,1.15*f0)
    flank,_ = band(.7*f0,1.35*f0)
    dom,_ = line(max(20., .55*f0), min(.45*sr, max(4*f0, 1800)))
    cents = np.arange(-200.,201.,1.)
    fs = f0 * np.exp2(cents/1200.)
    score = np.zeros_like(fs)
    for k in range(1, min(12, int(.42*sr/f0))+1):
        # Weighted amplitude comb. Low orders help inharmonic bass.
        score += np.sqrt(np.interp(fs*k, hz, p)/max(1e-12,peak)) / math.sqrt(k)
    delta = float(cents[score.argmax()])
    if top:
        delta = 1200*math.log2(f/f0)
    prominence = 20*math.log10(max(v,1e-12)/max(1e-12,np.median(flank)))
    strength = 20*math.log10(max(v,1e-12)/max(peak,1e-12))
    return dict(ref_delta_c=round(delta,2),line_hz=round(f,3),dominant_hz=round(dom,3),
                line_db_relative=round(strength,2),prominence_db=round(prominence,2))


def convert(row, folder, out):
    key = row['id']
    if not re.fullmatch('[a-zA-Z0-9_.-]+',key):
        raise ValueError(key)
    p = (folder/row['path']).resolve()
    if sha(p) != row['sha256']:
        raise ValueError('Original digest mismatch '+str(p))
    m = int(row['midi'])
    f0 = 440*2**((m-69)/12)
    with sf.SoundFile(p) as f:
        sr = f.samplerate
        start = round(float(row['start_s'] or 0)*sr)
        end = round(float(row['end_s'])*sr) if row['end_s'] else len(f)
        f.seek(start)
        x = f.read(end-start, dtype='float64', always_2d=True)[:,int(row['channel'])]
    if len(x)<.2*sr or not np.isfinite(x).all():
        raise ValueError('Invalid audio '+key)
    idx = onset(x, sr, f0)
    if len(x)-idx < .2*sr:
        raise ValueError('Check onset '+key)
    q = spectral(x[idx:],sr,f0)
    before = round(.5*sr)
    clip = x[max(0, idx-before):idx+round(1.2*sr)]
    lead = min(before,idx)
    clip = np.pad(clip,(before-lead,0))
    name = 'clips/'+key+'.flac'
    dest = out/name
    sf.write(dest,clip,sr,subtype='PCM_24')
    decoded,rate = sf.read(dest)
    if rate!=sr or np.max(abs(decoded-clip))>1.3e-7:
        raise ValueError('Lossy conversion: '+key)
    hit=decoded[before:before+round(.5*sr)]
    peak=20*np.log10(max(abs(hit)))
    rms=10*np.log10(np.mean(hit**2))
    return dict(id=key,source=row['source'],instrument=row['instrument'],midi=m,note=note(m),
                dynamic=row['dynamic'],clip=name,clip_sha256=sha(dest),sr=sr,
                onset_input_sample=idx+start,lead_original_ms=round(1000*lead/sr,3),
                onset_clip_sample=before,available_ms=round(1000*(len(clip)-before)/sr,2),
                peak_db=round(peak,2),rms_db=round(rms,2),**q)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('manifests',type=Path,nargs='+')
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    (args.out/'clips').mkdir(exist_ok=True,parents=True)
    rows,raw=[],[]
    seen=set()
    for path in args.manifests:
        with path.open(encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                if row['id'] in seen:
                    raise ValueError('Duplicate id '+row['id'])
                seen.add(row['id'])
                rows.append(convert(row,path.parent,args.out))
                raw.append(row)
    write(args.out/'clips.csv',rows)
    write(args.out/'sources.csv',raw)
    print('Prepared',len(rows),'clips')
if __name__=='__main__':
    main()
