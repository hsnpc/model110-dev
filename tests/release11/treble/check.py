"""Transpose weak top-register attacks and compare their matched controls."""

import argparse
import csv
import hashlib
import io
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from scipy.signal import butter, resample_poly, sosfiltfilt


FIELD = Path(__file__).resolve().parent.parent / "field"
RATE = 48000
HOP = 1144
EFFECTS = ("source", "lowpass", "brief", "lower_root")


def read(name):
    with (FIELD / name).open(newline="") as f:
        return list(csv.DictReader(f))


def save(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def source(path):
    row, = [r for r in read("inputs.csv") if r["clip"] == "94"]
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != row["pcm_sha256"]:
        raise ValueError("Unexpected PCM for recording 2594")
    return np.frombuffer(data, dtype="<f4"), float(row["audio_start_s"])


def variants(piece, guide):
    t = np.arange(len(piece)) / RATE - 0.060
    low = sosfiltfilt(butter(14, 2900, fs=RATE, output="sos"), piece)
    envelope = np.clip(t / .003, 0, 1) * np.exp(-np.maximum(t, 0) / .17)
    return {
        "source": piece,
        "lowpass": low,
        "brief": low + (piece - low) * np.exp(-((t - .043) / .002) ** 2),
        "lower_root": piece + .003 * envelope * np.sin(np.pi * guide * t),
    }


def prepare(path, work):
    x, offset = source(path)
    rows, jobs = [], []
    for event in read("piano.csv"):
        if event["sequence"] != "c8_weaker":
            continue
        onset = float(event["onset_s"])
        guide = float(event["guide_hz"])
        center = round((onset - offset) * RATE)
        pieces = variants(x[center - 2880:center + 14880], guide)
        for a4 in (390, 415, 440, 466, 490):
            for cents in (-75, -26, 20):
                target = a4 * 2 ** (39 / 12 + cents / 1200)
                numerator = round(1000 * guide / target)
                for effect, samples in pieces.items():
                    rendered = resample_poly(samples, numerator, 1000)
                    filename = work / f"{len(rows)}.raw"
                    # Keep the 500 ms observation window even at the highest shift.
                    np.pad(rendered, (RATE // 2, RATE // 4)).astype("<f4").tofile(filename)
                    rows.append(dict(onset_s=onset, control=effect, a4=a4, cents=cents,
                                     ratio_n=numerator, guide_hz=guide * 1000 / numerator,
                                     start_s=.5 + .060 * numerator / 1000,
                                     samples=rendered.size + 3 * RATE // 4))
                    jobs.append(f"0 {RATE} {a4} 0\t{filename}\n")
    if len(rows) != 180:
        raise ValueError("Unexpected weak-strike panel")
    return rows, "".join(jobs)


def evaluate(exe, jobs, rows, name):
    run = subprocess.run([exe.resolve()], input=jobs, text=True, capture_output=True, check=True)
    blocks = run.stdout.strip().split("\n\n")
    if len(blocks) != len(rows):
        raise ValueError("Unexpected replay count")
    for row, block in zip(rows, blocks):
        sample, tracked, hz = np.loadtxt(io.StringIO(block), delimiter=",", skiprows=1,
                                         usecols=(0, 1, 2)).T
        expected = HOP * np.arange(1, row["samples"] // HOP + 1)
        if not np.array_equal(sample, expected) or not np.isfinite(hz).all():
            raise ValueError("Invalid frame sequence")
        t = sample / RATE - row["start_s"]
        y = (tracked * hz)[(t >= 0) & (t < .5)]
        near = abs(1200 * np.log2(np.maximum(y, .001) / row["guide_hz"])) <= 50
        row[name + "_near"] = int(near.sum())
        row[name + "_stable"] = int(np.any(near[2:] & near[1:-1] & near[:-2]))
        if row["control"] == "lower_root":
            lower = abs(1200 * np.log2(np.maximum(y, .001) * 2 / row["guide_hz"])) <= 50
            row[name + "_lower_near"] = int(lower.sum())
            row[name + "_lower_stable"] = int(np.any(lower[2:] & lower[1:-1] & lower[:-2]))
        else:
            row[name + "_lower_near"] = ""
            row[name + "_lower_stable"] = ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcm", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        rows, jobs = prepare(args.pcm, Path(temp))
        evaluate(args.baseline, jobs, rows, "v010")
        evaluate(args.candidate, jobs, rows, "v011")
    summary = []
    for effect in EFFECTS:
        subset = [r for r in rows if r["control"] == effect]
        fields = dict(control=effect, n=len(subset))
        for ver in ("v010", "v011"):
            fields[ver + "_stable"] = sum(r[ver + "_stable"] for r in subset)
            fields[ver + "_any"] = sum(r[ver + "_near"] > 0 for r in subset)
        fields["gained"] = sum(r["v011_stable"] > r["v010_stable"] for r in subset)
        fields["lost"] = sum(r["v011_stable"] < r["v010_stable"] for r in subset)
        summary.append(fields)
    args.out.mkdir(parents=True, exist_ok=True)
    save(args.out / "transposed.csv", rows)
    save(args.out / "summary.csv", summary)
    for r in summary:
        print(r)


if __name__ == "__main__":
    main()
