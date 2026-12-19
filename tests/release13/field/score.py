"""Score archived field captures without requiring the private audio files."""

import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np

from capture import HERE, HOP, MODES, RATE, check, load, read, save

LABELS = read(HERE / "strikes.csv")
TURNS = read(HERE / "turns.csv")
DECAY = read(HERE / "harp-decay.csv")
ONSET = np.array([float(r["onset_s"]) for r in LABELS])
GUIDE = np.array([float(r["guide_hz"]) for r in LABELS])
REPEATS = np.array([bool(int(r["repeat"])) for r in LABELS])
DECAY_T = np.array([int(r["tick"]) / RATE for r in DECAY])
DECAY_HZ = np.array([float(r["guide_hz"]) for r in DECAY])
DECAY_OK = np.array([int(r["valid"]) for r in DECAY])
HOP_MS = HOP * 1000 / RATE
# The five main crops and related diagnostics use fixed reviewed video windows.
# The two 34 s subwindows are deliberately also scored as one complete interval.
WINDOWS = [
    ("K16", 16.37, 16.86, 90, 142),
    ("K28", 27.83, 28.83, 76, 143),
    ("K83", 83.40, 83.80, 2410, 2560),
    ("K112", 112.20, 112.62, 211, 228),
    ("K112-tail", 112.62, 114.59, 211, 228),
    ("H34", 33.65, 36.52, 975, 1080),
    ("H34-guide", 33.65, 35.30, 975, 1080),
    ("H34-tail", 35.30, 36.52, 975, 1080),
    ("H115", 114.68, 119.65, 82, 92),
    ("H120", 119.95, 122.76, 54, 61),
    ("H147", 146.60, 148.50, 85, 95),
    ("H155", 154.90, 158.30, 121, 137),
]
FIXED = {"H115": 174, "H120": 174, "H147": 180, "H155": 391}
# Only score fully observed attacks in the kalimba cuts.
CROP_EVENTS = {"K28": {75, 77, 78, 80}, "K112": {242, 243, 244, 245}}


def runs(mask):
    edges = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    lengths = edges[1::2] - edges[::2]
    return int(lengths.max(initial=0)), edges[::2][lengths >= 3]


def near(hz, f):
    return np.abs(1200 * np.log2(np.maximum(hz, .001) / f)) <= 50


def pct(values, p=50):
    v = [x for x in values if x != ""]
    return round(float(np.percentile(v, p)), 3) if v else ""


def event(t, y, i):
    r = LABELS[i]
    a, f, b = ONSET[i], GUIDE[i], float(r["next_s"])
    grace = 0 if i + 1 < len(LABELS) and REPEATS[i + 1] else .1
    pre, first, later, stop, end = np.searchsorted(
        t, [a - .1, a, a + .1, min(a + .5, b), min(a + .5, b + grace)])
    match = near(y[pre:end], f)
    before = runs(match[:first - pre])[0] >= 3
    longest, acquired = runs(match[first - pre:])
    good = match[first - pre:stop - pre]
    _, strict = runs(good)
    hz = y[first:stop]
    wrong = (hz > 0) & ~good
    prev = near(hz, GUIDE[i - 1]) & wrong if i and not REPEATS[i] else np.zeros_like(wrong)
    tail = prev[strict[0] + 3:] if len(strict) else prev[:0]
    held = False
    if not len(acquired) and stop > later:
        held = any(near(y[later:stop], GUIDE[j]).all()
                   for j in range(i - 1, max(i - 4, -1), -1))
    stable_ms = round(float((t[first + acquired[0] + 2] - a) * 1000), 4) if len(acquired) else ""
    return dict(strict=int(bool(len(strict))), hit=int(bool(len(acquired))), stable_ms=stable_ms,
                preexisting=int(before), held=int(held), reverted=int(runs(tail)[0] >= 3),
                frames=len(hz), good=int(good.sum()), previous=int(prev.sum()), wrong=int(wrong.sum()),
                blank=int((hz == 0).sum()), wrong_run=runs(wrong)[0], no_match_run=runs(~good)[0],
                brief=int(0 < longest < 3), blank_only=int(not y[first:end].any()))


