"""Compare paired native Hz traces and tabulate independent phone observations."""

import argparse
import csv
from pathlib import Path

import numpy as np

from replay import HERE, HOP, RATE, MODES, PADS, recordings

FS = RATE / HOP
VERSIONS = ("v010", "v011")


def read(name):
    with (HERE / name).open(newline="") as f:
        return list(csv.DictReader(f))


def save(folder, name, rows, fields=None):
    with (folder / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields or rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def stamp(metadata, clip, pad, y):
    n = (int(metadata[clip]["pcm_bytes"]) // 4 + pad) // HOP
    if y.shape != (n,) or not np.isfinite(y).all() or np.any(y < 0):
        raise ValueError(f"Bad replay for {clip} +{pad}")
    return float(metadata[clip]["audio_start_s"]) + (HOP * np.arange(1, n + 1) - pad) / RATE


def region(t, start, end):
    i, j = np.searchsorted(t, [start, end])
    return slice(i, j)


def run(mask):
    edges = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    lengths = edges[1::2] - edges[::2]
    stable = edges[::2][lengths >= 3]
    return int(lengths.max(initial=0)), stable


def close(y, f):
    return np.abs(1200 * np.log2(np.maximum(y, 0.001) / f)) <= 50


def median(y):
    return round(float(np.median(y)), 5) if len(y) else ""


def describe(y):
    voiced = y[y > 0]
    return dict(n=len(y), blank=int((y == 0).sum()), median_hz=median(voiced),
                first_hz=median(voiced[:3]), last_hz=median(voiced[-3:]))


def window_stats(t, y, f, suspect, start):
    near = close(y, f)
    off = (y > 0) & ~near
    flag = close(y, suspect) if suspect else np.zeros(len(y), bool)
    if np.any(flag & ~off):
        raise ValueError("Suspect bin overlaps guide")
    longest, starts = run(flag)
    near_max, acquired = run(near)
    snap = float(t[acquired[0] + 2] - start) if len(acquired) else None
    recovery = ""
    if len(starts):
        later = acquired[acquired > starts[0]]
        recovery = (round(1000 * (t[later[0] + 2] - t[starts[0]]), 3)
                    if len(later) else "censored")
    voiced = y[y > 0]
    cents = 1200 * np.log2(voiced / f)
    return {**describe(y), "near": int(near.sum()), "off": int(off.sum()),
            "suspect": int(flag.sum()), "other": int((off & ~flag).sum()),
            "near_run": near_max, "suspect_run": longest, "flagged": int(longest >= 3),
            "first_stable_ms": round(1000 * snap, 3) if snap is not None else "",
            "recovery_ms": recovery, "median_cents": median(cents),
            "median_abs_cents": median(abs(cents))}


def switches(old, new, f):
    """Paired count of every change between near, off and blank."""
    def masks(y):
        good = close(y, f)
        return {"near": good, "off": ~good & (y > 0), "blank": y == 0}
    return {f"{a}_to_{b}": int((left & right).sum())
            for a, left in masks(old).items() for b, right in masks(new).items() if a != b}


def piano_stats(t, y, row):
    start, next_s, f = map(float, [row["onset_s"], row["next_s"], row["guide_hz"]])
    repeat = row["sequence"].startswith("c8_")
    stop = min(start + 0.5, next_s if repeat else next_s + 0.1)
    sl = region(t, start, stop)
    cut = y[sl]
    length, starts = run(close(cut, f))
    hit = int(length >= 3)
    state = "hit" if hit else "brief" if length else "off_only" if np.any(cut) else "blank_only"
    latency = round(1000 * (t[sl][starts[0] + 2] - start), 3) if hit else ""
    # Require a gap before the qualifying run to check for held values on repeated C8s.
    gap_hit = 0
    if hit:
        first = sl.start + starts[0]
        gap_hit = int(first >= 2 and not y[first - 2:first].any())
    # Keep the separate frame metric disjoint across attacks. Allow 100 ms to transition.
    seg = y[region(t, start + 0.10, min(start + 0.5, next_s))]
    return dict(state=state, hit=hit, after_gap=gap_hit, first_stable_ms=latency, near_run=length,
                frames=len(seg), near=int(close(seg, f).sum()), blank=int((seg == 0).sum()),
                off=int(((seg > 0) & ~close(seg, f)).sum()))


def piano_groups(row):
    seq = row["sequence"]
    if seq in ("up", "down"):
        m = int(row["midi"])
        band = ("A0-B1" if m < 36 else "C2-B5" if m < 84 else "C6-E7" if m < 101 else "F7-C8")
        return ["all212", "chromatic", seq, band] + (["C6-C8"] if m >= 84 else [])
    if seq == "black":
        return ["all212", seq]
    return [seq, "repeat_" + row["onset_s"]]


def add_prefix(prefix, values):
    return {prefix + "_" + k: v for k, v in values.items()}


def piano_pair(t, pair, info, row):
    old, new = [piano_stats(t, y, row) for y in pair]
    delta = ""
    if old["hit"] and new["hit"]:
        delta = round(new["first_stable_ms"] - old["first_stable_ms"], 3)
    return {**info, **row, **add_prefix("v010", old), **add_prefix("v011", new),
            "delta_ms": delta, "lost": old["hit"] * (1 - new["hit"]),
            "gained": new["hit"] * (1 - old["hit"])}


def piano_summary(events, prefix):
    output = []
    groups = {}
    for row in events:
        for group in piano_groups(row):
            groups.setdefault(group, []).append(row)
    for group, data in groups.items():
        total = {"group": group, "n": len(data)}
        if "mode" in prefix:
            total.update({k: sum(r[k] for r in data) for k in ("gained", "lost")})
            total["slower_gt_hop"] = sum(r["delta_ms"] != "" and r["delta_ms"] > 1000 / FS + .01
                                          for r in data)
        for ver in VERSIONS if "mode" in prefix else ("screen",):
            per_pad = {}
            for r in data:
                pad = r.get("pad", 0)
                per_pad[pad] = per_pad.get(pad, 0) + r[ver + "_hit"]
            counts = {k: sum(r[ver + "_" + k] for r in data)
                      for k in ("hit", "after_gap", "near", "off", "blank", "frames")}
            counts.update({k: sum(r[ver + "_state"] == k for r in data)
                           for k in ("brief", "off_only", "blank_only")})
            counts.update(low=min(per_pad.values()), high=max(per_pad.values()))
            total.update(add_prefix(ver, counts))
        output.append({**prefix, **total})
    return output


def collect_windows(t, pair, windows, info, output):
    for w in windows:
        a, b, f = map(float, [w["start_s"], w["end_s"], w["guide_hz"]])
        s = float(w["suspect_hz"] or 0)
        cut = region(t, a, b)
        traces = [y[cut] for y in pair]
        stats = {}
        for v, y in zip(VERSIONS if len(pair) == 2 else ["screen"], traces):
            stats.update(add_prefix(v, window_stats(t[cut], y, f, s, a)))
        if len(pair) == 2:
            stats.update(switches(*traces, f))
        output.append({**info, **w, **stats})


def breakdown(windows):
    rows = []
    groups = {}
    for row in windows:
        groups.setdefault(row["id"], []).append(row)
        if row["category"] == "primary":
            groups.setdefault("primary", []).append(row)
            if row["clip"] == "93":
                groups.setdefault("fourths", []).append(row)
    for label, group in groups.items():
        result = dict(mode=group[0]["mode"], panel=label, trials=len(group))
        for v in VERSIONS:
            total = {k: sum(r[v + "_" + k] for r in group)
                     for k in ("n", "near", "off", "blank", "suspect", "other", "flagged")}
            total["max_suspect_run"] = max(r[v + "_suspect_run"] for r in group)
            result.update(add_prefix(v, total))
        for k in group[0]:
            if "_to_" in k:
                result[k] = sum(r[k] for r in group)
        rows.append(result)
    return rows


def diagnostic(which, pad, start, duration, f, s, offset):
    a = offset + (start - pad) / RATE
    return dict(id=which, category="overlap_probe", clip="92", start_s=a, end_s=a + duration,
                guide_hz=f, suspect_hz=s)


def motion_rows(t, y, info, lines):
    for (a, b), group in lines.items():
        partials = {}
        for k in ("h1_hz", "h3_hz", "h4_hz"):
            observed = [float(r[k]) for r in group if r[k]]
            partials[k] = median(observed)
        sl = region(t, a, b)
        cut = y[sl]
        v = cut[cut > 0]
        difference = median(1200 * np.log2(v / partials["h1_hz"])) if partials["h1_hz"] else ""
        yield {**info, "start_s": a, "end_s": b, **partials, **describe(cut),
               "median_cents_vs_h1": difference}


def per_start(windows, events):
    primary = [w for w in windows if w["category"] == "primary"]
    for mode in MODES:
        for pad in PADS:
            group = [r for r in primary if r["mode"] == mode and r["pad"] == pad]
            keys = [r for r in events if r["mode"] == mode and r["pad"] == pad]
            row = dict(mode=mode, pad=pad)
            for v in VERSIONS:
                for k in ("n", "near", "off", "blank", "suspect", "flagged"):
                    row[f"{v}_harp_{k}"] = sum(r[f"{v}_{k}"] for r in group)
                for label in ("all212", "chromatic", "F7-C8", "black", "c8_louder", "c8_weaker"):
                    row[f"{v}_hits_{label}"] = sum(r[f"{v}_hit"] for r in keys
                                                    if label in piano_groups(r))
            yield row


def differences(info, clip, t, old, new, regions):
    """Disclose complete-stream pitch and voicing changes, even outside scoring."""
    both = (old > 0) & (new > 0)
    distinct = np.zeros(old.shape, bool)
    distinct[both] = ~close(old[both], new[both])
    labels = [("lost_voice", (old > 0) & (new == 0)),
              ("added_voice", (old == 0) & (new > 0)),
              ("pitch_shift", distinct)]
    for label, mask in labels:
        edges = np.flatnonzero(np.diff(np.r_[False, mask, False]))
        for i, j in zip(edges[::2], edges[1::2]):
            start, end = t[i], t[j - 1] + 1 / FS
            nearby = [w["id"] for w in regions
                      if w["clip"] == clip and start < float(w["end_s"]) and t[j-1] >= float(w["start_s"])]
            yield {**info, "clip": clip, "type": label, "hops": j - i,
                   "first_s": round(start, 6), "end_s": round(end, 6),
                   "v010_median_hz": median(old[i:j]), "v011_median_hz": median(new[i:j]),
                   "windows": " ".join(nearby)}


def compare(src, dest):
    meta = recordings()
    piano = read("piano.csv")
    windows = read("windows.csv")
    extra = read("context.csv")
    review = read("review.csv")
    secondary = []
    if len(piano) != 219 or len(windows) != 9:
        raise ValueError("Reference set changed")
    dest.mkdir(exist_ok=True, parents=True)
    screen_windows, screen_events, context, motion = [], [], [], []
    lines = {}
    for r in read("motion_lines.csv"):
        lines.setdefault((float(r["start_s"]), float(r["end_s"])), []).append(r)
    with np.load(HERE / "screen.npz", allow_pickle=False) as phone:
        for clip in meta:
            t, _, y = phone[clip].T
            collect_windows(t, [y], [w for w in windows if w["clip"] == clip], {}, screen_windows)
            for w in extra:
                if w["clip"] == clip:
                    sl = region(t, float(w["start_s"]), float(w["end_s"]))
                    context.append({"stream": "screen", "mode": "", "pad": "", **w, **describe(y[sl])})
            if clip == "93":
                motion.extend(motion_rows(t, y, dict(stream="screen", mode="", pad=""), lines))
            if clip == "94":
                for row in piano:
                    screen_events.append({**row, **add_prefix("screen", piano_stats(t, y, row))})
    save(dest, "screen_windows.csv", screen_windows)
    save(dest, "screen_piano.csv", screen_events)
    save(dest, "screen_summary.csv", piano_summary(screen_events, {}))

    panels, summaries, keys, hits, streams, changes = [], [], [], [], [], []
    with np.load(src / "v010.npz", allow_pickle=False) as old, np.load(src / "v011.npz", allow_pickle=False) as new:
        for mode in MODES:
            for pad in PADS:
                info = dict(mode=mode, pad=pad)
                for clip in meta:
                    key = f"{clip}-{mode}-{pad}"
                    x, y = old[key], new[key]
                    t = stamp(meta, clip, pad, x)
                    stamp(meta, clip, pad, y)
                    changes.extend(differences(info, clip, t, x, y, windows + extra + review))
                    collect_windows(t, [x, y], [w for w in review if w["clip"] == clip], info, secondary)
                    streams.append({**info, "clip": clip, "hops": len(t), "hz_changed": int((x != y).sum()),
                                    "voiced_lost": int(((x > 0) & (y == 0)).sum()),
                                    "voiced_added": int(((x == 0) & (y > 0)).sum())})
                    if clip == "93":
                        for v, trace in zip(VERSIONS, (x, y)):
                            motion.extend(motion_rows(t, trace, dict(stream=v, **info), lines))
                    if clip == "94":
                        keys.extend(piano_pair(t, [x, y], info, e) for e in piano)
                    selected = [w for w in windows if w["clip"] == clip]
                    if clip == "92" and mode == "standard":
                        off = float(meta[clip]["audio_start_s"])
                        if pad == 1792:
                            selected.append(diagnostic("decision_110", pad, 5945368, 2.6, 192, 974, off))
                        if pad == 0:
                            selected.append(diagnostic("decision_low", pad, 4053192, .8, 129.4, 43.15, off))
                    collect_windows(t, [x, y], selected, info, panels)
                    for w in extra:
                        if w["clip"] == clip:
                            sl = region(t, float(w["start_s"]), float(w["end_s"]))
                            for v, trace in zip(VERSIONS, (x, y)):
                                context.append(dict(stream=v, **info, **w, **describe(trace[sl])))
            summaries.extend(breakdown([r for r in panels if r["mode"] == mode]))
            hits.extend(piano_summary([r for r in keys if r["mode"] == mode], dict(mode=mode)))
    save(dest, "streams.csv", streams)
    save(dest, "changes.csv", changes, fields=["mode", "pad", "clip", "type", "hops", "first_s",
                                              "end_s", "v010_median_hz", "v011_median_hz", "windows"])
    save(dest, "per_start.csv", list(per_start(panels, keys)))
    save(dest, "motion.csv", motion)
    save(dest, "review_pairs.csv", secondary)
    save(dest, "review_summary.csv", [row for mode in MODES
                                      for row in breakdown([r for r in secondary if r["mode"] == mode])])
    save(dest, "context_summary.csv", context)
    save(dest, "window_pairs.csv", panels)
    save(dest, "window_summary.csv", summaries)
    save(dest, "piano_pairs.csv", keys)
    save(dest, "piano_summary.csv", hits)
    changed = [r for r in keys if r["lost"] or r["gained"] or r["delta_ms"] not in (0, "")
               or any(r["v011_" + k] != r["v010_" + k] for k in ("state", "after_gap", "near", "off", "blank", "near_run"))]
    save(dest, "piano_changes.csv", changed, fields=keys[0].keys())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src", type=Path, required=True, help="Directory with v010.npz and v011.npz")
    p.add_argument("--out", type=Path, required=True, help="Directory for scored CSV files")
    args = p.parse_args()
    compare(args.src, args.out)
