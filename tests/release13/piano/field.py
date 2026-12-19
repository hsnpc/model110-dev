"""Compare complete chromaharp and piano replays against the frozen v0.0.12 traces."""

import argparse
import csv
import itertools
from pathlib import Path
import sys

import numpy as np

DEV = Path(__file__).resolve().parents[3]
BASE = DEV / "validation/v012/field"
sys.path.insert(0, str(DEV / "tests/release11/field"))
import replay
import score

OLD, NEW = score.VERSIONS  # v010 and v011 column names inside the historical scorer.
HOP_MS = 1000 / score.FS
CLIPS = replay.recordings()
GROUPS = ("all212", "chromatic", "A0-B1", "C2-B5", "C6-C8", "F7-C8", "black", "c8_louder", "c8_weaker")


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def relabel(row):
    """Move the two historical score columns forward one release, once, on export."""
    return {k.replace("v011_", "v013_").replace("v010_", "v012_"): v for k, v in row.items()}


def check_prior(rows, name, identity):
    """Require row-level agreement with the original baseline, even on a subset."""
    def key(row):
        return tuple(str(row[k]) for k in identity)
    prior = {key(r): r for r in read_csv(BASE / name)}
    for r in rows:
        expected = prior[key(r)]
        for k, value in relabel(r).items():
            if k.startswith("v012_") and k != "v012_strict" and str(value) != expected[k]:
                raise ValueError(f"Archived score mismatch at {key(r)} {k}")


def event(t, pair, info, e):
    row = score.piano_pair(t, pair, info, e)
    onset, end, f = map(float, (e["onset_s"], e["next_s"], e["guide_hz"]))
    cut = score.region(t, onset, min(end, onset + 0.5))
    for v, y in zip(score.VERSIONS, pair):
        length, _ = score.run(score.close(y[cut], f))
        row[v + "_strict"] = int(length >= 3)
        if row[v + "_strict"] > row[v + "_hit"]:
            raise ValueError("A no-grace hit must also be a legacy hit")
    a, b = row[OLD + "_strict"], row[NEW + "_strict"]
    row.update(strict_lost=a * (1 - b), strict_gained=b * (1 - a),
               slower_gt_hop=int(row["delta_ms"] != "" and row["delta_ms"] > HOP_MS + .01))
    return row


def summary(keys, prefix):
    for row in score.piano_summary(keys, prefix):
        group = [r for r in keys if row["group"] in score.piano_groups(r)]
        for key in ("strict_gained", "strict_lost", OLD + "_strict", NEW + "_strict"):
            row[key] = sum(r[key] for r in group)
        for v in score.VERSIONS:
            if sum(row[v + "_" + k] for k in ("hit", "brief", "off_only", "blank_only")) != row["n"]:
                raise ValueError("Piano hit partition error")
            if sum(row[v + "_" + k] for k in ("near", "off", "blank")) != row[v + "_frames"]:
                raise ValueError("Piano frame partition error")
        if row[NEW + "_hit"] - row[OLD + "_hit"] != row["gained"] - row["lost"]:
            raise ValueError("Paired accounting error")
        yield row