def timing(t, h, turn):
    left, right = np.searchsorted(t, [float(turn["begin_s"]), float(turn["end_s"])])
    t, h = t[left:right], h[left:right]
    f, g = float(turn["from_hz"]), float(turn["to_hz"])
    midpoint = (f * g) ** .5
    width = abs(f - g) * 1.1
    in_band = (h >= min(f, g) - width) & (h <= max(f, g) + width)
    beyond = (h - midpoint) * np.sign(g - f) > 0
    _, hit = runs(in_band & beyond)
    delay, control_delay, turnback = "", "", 0
    if len(hit):
        delay = round((float(t[hit[0]]) - int(turn["cross_tick"]) / RATE) * 1000, 5)
        control_delay = round((float(t[hit[0]]) - int(turn["control_tick"]) / RATE) * 1000, 5)
        turnback = int(runs((in_band & ~beyond)[hit[0] + 3:])[0] >= 3)
    # A terminal guide is approximate. Report error and dropout separately.
    tail = h[-3:]
    terminal = round(float(1200 * np.log2(np.median(tail) / g)), 3) if (tail > 0).all() else ""
    return dict(crossed=int(bool(len(hit))), delay_ms=delay, early=int(delay != "" and delay < 0),
                timely=int(delay != "" and 0 <= delay < 500), late=int(delay != "" and delay >= 500),
                reversal=turnback, terminal_cents=terminal, control_delay_ms=control_delay,
                blank=int((h == 0).sum()),
                out_of_band=int(((h > 0) & ~in_band).sum()))


def window(t, h, spec):
    status = verdict(t, h, spec)
    check(len(status) > 0, f"Unobserved window {spec[0]}")
    suspect, good, previous, other, unknown, blank = (
        status == key for key in ("suspect", "good", "previous", "other", "unknown", "blank"))
    longest, locks = runs(suspect)
    _, stable = runs(good)
    after = stable[stable > locks[0]] if len(locks) else []
    recovery = round((int(after[0]) + 2 - int(locks[0])) * HOP_MS, 3) if len(after) else ""
    return dict(frames=len(status), affected=int(longest >= 3), suspect=int(suspect.sum()),
                good=int(good.sum()), previous=int(previous.sum()), other=int(other.sum()),
                unknown=int(unknown.sum()), blank=int(blank.sum()), longest=longest,
                blank_run=runs(blank)[0], recovery_ms=recovery,
                unresolved=int(bool(len(locks)) and not len(after)))


def identity(case):
    return dict(clip=case.clip, mode=case.mode, protocol=case.protocol,
                region=case.region, db=case.db, pad=case.pad)


def scores(traces):
    strikes, turns, windows = [], [], []
    for case, (t, h) in traces.items():
        group = identity(case)
        if case.clip == "2602":
            for i, r in enumerate(LABELS):
                if case.region != "all" and int(r["idx"]) not in CROP_EVENTS[case.region]:
                    continue
                strikes.append(dict(**group, idx=int(r["idx"]), note=r["note"], onset_s=r["onset_s"],
                                    repeat=int(r["repeat"]), fast=int(r["fast"]), exclude=int(r["exclude"]),
                                    **event(t, h, i)))
        elif case.region == "all":
            for r in TURNS:
                turns.append(dict(**group, turn=int(r["turn"]), begin_s=r["begin_s"], **timing(t, h, r)))
        for spec in WINDOWS:
            name = spec[0]
            if name.startswith("K") != (case.clip == "2602"):
                continue
            if case.region != "all" and name.split("-")[0] != case.region:
                continue
            windows.append(dict(**group, window=name, **window(t, h, spec)))
    return strikes, turns, windows


def pair(before, after, first_value):
    check(len(before) == len(after), "Missing paired scores")
    out = []
    for x, y in zip(before, after):
        fields = list(x)
        idx = fields.index(first_value)
        row = {k: x[k] for k in fields[:idx]}
        check(all(y[k] == v for k, v in row.items()), "Mismatched trial")
        for k in fields[idx:]:
            row[k + "_12"], row[k + "_13"] = x[k], y[k]
        out.append(row)
    return out


def groups(rows, extra=()):
    grouped = defaultdict(list)
    for row in rows:
        key = ("mode", "protocol", "region", "db") + tuple(extra)
        grouped[tuple(row[x] for x in key)].append(row)
    for values, rows_here in grouped.items():
        yield dict(zip(key, values)), rows_here


def stats(rows, cols):
    return {c + v: sum(r[c + v] for r in rows) for c in cols for v in ("_12", "_13")}


def changed(rows, field):
    return {name: sum(r[field + "_12"] == int(name == "lost") and
                      r[field + "_13"] == int(name == "gained") for r in rows)
            for name in ("gained", "lost")}


