"""Export novelty cues for manual review of two string recordings."""
import csv
import sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
from scipy.fft import rfft


def onset_candidates(x):
    # 5 ms blocks. Combine broadband and high-frequency energy changes.
    widths = x[:len(x) // 240 * 240].reshape(-1, 240)
    energy = np.std(widths, axis=1)
    bright = np.std(np.diff(widths, n=2), axis=1)
    score = np.log10(energy+1e-6) + 0.4*np.log10(bright+1e-6)
    smooth = np.convolve(score, np.ones(4)/4, 'same')
    change = smooth[10:] - smooth[:-10]
    for i in find_peaks(change, height=.47, distance=42)[0]:
        j = i + np.argmax(smooth[i:i+10] > smooth[i]+.32)
        yield j*.005, 'broadband', float(change[i])

    # Spectral flux reveals attacks hidden by a steady ringing string.
    frames = np.lib.stride_tricks.sliding_window_view(x, 1200)[::240]
    win = np.hanning(1200).astype('f')
    mag = np.concatenate([np.abs(rfft(batch*win, axis=1))[:, :325]
                          for batch in np.array_split(frames, 60)], axis=0)
    logmag = np.log1p(mag/.025)
    flux = gaussian_filter1d(np.mean(np.maximum(logmag[5:]-logmag[:-5], 0), axis=1), 1.1)
    for i in find_peaks(flux, distance=35, height=.22)[0]:
        yield i*.005+.033, 'spectral', float(flux[i])


def main(root):
    with open('candidates.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow(('clip','cue_time_s','type','arbitrary_strength'))
        for n in ('41', '84'):
            x = np.fromfile(root/(n+'.f32'), '<f')
            for t,method,score in sorted(onset_candidates(x)):
                w.writerow((n, f'{t:.3f}', method, f'{score:.4f}'))


if __name__=='__main__':
    main(Path(sys.argv[1] if len(sys.argv)>1 else '..'))
