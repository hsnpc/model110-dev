"""Test short-window recovery on tones dominated by a single upper partial."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile
import numpy as np

DRIVER = Path(__file__).resolve().parents[2] / "real/play.cpp"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def stimuli(panel, rate):
    t = np.arange(rate // 2) / rate
    extra = panel == "extension"
    roots = (78.79, 112.7, 140.8, 185.4, 239.7, 301.1, 365.3, 419.9) if extra else (
        82.41, 110, 146, 196, 246, 293, 352, 436)
    levels = (.020, .045, .15, .32) if extra else (.025, .06, .12, .25)
    supports = (0, .049, .17) if extra else (0, .09, .20)
    for f in roots:
        for n in (2, 3, 4):
            if not 220 <= f * n < 1150:
                continue
            for gain in levels:
                for side in supports:
                    phase = n * .81 if extra else 0.
                    delay = 357 if extra else 0
                    x = .12 * np.minimum(1, t / (.009 if extra else .005)) * np.exp(-2 * t) * (
                        np.cos(2 * np.pi * n * f * t + phase)
                        + gain * np.cos(2 * np.pi * f * t)
                        + side * np.cos(2 * np.pi * (n + 1) * f * t + .1))
                    onset = rate // 2 + delay
                    audio = np.pad(x, (onset, 0)).astype("<f4").tobytes()
                    yield audio, dict(panel=panel, rate=rate, onset=onset, root=f, order=n,
                                      root_gain=gain, support=side, phase=phase, pcm=digest(audio))


def classify(row, f, n):
    if int(row["tracked"]) == 0:
        return "-"
    hz = float(row["hz"])
    if abs(1200 * math.log2(hz / f)) < 50:
        return "R"
    if abs(1200 * math.log2(hz / (f * n))) < 50:
        return "U"
    return "X"


def save(path, rows):
    with path.open("w") as file:
        fields = list(rows[0])
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def replay(a):
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "capture"
        subprocess.run(["g++", "-std=c++17", "-O3", "-Wall", "-Wextra", "-Werror", "-I",
                        a.app / "app/src/main/cpp", DRIVER, a.core, "-pthread", "-o", exe], check=True)
        for panel, rate in (("initial", 48000), ("extension", 44100)):
            samples = list(stimuli(panel, rate))
            files = []
            for i, (audio, _) in enumerate(samples):
                dest = Path(tmp) / f"{i}.f32"
                dest.write_bytes(audio)
                files.append(str(dest) + "\n")
            for mode in ("standard", "strong"):
                result = subprocess.run([exe, str(rate), mode, "-", "direct"], input="".join(files),
                                        capture_output=True, text=True, check=True)
                blocks = result.stdout.strip().split("\n\n")
                assert len(blocks) == len(files)
                for (_, spec), block in zip(samples, blocks):
                    trace = "".join(classify(r, spec["root"], spec["order"])
                                    for r in csv.DictReader(block.splitlines())
                                    if 0 <= int(r["sample"]) - spec["onset"] < rate / 2)
                    assert 20 <= len(trace) <= 22
                    rows.append(dict(**spec, mode=mode, trace=trace, stream=digest(block.encode())))
                print(panel, mode, len(samples), flush=True)
        assert len(set((r['mode'], r['pcm']) for r in rows)) == len(rows)
        stats = dict(core=digest(a.core.read_bytes()), driver=digest(DRIVER.read_bytes()),
                     binary=digest(exe.read_bytes()), rows=len(rows))
        a.out.mkdir(exist_ok=True, parents=True)
        save(a.out / f"{a.tag}.csv", rows)
        (a.out / f"{a.tag}.json").write_text(json.dumps(stats, indent=2) + "\n")


def compare(dest):
    def load(name):
        with (dest / name).open() as f:
            return list(csv.DictReader(f))
    old = load("v015.csv")
    new = load("v016.csv")
    assert len(old) == len(new)
    pairs = list(zip(old, new))
    for x, y in pairs:
        assert all(x[k] == y[k] for k in x if k not in ("trace", "stream"))
        assert len(x["trace"]) == len(y["trace"])
    rows = []
    for panel in ("initial", "extension"):
        for mode in ("standard", "strong"):
            g = [(x, y) for x, y in pairs if x["panel"] == panel and x["mode"] == mode]
            row = dict(panel=panel, mode=mode, trials=len(g),
                       changed_streams=sum(x["stream"] != y["stream"] for x, y in g),
                       changed_classes=sum(x["trace"] != y["trace"] for x, y in g))
            for k, label in (("R", "root"), ("U", "upper"), ("X", "other"), ("-", "blank")):
                for j, tag in enumerate(("15", "16")):
                    row[f"{label}_frames_{tag}"] = sum(p[j]["trace"].count(k) for p in g)
                    row[f"{label}_runs_{tag}"] = sum(k * 3 in p[j]["trace"] for p in g)
                row[f"added_{label}_runs"] = sum(k * 3 in y["trace"] and k * 3 not in x["trace"] for x, y in g)
                row[f"lost_{label}_runs"] = sum(k * 3 not in y["trace"] and k * 3 in x["trace"] for x, y in g)
                row[f"new_{label}_frames"] = sum(v == k and u != k for x, y in g for u, v in zip(x["trace"], y["trace"]))
            rows.append(row)
            print(row)
    save(dest / "summary.csv", rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("app", "core", "out"):
        parser.add_argument("--" + opt, type=Path, required=opt == "out")
    parser.add_argument("--tag", choices=["v015", "v016", "compare"], required=True)
    args = parser.parse_args()
    if args.tag == "compare":
        compare(args.out)
    else:
        if not args.app or not args.core:
            parser.error("Supply both --app and --core when capturing.")
        replay(args)
