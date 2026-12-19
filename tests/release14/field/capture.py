"""Capture and verify private MONO field replays from reviewed source recordings."""

import argparse
import csv
import hashlib
import io
import json
import math
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCES = json.loads((HERE / "sources.json").read_text())
RATE, HOP, BLOCK = 48000, 1144, 256
PADS = tuple(range(0, 2049, 256))
MODES = ("standard", "prostrong", "basic", "control")
TRIMS = (-18, -9, 6)
# Times use the video clock, rounded up to a 10 ms grid of decoded samples.
CLIPS = {
    "K20": ("2607", 20, 28),
    "K37": ("2607", 37, 42),
    "K45": ("2607", 45, 53),
    "H11": ("2608", 11, 20),
    "H42": ("2608", 42, 47),
    "H111": ("2608", 111, 118),
    "H128": ("2608", 128, 140),
}
HEADER = "sample,tracked,hz,target_hz,clarity,rms,h1,h2,h3,h4"
INPUTS = ("sources.json", "strikes.csv", "turns.csv", "windows.csv")


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def save(path, rows, fields=None):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fields or rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as f:
        for data in iter(lambda: f.read(1 << 20), b""):
            sha.update(data)
    return sha.hexdigest()


def verify_inputs():
    hashes = {row["file"]: row["sha256"] for row in read(HERE / "frozen.csv")}
    check(hashes == {name: digest(HERE / name) for name in INPUTS}, "Frozen labels have changed")


@dataclass(frozen=True)
class Trial:
    clip: str
    mode: str
    pad: int
    protocol: str = "full"
    region: str = "all"
    db: int = 0

    @property
    def key(self):
        return f"{self.clip}-{self.mode}-{self.protocol}-{self.region}-{self.pad}-{self.db}"

    @property
    def samples(self):
        if self.region == "all":
            return 0, SOURCES[self.clip]["samples"], self.pad
        clip, start, end = CLIPS[self.region]
        offsets = SOURCES[clip]["clock_offsets"]

        def sample(time):
            tick = time * RATE
            shift = next(d for i, d in reversed(offsets) if tick >= i + d)
            return math.ceil((tick - shift) / 480) * 480

        first = sample(start)
        lead = (first + self.pad) % math.lcm(BLOCK, HOP) if self.protocol == "aligned" else self.pad
        return first, sample(end), lead

    @property
    def hops(self):
        first, last, lead = self.samples
        return (last - first + lead) // HOP

    def clock(self):
        first, _, lead = self.samples
        packed = HOP * np.arange(1, self.hops + 1) + first - lead
        starts, shifts = np.array(SOURCES[self.clip]["clock_offsets"]).T
        indices = np.maximum(0, np.searchsorted(starts, packed, "right") - 1)
        return (packed + shifts[indices]) / RATE


def trials(panel):
    if panel == "primary":
        for pad in PADS:
            for mode in MODES:
                for clip in SOURCES:
                    yield Trial(clip, mode, pad)
    elif panel == "stress":
        for region, (clip, _, _) in CLIPS.items():
            for mode in ("standard", "basic"):
                for offset in PADS:
                    for kind in ("fresh", "aligned"):
                        yield Trial(clip, mode, offset, kind, region)
        for pad in (73, 421):
            for mode in ("standard", "basic"):
                for clip in SOURCES:
                    yield Trial(clip, mode, pad, "extra")
        for region in ("K20", "K37", "H128"):
            for db in TRIMS:
                for mode in ("standard", "basic"):
                    for pad in PADS[::2]:
                        yield Trial(CLIPS[region][0], mode, pad, "trim", region, db)
    else:
        raise ValueError(panel)


def validate(case, arr):
    check(arr.shape == (case.hops, 10) and np.isfinite(arr).all(), case.key)
    check((arr[:, 6:] >= 0).all(), "Invalid harmonic")
    check(np.array_equal(arr[:, 0], HOP * np.arange(1, case.hops + 1)), case.key)
    check(np.array_equal(arr[:, 1], arr[:, 2] > 0) and (arr[:, 2] >= 0).all(), case.key)


def native_bytes(data):
    out = io.BytesIO()
    np.savetxt(out, data, fmt="%d,%d" + ",%.17g" * 8, header=HEADER, comments="")
    return out.getvalue()


