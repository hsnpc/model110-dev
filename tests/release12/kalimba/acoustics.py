"""Check the frozen spectral guides against the decoded recording."""

import argparse
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks, resample_poly

from replay import HERE, RATE, START, pcm_bytes, read


def verify(audio):
    rate, nfft = RATE // 4, 16384
    signal = resample_poly(np.frombuffer(audio, dtype="<f4"), 1, 4)

    def peak(start, end, center, radius):
        i, j = [round((s - START) * rate) for s in (start, end)]
        x = signal[i:j]
        amp = abs(np.fft.rfft(x * np.hanning(len(x)), nfft)) * 4 / len(x)
        peaks, _ = find_peaks(amp)
        peaks = peaks[abs(peaks * rate / nfft - center) < radius * center]
        if not len(peaks):
            return None, -99
        k = peaks[np.argmax(amp[peaks])]
        l, m, r = 20 * np.log10(amp[k - 1:k + 2] + 1e-15)
        delta = .5 * (l - r) / (l + r - 2 * m)
        return (k + delta) * rate / nfft, m - .25 * (l - r) * delta

    rows = read(HERE / "attacks.csv")
    for row in rows:
        t, nxt, f = (float(row[k]) for k in ("onset_s", "next_s", "search_hz"))
        end = min(t + (.147 if row["note"] == "E6" else .22), nxt - .012)
        hz, level = peak(t + .022, end, f, .032)
        _, before = peak(t - .145, t - .021, f, .030)
        if hz is None or abs(1200 * np.log2(hz / f)) >= 30:
            raise ValueError(f"Missing or distant peak at {t} s")
        cents = 1200 * np.log2(hz / 440) - 100 * (int(row["midi"]) - 69)
        measured = (round(hz, 3), round(level, 1), round(cents, 1), round(before, 1))
        if measured != tuple(float(row[k]) for k in ("guide_hz", "level_db", "cents", "pre_db")):
            raise ValueError(f"Guide mismatch at {t} s, measured {measured}")
    print(f"Verified {len(rows)} spectral guides")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pcm", required=True, type=Path)
    verify(pcm_bytes(p.parse_args().pcm))
