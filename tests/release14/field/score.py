"""Score the v0.0.13 and v0.0.14 field archives without the original soundtracks."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from capture import CLIPS, HERE, HOP, MODES, RATE, check, load, read, save

LABELS = read(HERE / "strikes.csv")
TURNS = read(HERE / "turns.csv")
WINDOWS = read(HERE / "windows.csv")
ONSET = np.array([float(r["onset_s"]) for r in LABELS])
GUIDE = np.array([float(r["guide_hz"]) for r in LABELS])
REPEATS = np.array([bool(int(r["repeat"])) for r in LABELS])
HOP_MS = HOP * 1000 / RATE
VERSIONS = ("_13", "_14")


def runs(mask):
    edges = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    lengths = edges[1::2] - edges[::2]
    return lengths, edges[::2][lengths >= 3]


def longest(mask):
    return int(runs(mask)[0].max(initial=0))


def near(hz, f):
    return np.abs(1200 * np.log2(np.maximum(hz, .001) / f)) <= 50


def pct(values, p=50):
    v = [x for x in values if x != ""]
    return round(float(np.percentile(v, p)), 3) if v else ""


def strike(t, data, i):
    a, f = ONSET[i], GUIDE[i]
    stop = min(a + .5, float(LABELS[i]["next_s"]))
    pre, first, last = np.searchsorted(t, [a - .1, a, stop])
    before = longest(near(data[pre:first, 2], f)) >= 3
    hz = data[first:last, 2]
    good = near(hz, f)
    _, hits = runs(good)
    wrong = (hz > 0) & ~good
    previous = near(hz, GUIDE[i - 1]) & wrong if i and not REPEATS[i] else np.zeros_like(wrong)
    tail = previous[hits[0] + 3:] if len(hits) else previous[:0]
    stable_ms = round(float((t[first + hits[0] + 2] - a) * 1000), 4) if len(hits) else ""
    # The immediately preceding note is counted separately from the octave and divisor flags.
    other = wrong & ~previous
    octave = other & (near(hz, f * 2) | near(hz, f / 2))
    divisor = other & (near(hz, f / 3) | near(hz, f / 4))
    high = hz > 1400
    low = (hz > 0) & (hz < 240)
    lengths = np.r_[runs(high)[0], runs(low)[0]]
    check(hz.size, "Empty strike")
    return dict(strict=int(bool(len(hits))), stable_ms=stable_ms, preexisting=int(before),
                reverted=int(longest(tail) >= 3), frames=len(hz), good=int(good.sum()),
                previous=int(previous.sum()), wrong=int(wrong.sum()), blank=int((hz == 0).sum()),
                blank_only=int(not hz.any()), low=int(low.sum()), high=int(high.sum()),
                flash1=int(sum(lengths == 1)), flash2=int(sum(lengths == 2)),
                sustained=int(sum(lengths >= 3)), octave=int(longest(octave) >= 3),
                divisor=int(longest(divisor) >= 3))


def unbroken(hz, mask):
    # Require every adjacent pair within a run to be within 50 cents.
    best, current, last = 0, 0, 0.
    for f, ok in zip(hz, mask):
        current = 0 if not ok else (current + 1 if current and abs(np.log2(f / last)) <= 1 / 24 else 1)
        best = max(best, current)
        last = f
    return best


def classify(t, data, idx):
    a, f = ONSET[idx], GUIDE[idx]
    end = min(a + .5, float(LABELS[idx]["next_s"]))
    first, last = np.searchsorted(t, [a, end])
    h = data[first:last, 2]
    wrong = (h > 0) & ~near(h, f)
    if idx and not REPEATS[idx]:
        wrong &= ~near(h, GUIDE[idx - 1])
    masks = dict(up=wrong & near(h, 2 * f), down=wrong & near(h, f / 2),
                 third=wrong & near(h, f / 3), fourth=wrong & near(h, f / 4),
                 low=wrong & (h < 240), high=wrong & (h > 1400))
    return {key: int(unbroken(h, m) >= 3) for key, m in masks.items()}


def timeline(t, data, idx):
    a = ONSET[idx]
    b = min(a + .5, float(LABELS[idx]["next_s"]))
    h = data[(t >= a) & (t < b), 2]
    jumps = abs(np.diff(np.log2(np.maximum(.001, h)))) > 1 / 24
    edges = np.flatnonzero(np.r_[True, jumps, True])
    return " ".join(f"{np.median(h[l:r]):.1f}x{r-l}" for l, r in zip(edges, edges[1:]))


def timing(t, data, turn):
    left, right = np.searchsorted(t, [float(turn["begin_s"]), float(turn["end_s"])])
    t, h = t[left:right], data[left:right, 2]
    f, g = float(turn["from_hz"]), float(turn["to_hz"])
    midpoint = (f * g) ** .5
    width = abs(f - g) * 1.1
    in_band = (h >= min(f, g) - width) & (h <= max(f, g) + width)
    beyond = (h - midpoint) * np.sign(g - f) > 0
    _, hit = runs(in_band & beyond)
    delay, turnback = "", 0
    if len(hit):
        delay = round((float(t[hit[0]]) - int(turn["cross_tick"]) / RATE) * 1000, 5)
        turnback = int(longest((in_band & ~beyond)[hit[0] + 3:]) >= 3)
    tail = h[-3:]
    terminal = round(float(1200 * np.log2(np.median(tail) / g)), 3) if (tail > 0).all() else ""
    return dict(crossed=int(bool(len(hit))), delay_ms=delay, early=int(delay != "" and delay < 0),
                timely=int(delay != "" and 0 <= delay < 500), late=int(delay != "" and delay >= 500),
                reversal=turnback, terminal_cents=terminal, terminal_missing=int(terminal == ""),
                blank=int((h == 0).sum()), out_of_band=int(((h > 0) & ~in_band).sum()))


def region_status(t, data, spec):
    left, right = np.searchsorted(t, [float(spec["begin_s"]), float(spec["end_s"])])
    check(right > left, "Unavailable region " + spec["window"])
    h = data[left:right, 2]
    state = np.full(h.shape, "other", dtype="<U10")
    if spec["reference_low"]:
        state[(h >= float(spec["reference_low"])) & (h <= float(spec["reference_high"]))] = "reference"
    state[(h >= float(spec["suspect_low"])) & (h <= float(spec["suspect_high"]))] = "suspect"
    state[h == 0] = "blank"
    return state


def window(state):
    lengths, hits = runs(state == "suspect")
    return dict(frames=len(state), affected=int(bool(len(hits))), suspect=int((state == "suspect").sum()),
                flash1=int(sum(lengths == 1)), flash2=int(sum(lengths == 2)),
                reference=int((state == "reference").sum()), other=int((state == "other").sum()),
                blank=int((state == "blank").sum()), longest=int(lengths.max(initial=0)),
                blank_run=longest(state == "blank"))


def harmonic(data, order):
    # Divide each tracked partial by its order. The shared target is the published note target.
    f, goal, h = data[:, 2], data[:, 3], data[:, 5 + order] / order
    valid = (h > 0) & (f > 0) & (goal > 0)
    a, b = np.zeros(f.shape), np.zeros(h.shape)
    a[valid] = 1200 * np.log2(f[valid] / goal[valid])
    b[valid] = 1200 * np.log2(h[valid] / goal[valid])
    opposite = ((a > 3) & (b < -3)) | ((a < -3) & (b > 3))
    gap = abs(a - b) > 10
    return dict(frames=len(f), present=int(valid.sum()), opposite=int(opposite.sum()),
                gap10=int(gap.sum()), opposite_run=longest(opposite), gap10_run=longest(gap))


def pair(info, old, new):
    check(old.keys() == new.keys(), "Unpaired fields")
    row = info.copy()
    for k in old:
        row[k + "_13"], row[k + "_14"] = old[k], new[k]
    return row


def scores(old, new):
    check(old.keys() == new.keys(), "Unpaired traces")
    tables = defaultdict(list)
    for case, (t, a) in old.items():
        t2, b = new[case]
        check(np.array_equal(t, t2), "Unpaired trace clocks")
        group = vars(case)
        tables["differences"].append(dict(**group, hops=len(t),
            hz=int(sum(a[:, 2] != b[:, 2])), bands=int(sum((a[:, 6:] != b[:, 6:]).any(axis=1))),
            changed=int(sum((a != b).any(axis=1)))))
        if case.region == "all":
            for order in range(1, 5):
                tables["harmonics"].append(pair(dict(**group, order=order),
                    harmonic(a, order), harmonic(b, order)))
        # Hold inclusion fixed across pads. Keep a full hop at the crop end.
        begin, end = (-1., float("inf")) if case.region == "all" else CLIPS[case.region][1:]
        if case.clip == "2607":
            for i, r in enumerate(LABELS):
                duration = float(r["next_s"]) - ONSET[i]
                if ONSET[i] - .1 < begin + .01 or ONSET[i] + min(.5, duration) > end - HOP / RATE:
                    continue
                info = dict(**group, idx=int(r["idx"]), note=r["note"], onset_s=r["onset_s"],
                            repeat=int(r["repeat"]), fast=int(duration < .4), certain=int(r["certain"]))
                x, y = strike(t, a, i), strike(t, b, i)
                tables["strikes"].append(pair(info, x, y))
                if info["certain"] and not info["repeat"]:
                    old_flags, new_flags = classify(t, a, i), classify(t, b, i)
                    measure = pair(info, old_flags, new_flags)
                    for flag in old_flags:
                        measure["added_" + flag] = int(new_flags[flag] > old_flags[flag])
                        measure["removed_" + flag] = int(new_flags[flag] < old_flags[flag])
                    for name, src, dst in (("after", old_flags, new_flags), ("before", new_flags, old_flags)):
                        only = [k for k in src if dst[k] > src[k]]
                        measure[name + "_only"] = " ".join(only)
                    measure.update(strict_13=x["strict"], strict_14=y["strict"],
                                   trajectory_13=timeline(t, a, i), trajectory_14=timeline(t, b, i))
                    tables["register_detail"].append(measure)
        else:
            for r in TURNS:
                if float(r["begin_s"]) < begin + .01 or float(r["end_s"]) > end - HOP / RATE:
                    continue
                info = dict(**group, turn=int(r["turn"]), begin_s=r["begin_s"])
                tables["motions"].append(pair(info, timing(t, a, r), timing(t, b, r)))
        for spec in WINDOWS:
            if spec["window"].startswith("K") != (case.clip == "2607"):
                continue
            if case.region != "all" and spec["crop"] != case.region:
                continue
            left, right = region_status(t, a, spec), region_status(t, b, spec)
            info = dict(**group, window=spec["window"])
            tables["windows"].append(pair(info, window(left), window(right)))
            for (src, dst), n in sorted(Counter(zip(left, right)).items()):
                tables["substitutions"].append(dict(**info, source=src, result=dst, hops=n))
    return tables


def groups(rows, extra=()):
    keys = ("mode", "protocol", "region", "db") + extra
    grouped = defaultdict(list)
    for r in rows:
        grouped[tuple(r[k] for k in keys)].append(r)
    for values, chosen in grouped.items():
        yield dict(zip(keys, values)), chosen


def stats(rows, cols):
    return {c + v: sum(r[c + v] for r in rows) for c in cols for v in VERSIONS}


def changed(rows, field):
    return {name: sum(r[field + "_13"] == int(name == "lost") and
                      r[field + "_14"] == int(name == "gained") for r in rows)
            for name in ("gained", "lost")}


def distribution(rows, key, hits):
    out = {}
    same = [r for r in rows if r[hits + "_13"] and r[hits + "_14"]]
    for suffix in VERSIONS:
        for prefix, source in (("", rows), ("paired_", same)):
            subset = [r[key + suffix] for r in source if r[hits + suffix]]
            for p, label in ((50, "median"), (90, "p90")):
                out[prefix + label + "_ms" + suffix] = pct(subset, p)
    delta = [r[key + "_14"] - r[key + "_13"] for r in same]
    out.update(common=len(same), slower_gt_hop=sum(d > HOP_MS + .001 for d in delta),
               faster_gt_hop=sum(d < -HOP_MS - .001 for d in delta))
    return out


def attacks(rows, by_label=False):
    result = []
    for info, group in groups(rows, ("idx", "note", "onset_s") if by_label else ()):
        parts = {"all": group}
        if not by_label:
            clear = [r for r in group if r["certain"] and not r["repeat"]]
            parts.update(clear=clear, fast=[r for r in clear if r["fast"]],
                         repeat=[r for r in group if r["repeat"]],
                         uncertain=[r for r in group if not r["certain"]])
        for segment, subset in parts.items():
            if not subset:
                continue
            result.append(dict(**info, subset=segment, trials=len(subset),
                 **stats(subset, ["strict", "preexisting", "reverted", "blank_only",
                                  "frames", "good", "blank", "previous", "wrong", "low", "high",
                                  "flash1", "flash2", "sustained", "octave", "divisor"]),
                 **changed(subset, "strict"), **distribution(subset, "stable_ms", "strict")))
    return result


def tuning(rows, by_turn=False):
    result = []
    for info, group in groups(rows, ("turn", "begin_s") if by_turn else ()):
        extra = {}
        for suffix in VERSIONS:
            extra["terminal_abs_median" + suffix] = pct(
                [abs(r["terminal_cents" + suffix]) for r in group if r["terminal_cents" + suffix] != ""])
        result.append(dict(**info, trials=len(group), **extra,
                           **stats(group, ["crossed", "timely", "late", "early", "reversal", "blank",
                                           "terminal_missing", "out_of_band"]),
                           **changed(group, "timely"), **distribution(group, "delay_ms", "crossed")))
    return result


def bands(rows):
    result = []
    for info, group in groups(rows, ("window",)):
        row = dict(**info, starts=len(group),
                   **stats(group, ["affected", "frames", "suspect", "reference", "flash1", "flash2",
                                   "other", "blank"]))
        for suffix in VERSIONS:
            row["worst_run" + suffix] = max(r["longest" + suffix] for r in group)
            row["worst_blank" + suffix] = max(r["blank_run" + suffix] for r in group)
        result.append(row)
    return result


def strobe(rows):
    result = []
    for info, group in groups(rows, ("clip", "order")):
        row = dict(**info, starts=len(group), **stats(group, ["frames", "present", "opposite", "gap10"]))
        for suffix in VERSIONS:
            for field in ("opposite_run", "gap10_run"):
                row[field + suffix] = max(r[field + suffix] for r in group)
        result.append(row)
    return result


def register(rows):
    result = []
    flags = ["up", "down", "third", "fourth", "low", "high"]
    for info, group in groups(rows):
        row = dict(**info, starts=len(group), **stats(group, flags))
        for side in ("added_", "removed_"):
            for flag in flags:
                key = side + flag
                row[key] = sum(x[key] for x in group)
            for kind, names in (("octave", flags[:2]), ("divisor", flags[2:4]), ("outside", flags[4:])):
                row[side + kind] = sum(any(x[side + flag] for flag in names) for x in group)
        result.append(row)
    return result


def targets(tables):
    result = []
    for mode, n in zip(MODES[:3], (590, 600, 600)):
        def measure(name, row, field, rule, bound=None):
            ref = row[field + "_13"]
            candidate = row[field + "_14"]
            bound = ref if bound is None else bound
            success = candidate >= bound if rule == ">=" else candidate <= bound
            result.append(dict(mode=mode, measure=name, reference=ref, candidate=candidate,
                               rule=rule, threshold=bound, met=int(success)))

        def find(table, **filters):
            row, = [r for r in tables[table] if r["mode"] == mode and
                    all(r[k] == v for k, v in filters.items())]
            return row

        strikes = find("attacks", subset="clear")
        measure("Clear changes", strikes, "strict", ">=", n)
        measure("Blank hops", strikes, "blank", "<=")
        measure("Returns", strikes, "reverted", "<=")
        for number in (39, 47):
            measure(f"Strike {number}", find("labels", idx=number), "strict", ">=", 8)
        for number in (79, 80):
            lost = find("labels", idx=number)["lost"]
            measure(f"Lost starts at strike {number}", dict(lost_13=0, lost_14=lost), "lost", "<=")
        register_counts = find("register")
        for kind in ("octave", "divisor", "outside"):
            k = "added_" + kind
            measure("New " + kind + " flags", {k + "_13": 0, k + "_14": register_counts[k]}, k, "<=")
        turns = find("tuning")
        measure("Timely turns", turns, "timely", ">=")
        measure("All crossings", turns, "crossed", ">=")
        measure("Paired p90 ms", turns, "paired_p90_ms", "<=")
    return result


def compare(old, new, out, panel):
    tables = scores(load(old, panel), load(new, panel))
    tables["register"] = register(tables["register_detail"])
    tables["attacks"] = attacks(tables["strikes"])
    tables["labels"] = attacks(tables["strikes"], True)
    tables["tuning"] = tuning(tables["motions"])
    tables["turns"] = tuning(tables["motions"], True)
    tables["bands"] = bands(tables["windows"])
    tables["strobe"] = strobe(tables["harmonics"])
    if panel == "primary":
        tables["targets"] = targets(tables)
        print("Field targets met", sum(r["met"] for r in tables["targets"]), "/", len(tables["targets"]))
        for r in tables["attacks"]:
            if r["subset"] == "clear":
                print(r["mode"], r["strict_13"], "->", r["strict_14"], "of", r["trials"],
                      "gained", r["gained"], "lost", r["lost"])
    dest = out / panel
    dest.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        save(dest / (name + ".csv"), rows)
    return tables


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("old", "new", "out"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--panel", choices=["primary", "stress", "all"], default="all")
    opts = parser.parse_args()
    for panel in (("primary", "stress") if opts.panel == "all" else [opts.panel]):
        compare(opts.old, opts.new, opts.out, panel)
