"""Build an offline viewer of full replays and unscaled crop diagnostics."""
import argparse
import json
from pathlib import Path

import numpy as np

from capture import HERE, HOP, PADS, RATE, SOURCES, check, load, read
from score import LABELS, TURNS, WINDOWS

ROOT = HERE.parents[2] / "validation" / "v014" / "field"


def package(root):
    traces, scores, regions = {}, {}, {}
    for panel in ("primary", "stress"):
        previous, current = (load(root / v, panel) for v in ("v013", "v014"))
        for case, (_, a) in previous.items():
            if case.protocol in ("trim", "extra"):
                continue
            first, _, lead = case.samples
            b = current[case][1]
            old = np.rint(100 * a[:, 2]).astype(int)
            new = np.rint(100 * b[:, 2]).astype(int)
            key = "/".join([case.clip, case.mode, case.protocol, case.region])
            traces.setdefault(key, {})[case.pad] = [
                first - lead, old.tolist(), None if np.array_equal(old, new) else new.tolist()]
        schemes = [
            ("window", "windows", "window", ["suspect", "other", "blank", "affected", "frames"]),
            ("strike", "strikes", "idx", ["strict", "good", "blank", "wrong", "frames"]),
            ("turn", "motions", "turn", ["crossed", "timely", "late", "delay_ms", "early"]),
        ]
        for kind, name, index, fields in schemes:
            for row in read(root / panel / (name + ".csv")):
                if row["protocol"] in ("trim", "extra"):
                    continue
                key = "/".join([kind, row[index], row["mode"], row["protocol"]])
                regions[key] = row["region"]
                scores.setdefault(key, {})[row["pad"]] = [
                    [float(row[k + suffix]) if row[k + suffix] else None for k in fields]
                    for suffix in ("_13", "_14")]
    check(all(sorted(map(int, v)) == list(PADS) for v in scores.values()), "Missing offsets")
    windows = [[w["window"]] + [float(w[k]) for k in
                ("begin_s", "end_s", "suspect_low", "suspect_high")] +
               [float(w["reference_low"] or 0), float(w["reference_high"] or 0)] for w in WINDOWS]
    return dict(traces=traces, scores=scores, regions=regions, pads=PADS, hop=HOP, rate=RATE,
                shifts={k: v["clock_offsets"] for k, v in SOURCES.items()},
                strikes=LABELS, turns=TURNS, windows=windows)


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