def compare(src, out, combos, candidate="v013", quiet=False):
    log = (lambda *args: None) if quiet else print
    out.mkdir(exist_ok=True, parents=True)
    piano, windows, review = map(score.read, ("piano.csv", "windows.csv", "review.csv"))
    context = score.read("context.csv")
    if replay.digest(BASE / "v012.npz") != "0929faee299ab85e3574df10fd3c32865c9d8327a74d593ca9213e5c753b2ee6":
        raise ValueError("Unexpected v0.0.12 archive")
    streams, changes, keys, panels, checks, motion = [], [], [], [], [], []
    lines = {}
    for r in score.read("motion_lines.csv"):
        lines.setdefault((float(r["start_s"]), float(r["end_s"])), []).append(r)
    exploratory = read_csv(DEV / "tests/release12/field/exploratory.csv")
    tail = []
    previous = {r["trace"]: r for r in read_csv(BASE / "v012.csv")}
    manifest = read_csv(src / (candidate + ".csv"))
    traces = {r["trace"]: r for r in manifest}
    if len(traces) != len(manifest) or len({r["play_sha256"] for r in manifest}) != 1:
        raise ValueError("Ambiguous replay manifest")
    with np.load(BASE / "v012.npz", allow_pickle=False) as old, np.load(src / (candidate + ".npz"), allow_pickle=False) as new:
        if set(new.files) != set(traces):
            raise ValueError("Trace manifest and archive disagree")
        for clip, mode, pad in combos:
            key = f"{clip}-{mode}-{pad}"
            x, y = old[key], new[key]
            t = score.stamp(CLIPS, clip, pad, x)
            score.stamp(CLIPS, clip, pad, y)
            if len(t) != int(traces[key]["hops"]):
                raise ValueError(f"Bad hop count for {key}")
            info = dict(mode=mode, pad=pad)
            same = previous[key]["stdout_sha256"] == traces[key]["stdout_sha256"]
            if same and not np.array_equal(x, y):
                raise ValueError(f"Equivalent stdout and different Hz for {key}")
            streams.append({**info, "clip": clip, "hops": len(t), "stdout_equal": int(same),
                            "hz_changed": int((x != y).sum()),
                            "voiced_lost": int(((x > 0) & (y == 0)).sum()),
                            "voiced_added": int(((x == 0) & (y > 0)).sum())})
            changes.extend(score.differences(info, clip, t, x, y, windows + review + context + exploratory))
            if clip == "94":
                keys.extend(event(t, (x, y), info, e) for e in piano)
                continue
            if clip == "93":
                for v, hz in zip(("v012", "v013"), (x, y)):
                    motion.extend(score.motion_rows(t, hz, dict(stream=v, **info), lines))
            score.collect_windows(t, (x, y), [w for w in exploratory if w["clip"] == clip], info, tail)
            selected = [w for w in windows if w["clip"] == clip]
            if clip == "92" and mode == "standard":
                offset = float(CLIPS[clip]["audio_start_s"])
                if pad == 1792:
                    selected.append(score.diagnostic("decision_110", pad, 5945368, 2.6, 192, 974, offset))
                if pad == 0:
                    selected.append(score.diagnostic("decision_low", pad, 4053192, .8, 129.4, 43.15, offset))
            score.collect_windows(t, (x, y), selected, info, panels)
            score.collect_windows(t, (x, y), [w for w in review if w["clip"] == clip], info, checks)

    def save(name, rows, fields=None):
        score.save(out, name, [relabel(r) for r in rows], fields)

    save("streams.csv", streams)
    save("changes.csv", changes, ["mode", "pad", "clip", "type", "hops", "first_s", "end_s",
                                  "v012_median_hz", "v013_median_hz", "windows"])
    log(f"{len(streams)} streams, {sum(s['hops'] for s in streams)} hops, "
          f"{sum(s['hz_changed'] for s in streams)} changed Hz readings")
    if motion:
        save("motion.csv", motion)
    for label, rows in (("window", panels), ("review", checks), ("exploratory", tail)):
        if not rows:
            continue
        if label != "exploratory":
            check_prior(rows, label + "_pairs.csv", ("mode", "pad", "id"))
        for row in rows:
            for k in ("near", "off", "blank"):
                incoming = sum(row[c] for c in row if c.endswith("_to_" + k))
                outgoing = sum(row[c] for c in row if c.startswith(k + "_to_"))
                if row[NEW + "_" + k] - row[OLD + "_" + k] != incoming - outgoing:
                    raise ValueError(f"Broken paired partition for {row['id']}")
        totals = [r for m in score.MODES for r in score.breakdown([i for i in rows if i["mode"] == m])]
        save(label + "_pairs.csv", rows)
        save(label + "_summary.csv", totals)
        for r in totals:
            if r["panel"] in ("primary", "turn", "fourth", "fifth", "ringing_tail", "weak_decay"):
                log(r["mode"], r["panel"], *(f"{k} {r[OLD+'_'+k]}->{r[NEW+'_'+k]}"
                                                for k in ("near", "blank", "suspect", "flagged")))
    if keys:
        check_prior(keys, "piano_pairs.csv", ("mode", "pad", "onset_s"))
        totals, starts = [], []
        for mode in score.MODES:
            subset = [r for r in keys if r["mode"] == mode]
            totals.extend(summary(subset, dict(mode=mode)))
            for pad in sorted({r["pad"] for r in subset}):
                one = [r for r in subset if r["pad"] == pad]
                starts.extend(r for r in summary(one, dict(mode=mode, pad=pad)) if r["group"] in GROUPS)
        save("piano_pairs.csv", keys)
        save("piano_summary.csv", totals)
        save("per_start.csv", starts)
        audit = [r for r in keys if any(r[k] for k in ("lost", "gained", "slower_gt_hop", "strict_lost", "strict_gained"))]
        save("piano_audit.csv", audit, relabel(keys[0]).keys())
        for r in totals:
            if r["group"] in GROUPS:
                log(r["mode"], r["group"], f"{r[OLD+'_hit']}->{r[NEW+'_hit']}/{r['n']}",
                      f"+{r['gained']} -{r['lost']} delayed>hop {r['slower_gt_hop']}",
                      f"strict {r[OLD+'_strict']}->{r[NEW+'_strict']}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--play", type=Path, help="Existing tests/real/play.cpp executable")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--pcm", type=Path, help="Directory containing 92.f32, 93.f32 and 94.f32")
    source.add_argument("--video-dir", type=Path)
    source.add_argument("--rescore", type=Path, help="Directory containing v013.csv and v013.npz")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--jobs", type=int, default=3, choices=range(1, 10))
    p.add_argument("--clips", nargs="+", choices=CLIPS, default=list(CLIPS))
    p.add_argument("--modes", nargs="+", choices=score.MODES, default=score.MODES)
    p.add_argument("--pads", nargs="+", type=int, choices=score.PADS, default=score.PADS)
    a = p.parse_args()
    combos = list(itertools.product(a.clips, a.modes, a.pads))
    if len(set(combos)) != len(combos):
        p.error("Duplicate replay combination")
    if not a.rescore:
        if not a.play:
            p.error("--play is required to capture new traces")
        # Configure only this process's release11 driver, leaving the frozen scorer unchanged.
        replay.PADS, replay.MODES = a.pads, a.modes
        replay.recordings = lambda: {c: CLIPS[c] for c in a.clips}
        replay.replay(argparse.Namespace(**{**vars(a), "out": a.out / "v013", "traces": None}))
    compare(a.rescore or a.out, a.out, combos)


if __name__ == "__main__":
    main()
