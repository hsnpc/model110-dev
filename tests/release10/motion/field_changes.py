#!/usr/bin/env python3
"""Review every changed MONO event using independent, local spectral peaks.

A peak is evidence of energy in the encoded recording. It is not a note
label or a ground truth estimate of either the instrument or the microphone.
"""
import argparse
import csv
import hashlib
from pathlib import Path
import numpy as np
from scipy.signal import find_peaks

OLD = Path(__file__).resolve().parents[3]/'validation/v009/field'


def peaks(x, sample):
    rate, size, radius = 48000, 65536, 3360
    block = x[max(0,sample-radius):sample+radius]
    amplitude = abs(np.fft.rfft(block*np.hanning(len(block)), size))
    db = 20*np.log10(1e-12+4*amplitude/len(block))
    ids = find_peaks(db, prominence=4, distance=9*size/rate)[0]
    ids = ids[(ids >= 30*size/rate) & (ids < 5400*size/rate)]
    return ' '.join('%.1f' % (p*rate/size) for p in ids[np.argsort(-db[ids])[:12]])


def review(args):
    columns = ['clip','mode','start_s','end_s','changed_frames','baseline_median_hz',
               'candidate_median_hz','candidate_before_hz','candidate_after_hz',
               'time_of_center_spectrum','earlier_peaks_hz','center_peaks_hz']
    with args.out.open('w', newline='') as f, (OLD/'manifest.csv').open() as source:
        w = csv.writer(f)
        w.writerow(columns)
        for r in csv.DictReader(source):
            clip, offset = r['clip'], float(r['audio_start_s'])
            pcm = args.pcm/(clip+'.f32')
            with pcm.open('rb') as waveform:
                if hashlib.file_digest(waveform,'sha256').hexdigest() != r['pcm_sha256']:
                    raise ValueError('PCM mismatch '+clip)
            signal = np.memmap(pcm, mode='r', dtype='<f4')
            for mode in ('standard','strong'):
                filename = f'{clip}-{mode}.csv'
                a,b = (np.loadtxt(root/filename, delimiter=',', skiprows=1)
                       for root in (OLD/'replay/009', args.candidate))
                np.testing.assert_array_equal(a[:,0],b[:,0])
                changed = np.flatnonzero(np.any(a != b, axis=1))
                if not len(changed):
                    continue
                t = np.round(offset+a[:,0]/48000, 5)
                baseline, candidate = (np.where(x[:,1]>0, x[:,2], 0.0) for x in [a,b])
                for indices in np.split(changed, np.flatnonzero(np.diff(changed)>1)+1):
                    i, j, k = indices[0], indices[len(indices)//2], indices[-1]
                    center = int(a[j,0])
                    w.writerow([clip,mode,t[i],t[k],len(indices),
                                round(np.median(baseline[indices]),4), round(np.median(candidate[indices]),4),
                                round(candidate[i-1],4) if i else '',
                                round(candidate[k+1],4) if k+1 < len(t) else '',
                                t[j],peaks(signal, max(center-4000,0)),peaks(signal,center)])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('pcm','candidate','out'):
        p.add_argument('--'+name, type=Path, required=True)
    review(p.parse_args())
