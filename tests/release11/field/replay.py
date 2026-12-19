"""Run complete 2592–2594 recordings for one uninstrumented engine build."""

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

HERE = Path(__file__).resolve().parent
RATE = 48000
HOP = 1144
PADS = range(0, 2049, 256)
MODES = ("standard", "strong")


def recordings():
    with (HERE / "inputs.csv").open(newline="") as f:
        return {row["clip"]: row for row in csv.DictReader(f)}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as src:
        for block in iter(lambda: src.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def decode(video_dir, row, dst):
    source = video_dir / row["video"]
    if digest(source) != row["video_sha256"]:
        raise ValueError(f"Source mismatch for {source}")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", source, "-vn",
                    "-ac", "1", "-ar", str(RATE), "-f", "f32le", dst], check=True)


def replay(args):
    metadata = recordings()
    binary = digest(args.play)
    if args.traces:
        args.traces.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp:
        work = Path(temp)
        audio = {}
        for clip, row in metadata.items():
            path = (args.pcm or work) / f"{clip}.f32"
            if args.video_dir:
                decode(args.video_dir, row, path)
            if path.stat().st_size != int(row["pcm_bytes"]) or digest(path) != row["pcm_sha256"]:
                raise ValueError(f"Unexpected decoded PCM for {clip}")
            audio[clip] = path.read_bytes()

        def capture(job):
            clip, mode, pad = job
            key = f"{clip}-{mode}-{pad}"
            path = work / (key + ".f32")
            with path.open("wb") as dst:
                dst.write(bytes(4 * pad))
                dst.write(audio[clip])
            raw = subprocess.check_output([args.play.resolve(), str(RATE), mode, path, "mic"])
            path.unlink()
            data = np.loadtxt(io.BytesIO(raw), skiprows=1, delimiter=",", usecols=(0, 1, 2))
            steps = (len(audio[clip]) // 4 + pad) // HOP
            if not np.array_equal(data[:, 0], HOP * np.arange(1, steps + 1)):
                raise ValueError(f"Unexpected sample times or row count for {key}")
            if not np.all(np.isin(data[:, 1], [0., 1.])) or not np.isfinite(data).all():
                raise ValueError(f"Malformed readings in {key}")
            hz = data[:, 1] * data[:, 2]
            if not np.array_equal(hz > 0, data[:, 1] > 0):
                raise ValueError(f"Invalid tracked Hz in {key}")
            if args.traces:
                (args.traces / (key + ".csv")).write_bytes(raw)
            print(key, len(hz), flush=True)
            return key, hz, hashlib.sha256(raw).hexdigest()

        jobs = [(c, m, p) for c in metadata for m in MODES for p in PADS]
        order = {"-".join(map(str, job)): index for index, job in enumerate(jobs)}
        # Review the chromaharp profiles first while keeping the archive in canonical order.
        sequence = sorted(jobs, key=lambda j: (j[0] == "94", j[1], j[2] != 1792, j[2], j[0]))
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            results = list(pool.map(capture, sequence))
        results.sort(key=lambda result: order[result[0]])
        if digest(args.play) != binary:
            raise ValueError("Executable changed during replay")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(args.out.with_suffix(".npz"), **{k: y for k, y, _ in results})
        with args.out.with_suffix(".csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["trace", "hops", "stdout_sha256", "play_sha256"])
            w.writerows((k, len(y), h, binary) for k, y, h in results)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--play", type=Path, required=True)
    sources = p.add_mutually_exclusive_group(required=True)
    sources.add_argument("--pcm", type=Path, help="Directory containing 92.f32, 93.f32 and 94.f32")
    sources.add_argument("--video-dir", type=Path, help="Directory containing original MP4 files")
    p.add_argument("--out", required=True, type=Path, help="Output basename for NPZ and CSV")
    p.add_argument("--jobs", type=int, default=3, choices=range(1, 4))
    p.add_argument("--traces", type=Path, help="Optional directory for complete native CSV traces")
    replay(p.parse_args())
