"""Offline spectral evidence for the fixed Strong panel. No tuner changes."""
from pathlib import Path
from fractions import Fraction
from itertools import groupby
import argparse
import csv
import gzip
import hashlib
import math
import numpy as np
from scipy.signal import resample_poly
import soundfile as sf

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[3] if HERE.parents[1].name == "tests" else HERE.parents[1]
SR = 48000
N = 4096
FFT = 32768
W = np.hanning(N)
F = np.fft.rfftfreq(FFT, 1/SR)


def read(file):
    with file.open(encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


def write(path, rows):
    with path.open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def waveform(path, c):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == c['clip_sha256']
    x, rate = sf.read(path)
    assert rate == int(c['sr']) and x.ndim == 1
    o = int(c['onset_clip_sample'])
    q = Fraction(SR, rate)
    pad = (-o) % q.denominator
    y = resample_poly(np.pad(x, (pad, 0)), q.numerator, q.denominator, window=('kaiser', 8.6))
    i = (o+pad)*q.numerator//q.denominator
    return y[i:i+SR//2].astype('float32')


def measure(pcm, hz, bad, at):
    end = round(at*SR/1000)
    s = 2*np.abs(np.fft.rfft(W*pcm[end-N:end], FFT))/W.sum()
    peaks = np.flatnonzero((s[1:-1] > s[:-2]) & (s[1:-1] >= s[2:]))+1
    peaks = peaks[(F[peaks] >= 50) & (F[peaks] <= 4900)]
    peaks = peaks[np.argsort(-s[peaks])]
    def peak_at(v):
        if not v or v > 4900:
            return None
        p = peaks[np.abs(1200*np.log2(F[peaks]/v)) < 50]
        return p[0] if len(p) else None
    def rel(k):
        return round(20*math.log10(max(1e-10,s[k]/s[peaks[0]])),2) if k is not None else ''
    def freq(k):
        return round(F[k],2) if k is not None else ''
    root, wrong = peak_at(hz), peak_at(bad)
    def mode(k):
        return str(freq(k))+'@'+str(rel(k))
    return dict(end_ms=round(end*1000/SR,3), strongest_hz=freq(peaks[0]),
                strongest_dbfs=round(20*math.log10(max(1e-10,s[peaks[0]])),2),
                root_hz=freq(root), root_rel_db=rel(root), error_line_hz=freq(wrong),
                error_line_rel_db=rel(wrong), top_peaks_hz_at_db=' '.join(map(mode,peaks[:6])))


def longest(track):
    return max([len(list(g)) for key,g in groupby(track,lambda c:c not in '-+') if key]+[0])


def main(a):
    ref = a.dev/'validation/range'
    new = a.dev/'validation/v007/range'
    old, current = [{r['id']:r for r in read(d/'native/trials.csv') if r['mode']=='strong'} for d in (ref,new)]
    cat = {c['id']:c for c in read(new/'catalog.csv') if not c['review']}
    selected = {}
    for i,c in cat.items():
        instrument = c['instrument']
        if instrument in ['WaterGlass','Glockenspiel','Marimba','Harp'] or i=='orch_sviolinvib_055_p_c52d8e':
            selected[i] = 'instrument_panel'
        if (c['family'] in ('Piano','Pitched percussion') and int(c['midi']) >= 84
                and old[i]['stable']=='0' and current[i]['clean']=='1'):
            selected[i] = 'protect_clean_high_gain'
    frames = {i:[] for i in selected}
    with gzip.open(new/'native/frames.csv.gz','rt') as fh:
        for r in csv.DictReader(fh):
            i = r['case'].removeprefix('raw_')
            if i in frames and r['mode']=='strong':
                frames[i].append(r)
    summary, detail = [], []
    for i, tag in sorted(selected.items()):
        c,b,n = cat[i],old[i],current[i]
        ff = frames[i]
        assert ''.join(x['status'] for x in ff)==n['track']
        idx = next((k for k,x in enumerate(ff) if len(ff[k:k+3])==3 and all(y['status'] not in '-+' for y in ff[k:k+3])),None)
        t = float(ff[idx]['ms']) if idx is not None else None
        run = []
        if idx is not None:
            for x in ff[idx:]:
                if x['status'] in '-+':
                    break
                run.append(float(x['hz']))
        bad = float(np.median(run)) if run else None
        hz = float(n['aim_hz'])
        if c['instrument']=='WaterGlass' and longest(b['track'])<3 and longest(n['track'])>=3 and longest(''.join(y['status'] for y in ff if float(y['ms'])>=200))>=3:
            tag = 'glass_new_late_run'
        pcm = waveform(a.audio/c['clip'],c)
        if len(pcm)<round(SR*.48):
            raise RuntimeError('Insufficient real audio '+i)
        starts = [('attack',100),('early',190),('body',300),('decay',480)]
        if t is not None and t >= N*1000/SR:
            starts.append(('error_onset',t))
        sel = {k:measure(pcm,hz,bad,v) for k,v in starts}
        summary.append(dict(id=i,group=tag,instrument=c['instrument'],note=c['note'],aim_hz=round(hz,3),
            old_track=b['track'],new_track=n['track'],first_error_run_ms=t if t is not None else '',
            error_frames=len(run),median_error_hz=round(bad,2) if run else '',
            error_ratio=round(bad/hz,4) if run else '',
            **{k+'_root_db':v['root_rel_db'] for k,v in list(sel.items())[:4]},
            **{k+'_error_line_db':v['error_line_rel_db'] for k,v in list(sel.items())[:4]}))
        for k,d in sel.items():
            detail.append(dict(id=i,window=k,**d))
    a.out.mkdir(parents=True,exist_ok=True)
    write(a.out/'clips.csv',summary)
    write(a.out/'windows.csv',detail)
    print(len(summary),'Strong clips,',len(detail),'spectral windows')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dev',type=Path,default=BASE/'InstrumentTuner110_Dev')
    p.add_argument('--audio',type=Path,default=BASE/'InstrumentTuner110_RealAudio')
    p.add_argument('--out',type=Path,default=HERE)
    main(p.parse_args())