def distribution(rows, key, hits):
    out = {}
    for suffix in ("_12", "_13"):
        for both in (False, True):
            subset = [r for r in rows if r[hits + suffix] and
                      (not both or (r[hits + "_12"] and r[hits + "_13"]))]
            for p, label in ((50, "median"), (90, "p90"), (100, "max")):
                col = ("paired_" if both else "") + label + "_ms" + suffix
                out[col] = pct([r[key + suffix] for r in subset], p)
    return out


def strikes_summary(rows, by_label=False):
    result = []
    for info, group in groups(rows, ("idx", "note", "onset_s") if by_label else ()):
        segments = {"all": group}
        if not by_label and info["region"] == "all":
            segments.update(clear=[r for r in group if not r["exclude"]],
                            changes=[r for r in group if not r["repeat"]],
                            repeats=[r for r in group if r["repeat"]],
                            fast=[r for r in group if r["fast"]])
        for segment, subset in segments.items():
            row = dict(**info, subset=segment, trials=len(subset),
                       **stats(subset, ["strict", "hit", "preexisting", "held", "reverted", "brief",
                                        "blank_only", "frames", "good", "blank", "previous", "wrong"]),
                       **changed(subset, "strict"))
            same = [r for r in subset if r["strict_12"] and r["strict_13"]]
            delta = [r["stable_ms_13"] - r["stable_ms_12"] for r in same]
            row.update(slower_gt_hop=sum(d > HOP_MS + .001 for d in delta),
                       faster_gt_hop=sum(d < -HOP_MS - .001 for d in delta),
                       **distribution(subset, "stable_ms", "strict"))
            result.append(row)
    return result


def turns_summary(rows, by_turn=False):
    result = []
    for info, group in groups(rows, ("turn", "begin_s") if by_turn else ()):
        extra = {}
        for suffix in ("_12", "_13"):
            control = [r["control_delay_ms" + suffix] for r in group]
            extra["control_late" + suffix] = sum(n != "" and n >= 500 for n in control)
            extra["terminal_abs_median" + suffix] = pct(
                [abs(r["terminal_cents" + suffix]) for r in group if r["terminal_cents" + suffix] != ""])
        result.append(dict(**info, trials=len(group), **extra,
                           **stats(group, ["crossed", "timely", "late", "early", "reversal", "blank",
                                           "out_of_band"]),
                           **changed(group, "crossed"), **distribution(group, "delay_ms", "crossed")))
    return result


def windows_summary(rows):
    result = []
    for info, group in groups(rows, ("window",)):
        row = dict(**info, starts=len(group),
                   **stats(group, ["affected", "frames", "suspect", "good", "previous", "other",
                                   "unknown", "blank", "unresolved"]))
        for suffix in ("_12", "_13"):
            row["worst_run" + suffix] = max(r["longest" + suffix] for r in group)
            row["worst_blank" + suffix] = max(r["blank_run" + suffix] for r in group)
            row["recovery_median_ms" + suffix] = pct([r["recovery_ms" + suffix] for r in group])
        result.append(row)
    return result


