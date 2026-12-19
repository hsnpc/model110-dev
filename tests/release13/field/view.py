"""Generate a portable field comparison with no embedded audio or network calls."""

import argparse
import json
from pathlib import Path

import numpy as np

from capture import HERE, HOP, PADS, RATE, SOURCES, load, read
from score import DECAY, LABELS, TURNS, WINDOWS

ROOT = HERE.parents[2] / "validation" / "v013" / "field"


def package(root):
    previous, current = (load(root / v, "primary") for v in ("v012", "v013"))
    groups = {}
    for case, (t, baseline) in previous.items():
        key = "/".join([case.clip, case.mode, case.protocol, case.region])
        first, _, silence = case.samples
        groups.setdefault(key, {})[case.pad] = [
            first - silence, np.rint(100 * baseline).astype(int).tolist(),
            np.rint(100 * current[case][1]).astype(int).tolist()]
    # Use unrounded native scores for counts. The graph is quantized to 0.01 Hz.
    scores = {}
    schemes = [("window", "windows", "window", ["suspect", "good", "blank", "affected", "frames"]),
               ("strike", "strikes", "idx", ["strict", "good", "blank", "wrong", "frames"]),
               ("turn", "motions", "turn", ["crossed", "timely", "late", "delay_ms", "early"])]
    for kind, name, index, fields in schemes:
        for row in read(root / "primary" / (name + ".csv")):
            key = "/".join([kind, row[index], row["mode"], row["protocol"]])
            scores.setdefault(key, {})[row["pad"]] = [
                [round(float(row[k + suffix]), 1) if row[k + suffix] else None for k in fields]
                for suffix in ("_12", "_13")]
    return dict(traces=groups, scores=scores, pads=PADS, hop=HOP, rate=RATE,
                shifts={k: v["clock_offsets"] for k, v in SOURCES.items()},
                strikes=LABELS, turns=TURNS, windows=WINDOWS,
                guide=[[int(d["tick"]) / RATE, float(d["guide_hz"])]
                       for d in DECAY if int(d["valid"])])


def render(root, dst):
    template = (HERE / "view.in.html").read_text()
    data = json.dumps(package(root), separators=(",", ":"), allow_nan=False)
    dst.write_text(template.replace("<!--MODEL_DATA-->", data.replace("<", "\\u003c")))
    print(dst.name, dst.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path)
    options = parser.parse_args()
    render(options.root, options.out or options.root / "index.html")
