"""Reproduce clip 2599 with tests/real/play and verify the archived native traces."""

import argparse
import csv
import hashlib
import io
from pathlib import Path
import subprocess
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
RATE = 48000
HOP = 1144
PADS = tuple(range(0, 2049, 256))
EXTRA = (73, 421)
MODES = ("standard", "strong")
HEADER = "sample,tracked,hz,target_hz,clarity,rms"


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def save(path, rows, fields=None):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fields or rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


INPUT, = read(HERE / "inputs.csv")
START = float(INPUT["audio_start_s"])
SAMPLES = int(INPUT["pcm_bytes"]) // 4


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def key(mode, pad):
    return mode + (f"-{pad}" if pad else "")


def validate(data, pad):
    n = (SAMPLES + pad) // HOP
    if data.shape != (n, 6) or not np.isfinite(data).all():
        raise ValueError("Bad row count, missing column or nonfinite value")
    if not np.array_equal(data[:, 0], HOP * np.arange(1, n + 1)):
        raise ValueError("Sample clock mismatch")
    if not np.array_equal(data[:, 1], data[:, 2] > 0) or np.any(data[:, 2] < 0):
        raise ValueError("Bad tracked flag or frequency")
    return (data[:, 0] - pad) / RATE + START, data[:, 2]


def native_bytes(data):
    # Recreate the original C++ printf rows including the final line break.
    out = io.BytesIO()
    np.savetxt(out, data, fmt="%d,%d,%.17g,%.17g,%.17g,%.17g", header=HEADER, comments="")
    return out.getvalue()


def archive(traces, dst, pads, play=None, prefix=""):
    """Freeze all six numeric columns and require an exact round trip."""
    manifest, arrays = [], {}
    binary = digest(play) if play else ""
    for mode in MODES:
        for pad in pads:
            name = key(mode, pad)
            raw = (traces / f"{prefix}{name}.csv").read_bytes()
            data = np.loadtxt(io.BytesIO(raw), skiprows=1, delimiter=",")
            validate(data, pad)
            if native_bytes(data) != raw:
                raise ValueError(f"Unexpected driver format for {name}")
            arrays[name] = data
            manifest.append(dict(trace=name, pad=pad, hops=len(data),
                                 stdout_sha256=hashlib.sha256(raw).hexdigest(),
                                 play_sha256=binary))
    dst.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(dst.with_suffix(".npz"), **arrays)
    save(dst.with_suffix(".csv"), manifest)
    return arrays


def load(src, pads):
    hashes = read(src.with_suffix(".csv"))
    keys = [key(m, p) for m in MODES for p in pads]
    if [r["trace"] for r in hashes] != keys:
        raise ValueError(f"Missing, duplicated or unordered traces in {src}")
    traces = {}
    with np.load(src.with_suffix(".npz"), allow_pickle=False) as data:
        if sorted(data.files) != sorted(keys):
            raise ValueError(f"Wrong trace set in {src}")
        for row in hashes:
            name = row["trace"]
            arr = data[name]
            pad = int(row["pad"])
            validate(arr, pad)
            if (pad not in pads or name != key(name.split("-")[0], pad)
                    or len(arr) != int(row["hops"])
                    or hashlib.sha256(native_bytes(arr)).hexdigest() != row["stdout_sha256"]):
                raise ValueError(f"Trace digest or clock mismatch in {src} {name}")
            traces[name] = arr
    return traces


def pcm_bytes(path):
    if path.stat().st_size != 4 * SAMPLES or digest(path) != INPUT["pcm_sha256"]:
        raise ValueError("Decoded PCM differs from the reviewed samples")
    return path.read_bytes()


def replay(args):
    binary = digest(args.play)
    args.out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as tmp:
        if args.video:
            if digest(args.video) != INPUT["video_sha256"]:
                raise ValueError("Unexpected source recording")
            pcm = Path(tmp) / "99.f32"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-i", args.video, "-vn", "-ac",
                            "1", "-ar", str(RATE), "-f", "f32le", pcm], check=True)
        else:
            pcm = args.pcm
        audio = pcm_bytes(pcm)
        if args.verify_guides:
            from acoustics import verify
            verify(audio)
        padded = Path(tmp) / "padded.f32"
        pads = {"primary": PADS, "extra": EXTRA, "all": PADS + EXTRA}[args.offsets]
        for pad in pads:
            padded.write_bytes(bytes(4 * pad) + audio)
            for mode in MODES:
                name = key(mode, pad)
                raw = subprocess.check_output(
                    [args.play.resolve(), str(RATE), mode, padded, "mic"])
                validate(np.loadtxt(io.BytesIO(raw), skiprows=1, delimiter=","), pad)
                (args.out / (name + ".csv")).write_bytes(raw)
                print(name, hashlib.sha256(raw).hexdigest(), flush=True)
    if digest(args.play) != binary:
        raise ValueError("Executable changed during replay")
    (args.out / "play.sha256").write_text(binary + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--play", type=Path, required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--pcm", type=Path, help="Path to 99.f32")
    inputs.add_argument("--video", type=Path, help="Path to 1000032599.mp4")
    parser.add_argument("--out", type=Path, required=True, help="New directory for full CSVs")
    parser.add_argument("--offsets", choices=["primary", "extra", "all"], default="primary")
    parser.add_argument("--verify-guides", action="store_true", help="Requires SciPy")
    replay(parser.parse_args())