def check_targets(attacks, by_note, motions, by_turn, bands):
    targets = []
    for idx, mode in enumerate(MODES):
        def emit(section, key, baseline, value, op, bound):
            passed = {">=": value >= bound, "<=": value <= bound,
                      "<": value < bound, ">": value > bound}[op]
            targets.append(dict(mode=mode, section=section, measure=key, reference=baseline,
                                candidate=value, rule=op, threshold=bound, met=int(passed)))

        def get(table, kind="full", **kwargs):
            found = [r for r in table if r["mode"] == mode and r["protocol"] == kind
                     and all(r[k] == v for k, v in kwargs.items())]
            check(len(found) == 1, f"Incorrect selection {mode} {kind} {kwargs}")
            return found[0]

        def measure(section, label, r, field, op, bound=None):
            base = r[field + "_12"]
            emit(section, label, base, r[field + "_13"], op, base if bound is None else bound)

        for subset in ("all", "clear", "changes", "fast"):
            measure("protection", "strict " + subset, get(attacks, subset=subset), "strict", ">=")
        measure("protection", "grace hits", get(attacks, subset="all"), "hit", ">=")

        r = get(bands, "fresh", window="K28")
        measure("A", "K28 crop suspect hops", r, "suspect", "<=", (173, 147)[idx])
        measure("A", "K28 crop affected starts", r, "affected", "<=", 4)
        group = [get(by_note, "fresh", idx=i) for i in (77, 78)]
        for note in group:
            measure("A", "K28 crop " + note["note"], note, "strict", ">=", 5)
        emit("A", "K28 crop E5 and G5 blank hops", sum(n["blank_12"] for n in group),
             sum(n["blank_13"] for n in group), "<=", (24, 67)[idx])
        group = [get(by_note, idx=i) for i in (210, 241)]
        emit("A", "A5 and B4 strict matches", sum(n["strict_12"] for n in group),
             sum(n["strict_13"] for n in group), ">=", 6)
        for note in group:
            measure("A", note["note"] + " recovered", note, "strict", ">=", 1)
        emit("protection", "next C6 and E5 strict matches lost", 0,
             sum(get(by_note, idx=i)["lost"] for i in (212, 242)), "<=", 0)

        r = get(bands, "fresh", window="H155")
        measure("B", "H155 crop suspect hops", r, "suspect", "<=", (134, 4)[idx])
        measure("B", "H155 crop affected starts", r, "affected", "<=", (3, 0)[idx])
        measure("B", "H155 crop guide hops", r, "good", ">=", (946, 1241)[idx])
        r = get(bands, window="H34")
        measure("C", "H34 suspect hops", r, "suspect", "<=", (146, 208)[idx])
        measure("C", "H34 longest high run", r, "worst_run", "<")
        measure("C", "H34 early guide hops", get(bands, window="H34-guide"), "good", ">")
        r = get(bands, window="K83")
        measure("C", "K83 suspect hops", r, "suspect", "<=", (55, 54)[idx])
        measure("C", "K83 guide hops", r, "good", ">=", 60)

        r = get(motions)
        measure("D", "crossings at least 500 ms late", r, "late", "<=", (13, 18)[idx])
        measure("D", "crossings within 500 ms", r, "timely", ">=", (272, 274)[idx])
        measure("protection", "total crossings", r, "crossed", ">=")
        emit("protection", "previously successful crossings lost", 0, r["lost"], "<=", 0)
        measure("protection", "paired crossing p90 ms", r, "paired_p90_ms", "<=")
        r = get(by_turn, turn=19)
        measure("D", "168 s crossings within 500 ms", r, "timely", ">=", 6)
        emit("protection", "168 s previous crossings lost", 0, r["lost"], "<=", 0)
    return targets


def verdict(t, h, spec):
    """Per-hop categories on the comparison clock for paired substitution checks."""
    name, start, stop, lo, hi = spec
    i, j = np.searchsorted(t, [start, stop])
    t, h = t[i:j], h[i:j]
    status = np.full(len(h), "other", dtype="<U8")
    if name.startswith("K"):
        idx = np.searchsorted(ONSET, t, "right") - 1
        status[~REPEATS[idx] & near(h, GUIDE[idx - 1])] = "previous"
        status[near(h, GUIDE[idx])] = "good"
    elif name.startswith("H34"):
        status[near(h, np.interp(t, DECAY_T, DECAY_HZ))] = "good"
        status[(t >= 35.30) | (np.interp(t, DECAY_T, DECAY_OK) < .99999)] = "unknown"
    else:
        status[near(h, FIXED[name])] = "good"
    status[(h >= lo) & (h <= hi)] = "suspect"
    status[h == 0] = "blank"
    return status


def substitutions(old, new):
    bins = ("good", "previous", "suspect", "other", "blank", "unknown")
    cases = defaultdict(list)
    for case in old:
        cases[(case.mode, case.protocol, case.region, case.db, case.clip)].append(case)
    for (mode, protocol, region, db, clip), subset in cases.items():
        for spec in WINDOWS:
            name = spec[0]
            if name.startswith("K") != (clip == "2602") or (
                    region != "all" and region != name.split("-")[0]):
                continue
            a = np.concatenate([verdict(*old[c], spec) for c in subset])
            b = np.concatenate([verdict(*new[c], spec) for c in subset])
            for origin in bins:
                mask = a == origin
                if mask.any():
                    yield dict(mode=mode, protocol=protocol, region=region, db=db, window=name,
                               source=origin, frames=int(mask.sum()),
                               **{f"to_{k}": int((b[mask] == k).sum()) for k in bins})