def parse(case, raw, binary, clips):
    arr = np.loadtxt(io.BytesIO(raw), skiprows=1, delimiter=",")
    validate(case, arr)
    check(native_bytes(arr) == raw, "Native output format changed")
    first, last, lead = case.samples
    row = dict(trace=case.key, **vars(case), start=first, stop=last, silence=lead,
               above_full_scale=clips, hops=case.hops, play_sha256=binary,
               stdout_sha256=hashlib.sha256(raw).hexdigest())
    return arr, row


def load(prefix, panel):
    verify_inputs()
    path = prefix.parent / (prefix.name + "-" + panel)
    cases = list(trials(panel))
    rows = read(path.with_name(path.name + ".csv"))
    keys = [case.key for case in cases]
    check([r["trace"] for r in rows] == keys, "Capture list mismatch")
    check(len({r["play_sha256"] for r in rows}) == 1, "Multiple binaries in archive")
    with np.load(path.with_name(path.name + ".npz"), allow_pickle=False) as data:
        check(sorted(data.files) == sorted(keys), "Archive inventory mismatch")
        result = {}
        for case, row in zip(cases, rows):
            check(all(row[k] == str(v) for k, v in vars(case).items()), "Manifest metadata mismatch")
            arr = data[case.key]
            validate(case, arr)
            check(hashlib.sha256(native_bytes(arr)).hexdigest() == row["stdout_sha256"],
                  "Native digest mismatch " + case.key)
            check(tuple(int(row[k]) for k in ("start", "stop", "silence")) == case.samples,
                  "Crop or alignment mismatch " + case.key)
            check(case.hops == int(row["hops"]), "Bad length")
            result[case] = case.clock(), arr
        return result


def audio(folder, video, work):
    out = {}
    for clip, meta in SOURCES.items():
        if video:
            src = folder / meta["video_name"]
            check(digest(src) == meta["video_sha256"], f"Bad video {src}")
            path = work / meta["pcm_name"]
            subprocess.run(["ffmpeg", "-loglevel", "error", "-i", src, "-vn", "-ac", "1",
                            "-ar", str(RATE), "-f", "f32le", path], check=True)
        else:
            path = folder / meta["pcm_name"]
        check(path.stat().st_size == 4 * meta["samples"] and digest(path) == meta["pcm_sha256"],
              f"Wrong decoded audio {clip}")
        out[clip] = np.memmap(path, mode="r", dtype="<f4")
    return out


def capture(play, source, dst, panel, jobs, video=False):
    verify_inputs()
    binary = digest(play)
    dst.parent.mkdir(parents=True, exist_ok=True)
    path = dst.parent / (dst.name + "-" + panel)
    check(not any(path.with_name(path.name + ext).exists() for ext in (".npz", ".csv")),
          "Use a new archive prefix")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        files = audio(source, video, work)
        cases = list(trials(panel))

        def run(case):
            first, last, lead = case.samples
            part = files[case.clip][first:last]
            if case.db:
                part = part * np.float32(10 ** (case.db / 20))
            clips = int(np.count_nonzero(np.abs(part) > 1))
            pcm = work / (case.key + ".f32")
            with pcm.open("wb") as stream:
                stream.write(bytes(4 * lead))
                part.tofile(stream)
            try:
                raw = subprocess.check_output([play.resolve(), str(RATE), case.mode, pcm])
            finally:
                pcm.unlink()
            return parse(case, raw, binary, clips)

        rows, arrays = [], {}
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            for i, (arr, row) in enumerate(pool.map(run, cases), 1):
                arrays[row["trace"]] = arr
                rows.append(row)
                if i % 10 == 0 or i == len(cases):
                    print(panel, i, "/", len(cases), row["trace"], flush=True)
        check(digest(play) == binary, "Executable changed during replay")
        files.clear()
        np.savez_compressed(path.with_name(path.name + ".npz"), **arrays)
        save(path.with_name(path.name + ".csv"), rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--play", type=Path, required=True)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--pcm-dir", type=Path)
    src.add_argument("--video-dir", type=Path)
    p.add_argument("--prefix", type=Path, required=True)
    p.add_argument("--panel", choices=["primary", "stress", "all"], default="all")
    p.add_argument("--jobs", type=int, default=1)
    args = p.parse_args()
    for name in (("primary", "stress") if args.panel == "all" else [args.panel]):
        capture(args.play, args.pcm_dir or args.video_dir, args.prefix, name, args.jobs,
                video=args.video_dir is not None)
