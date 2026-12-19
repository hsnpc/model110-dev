"""Check measured guides independently using original decoded audio and SciPy."""

import argparse
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks, resample_poly

from capture import HERE, RATE, SOURCES, audio, check, read, verify_inputs

SAMPLE_RATE, FFT = 12000, 16384
NOTES = "C4 D4 E4 F4 G4 A4 B4 C5 D5 E5 F5 G5 A5 B5 C6 D6 E6".split()
CENTERS = dict(zip(NOTES, (260, 295.3, 328.6, 347, 389.8, 437.6, 493, 522.4, 588.1,
                          657.6, 697.8, 784.7, 878.7, 989.3, 1044.7, 1172.3, 1322)))


def strikes(y):
    offset = SOURCES["2602"]["clock_offsets"][0][1] / RATE

    def index(t):
        return max(0, round((t - offset) * SAMPLE_RATE))

    labels = read(HERE / "strikes.csv")
    for row in labels:
        strike, t = int(row["idx"]), float(row["onset_s"])
        center = CENTERS[row["note"]]
        start, end = t + .018, min(t + .195, float(row["next_s"]) - .007)
        lo, hi = center * .967, center * 1.033
        if strike == 55:
            start, end, lo, hi = t - .010, t + .045, 570., 610.
        elif strike == 172:
            start, end, lo, hi = t - .006, t + .044, 1020., 1080.
        part = y[index(start):index(end)]
        v = np.abs(np.fft.rfft(part * np.hanning(len(part)), n=FFT)) * 4 / len(part)
        m = find_peaks(v)[0]
        m = m[(m > lo * FFT / SAMPLE_RATE) & (m < hi * FFT / SAMPLE_RATE)]
        frequency = center
        if m.size:
            idx = m[np.argmax(v[m])]
            a, b, c = 20 * np.log10(v[idx - 1:idx + 2] + 1e-15)
            frequency = (idx + .5 * (a - c) / (a + c - 2 * b)) * SAMPLE_RATE / FFT
        check(abs(frequency - float(row["guide_hz"])) <= .00051, f"Guide mismatch {strike}")
    print("Kalimba guide frequencies checked", len(labels))


def harp(y):
    half = 990
    window = np.hanning(2 * half)
    wave = np.pad(y, half)
    positions = np.arange(0, len(y) * 4, 1200)
    edges, shifts = np.array(SOURCES["2603"]["clock_offsets"]).T
    ticks = positions + shifts[np.searchsorted(edges, positions, "right") - 1]

    @lru_cache(maxsize=1000)
    def spectrum(j):
        start = positions[j] // 4
        v = np.abs(np.fft.rfft(wave[start:start + 2 * half] * window, n=FFT)) * 2 / half
        m = find_peaks(v[75:6700])[0] + 75
        m = m[np.argsort(-v[m])[:30]]
        a, b, c = 20 * np.log10(np.stack([v[m - 1], v[m], v[m + 1]]) + 1e-12)
        offset = .5 * (a - c) / (a + c - 2 * b)
        return (m + offset) * SAMPLE_RATE / FFT, b - .25 * (a - c) * offset

    def peak(j, lo, hi):
        f, db = spectrum(j)
        match = np.flatnonzero((f >= lo) & (f <= hi))
        return (f[match[0]], db[match[0]]) if match.size else (0., -120.)

    turns = read(HERE / "turns.csv")
    for row in turns:
        f, g = float(row["from_hz"]), float(row["to_hz"])
        pad = max(.015 * f, .25 * abs(g - f))
        begin = float(row["begin_s"]) * RATE
        end = float(row["end_s"]) * RATE
        for prefix, field in (("", "cross_tick"), ("control_", "control_tick")):
            order = int(row[prefix + "component"])
            valid = []
            indices = np.flatnonzero((ticks >= begin) & (ticks <= end))
            for j in indices:
                freq, strength = peak(j, (min(f, g) - pad) * order, (max(f, g) + pad) * order)
                distance = (freq / order - (f * g) ** .5) * np.sign(g - f)
                valid.append(strength >= -60 and distance > 0 and
                             min(f, g) - 1.1 * abs(g - f) <= freq / order <= max(f, g) + 1.1 * abs(g - f))
            hits = np.flatnonzero(np.convolve(valid, np.ones(3), "valid") == 3)
            check(len(hits) and ticks[indices[hits[0]]] == int(row[field]),
                  f"Turn {row['turn']} {field} mismatch")
    print("Chromaharp midpoint pairs checked", len(turns))
    decay = read(HERE / "harp-decay.csv")
    for row in decay:
        j = np.searchsorted(ticks, int(row["tick"]))
        check(ticks[j] == int(row["tick"]), "Decay clock")
        f3, d3 = peak(j, 739, 785)
        f4, d4 = peak(j, 985, 1047)
        valid = min(d3, d4) >= -65 and abs(1200 * np.log2((f3 / 3) / (f4 / 4))) <= 15
        for value, key in ((f3, "third_hz"), (f4, "fourth_hz"), (d3, "third_db"),
                           (d4, "fourth_db"), (f3 / 3, "guide_hz")):
            check(abs(value - float(row[key])) < .00051, key)
        check(int(valid) == int(row["valid"]), "Guide mask")
    print("Decay windows checked", len(decay))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--pcm-dir", type=Path)
    group.add_argument("--video-dir", type=Path)
    args = parser.parse_args()
    verify_inputs()
    with tempfile.TemporaryDirectory() as tmp:
        raw = audio(args.pcm_dir or args.video_dir, args.video_dir is not None, Path(tmp))
        strikes(resample_poly(np.asarray(raw["2602"]), 1, 4))
        harp(resample_poly(np.asarray(raw["2603"]), 1, 4))
        raw.clear()
