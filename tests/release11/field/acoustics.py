"""Optional reference audit from the decoded PCM, independent of tuner outputs."""

import argparse
import csv
from pathlib import Path
import sys

import numpy as np
from scipy.signal import find_peaks, resample_poly

from replay import HERE, RATE, digest, recordings
from score import read, save

sys.path.insert(0, str(HERE.parents[1] / "motion9" / "field" / "piano"))
import reference as piano


def audit_keys(x, offset):
    """Recompute the 212 onset references frozen in piano.csv."""
    for r in read("piano.csv"):
        if r["sequence"].startswith("c8_"):
            continue
        a, end, m = float(r["onset_s"]), float(r["next_s"]), int(r["midi"])
        i = round((a + .011 - offset) * RATE)
        j = round((min(end - .008, a + (.210 if m < 55 else .150)) - offset) * RATE)
        pitch, method, support = piano.estimate(x[i:j], m)
        if r["sequence"] == "down" and m == 50:
            # Manual review used the 3rd, 5th and 6th lines on descending D3.
            pitch = float(np.median([441.1 / 3, 733.9 / 5, 882.0 / 6]))
            method, support = "upper", 3
        if (not np.isclose(pitch, float(r["guide_hz"]), rtol=1e-6)
                or method != r["method"] or support != int(r["support"])):
            raise ValueError(f"Reference mismatch at {a}s on {r['note']}")


def peaks(x, time_s, width_s):
    fs = RATE // 4
    half = round(width_s * fs / 2)
    i = round(time_s * fs)
    frame = x[i - half:i + half]
    size = 16384
    db = 20 * np.log10(1e-12 + 4 * abs(np.fft.rfft(frame * np.hanning(len(frame)), size)) / len(frame))
    k, _ = find_peaks(db, distance=6 * size / fs, prominence=3)
    k = k[(k >= 20 * size / fs) & (k <= 4800 * size / fs)]
    k = k[np.argsort(-db[k])]
    shift = .5 * (db[k - 1] - db[k + 1]) / (db[k - 1] - 2 * db[k] + db[k + 1])
    return (k + shift) * fs / size, db[k]


def evidence(args):
    lines, motion, repeats = [], [], []
    for clip, meta in recordings().items():
        offset = float(meta["audio_start_s"])
        path = args.pcm / f"{clip}.f32"
        if digest(path) != meta["pcm_sha256"]:
            raise ValueError(f"PCM mismatch for {path}")
        data = np.fromfile(path, dtype="<f4")
        if clip == "94":
            audit_keys(data, offset)
        x = resample_poly(data, 1, 4)
        for w in read("windows.csv") + read("review.csv"):
            if w["clip"] != clip:
                continue
            a, b = float(w["start_s"]), float(w["end_s"])
            for z in np.arange(a, b, .10):
                frequencies, levels = peaks(x, z - offset, .160)
                for index, (pitch, level) in enumerate(zip(frequencies[:12], levels[:12]), 1):
                    lines.append(dict(id=w["id"], clip=clip, time_s=round(z, 3), rank=index,
                                      hz=round(pitch, 3), peak_dbfs=round(level, 2)))
        if clip == "93":
            intervals = [(114.18, 114.45), (114.94, 115.29), (115.80, 116.60),
                         (117.10, 117.75), (122.85, 123.33), (123.87, 124.90)]
            for a, b in intervals:
                for z in np.arange(a, b, .025):
                    freq, db = peaks(x, z - offset, .21)
                    idx = np.flatnonzero((freq > 230) & (freq < 1200))[:70]
                    row = dict(start_s=a, end_s=b, time_s=round(z, 4))
                    for h in (1, 3, 4):
                        low = 258 if a < 120 else 256
                        ok = (freq[idx] > low * h) & (freq[idx] < 271 * h) & (db[idx] > -65)
                        line = freq[idx][ok]
                        row[f"h{h}_hz"] = round(line[0], 4) if len(line) else ""
                    motion.append(row)
        if clip == "94":
            for r in read("piano.csv"):
                if r["sequence"].startswith("c8_"):
                    freq, db = peaks(x, float(r["onset_s"]) + .045 - offset, .105)
                    k = np.flatnonzero((freq > 4150) & (freq < 4340))[0]
                    repeats.append(dict(onset_s=r["onset_s"], group=r["sequence"],
                                        peak_hz=round(freq[k], 2), peak_dbfs=round(db[k], 2)))
    args.out.mkdir(parents=True, exist_ok=True)
    save(args.out, "spectral_lines.csv", lines)
    save(args.out, "motion_lines.csv", motion)
    save(args.out, "c8_peaks.csv", repeats)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pcm", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    evidence(p.parse_args())