def differences(previous, current):
    for case, (t, ref) in previous.items():
        h = current[case][1]
        common = (ref > 0) & (h > 0)
        deviation = np.abs(1200 * np.log2(np.maximum(h, .001) / np.maximum(ref, .001)))
        changed = ~near(h, np.maximum(ref, .001))
        first = np.flatnonzero(ref != h)
        yield dict(**identity(case), hops=len(h),
                   first_diff_s=round(t[first[0]], 7) if len(first) else "",
                   changed=len(first), gained_voicing=int(((h > 0) & (ref == 0)).sum()),
                   lost_voicing=int(((ref > 0) & (h == 0)).sum()),
                   moved_gt_5c=int((common & (deviation > 5)).sum()),
                   moved_gt_50c=int((common & changed).sum()),
                   moved_gt_1100c=int((common & (deviation > 1100)).sum()))



def register_counts(t, h):
    """Conservative diagnostic on the 188-strike kalimba stream only."""
    idx = np.searchsorted(ONSET, t, "right") - 1
    valid = (idx >= 0) & (t < float(LABELS[-1]["next_s"]))
    age = t - ONSET[idx]
    current = near(h, GUIDE[idx])
    previous = np.zeros(len(t), dtype=bool)
    for lag in (1, 2, 3):
        previous |= (idx >= lag) & near(h, GUIDE[idx - lag])
    previous &= ~current
    # The entire labeled recording fits between approximately 260 and 1322 Hz.
    # Values outside the wider 240–1400 Hz range merit separate inspection.
    low = (h > 0) & (h < 240)
    high = h > 1400
    other = (h > 0) & ~(current | previous | low | high)
    categories = {"guide": current, "prior_three": previous, "other": other,
                  "below": low, "above": high, "blank": h == 0}
    check(np.all(sum(m.astype(int) for m in categories.values()) == 1), "Register classification")
    for name, mask in (("performance", valid), ("strict", valid & (age < .5)),
                       ("post100", valid & (age >= .1) & (age < .5))):
        row = {"frames": int(mask.sum())}
        for key, group in categories.items():
            row[key] = int((group & mask).sum())
        for key, group in (("below", low), ("above", high)):
            longest, starts = runs(group & mask)
            row[key + "_runs"] = len(starts)
            row[key + "_max"] = longest
        yield name, row


def registers(previous, current):
    detail = []
    for case, (t, h) in previous.items():
        if case.clip != "2602" or case.region != "all":
            continue
        for (section, a), (_, b) in zip(register_counts(t, h), register_counts(*current[case])):
            row = dict(**identity(case), subset=section)
            for k in a:
                row[k + "_12"], row[k + "_13"] = a[k], b[k]
            detail.append(row)
    totals = []
    for info, rows in groups(detail, ("subset",)):
        row = dict(**info, starts=len(rows))
        for k in rows[0]:
            if k.endswith(("_12", "_13")):
                row[k] = (max if "_max_" in k else sum)(r[k] for r in rows)
        totals.append(row)
    return detail, totals


def compare(old, new, out, panel):
    previous = load(old, panel)
    current = load(new, panel)
    for c in previous:
        check(np.array_equal(previous[c][0], current[c][0]), f"Mismatched clocks {c.key}")
    a, t, w = scores(previous)
    b, u, z = scores(current)
    events = pair(a, b, "strict")
    motions = pair(t, u, "crossed")
    windows = pair(w, z, "frames")
    paired = list(substitutions(previous, current))
    attacks = strikes_summary(events)
    labels = strikes_summary(events, True)
    motion = turns_summary(motions)
    turns = turns_summary(motions, True)
    bands = windows_summary(windows)
    detail, totals = registers(previous, current)
    tables = dict(register_detail=detail, register=totals, strikes=events, motions=motions, windows=windows, substitutions=paired,
                  differences=list(differences(previous, current)),
                  attacks=attacks, labels=labels, tuning=motion, turns=turns, bands=bands)
    if panel == "primary":
        targets = check_targets(attacks, labels, motion, turns, bands)
        tables["targets"] = targets
        for mode in MODES:
            for key in ("protection", "A", "B", "C", "D"):
                sub = [row for row in targets if row["mode"] == mode and row["section"] == key]
                print(mode, key, sum(x["met"] for x in sub), "/", len(sub))
    path = out / panel
    path.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        save(path / (name + ".csv"), table)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old", type=Path, required=True, help="Input prefix for v0.0.12")
    parser.add_argument("--new", type=Path, required=True, help="Input prefix for candidate")
    parser.add_argument("--out", type=Path, required=True, help="Destination for paired scores")
    parser.add_argument("--panel", choices=["primary", "stress", "all"], default="all")
    args = parser.parse_args()
    for item in (("primary", "stress") if args.panel == "all" else [args.panel]):
        compare(args.old, args.new, args.out, item)
