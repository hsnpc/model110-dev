"""Compare complete kalimba replays. Check all frozen labels and reference traces."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from replay import EXTRA, HERE, HOP, MODES, PADS, RATE, archive, digest, key, load, read, save, validate

HOP_MS = HOP * 1000 / RATE
FG = (70.401, 78.867, 82.936, 87.171)
WINDOWS = ((58.076, 58.900, 260, 1657), (72.212, 72.707, 329, 2105),
           (86.587, 86.897, 329, 2112))
LABELS = read(HERE / "attacks.csv")
ONSET = [float(r["onset_s"]) for r in LABELS]
GUIDE = [float(r["guide_hz"]) for r in LABELS]


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def runs(mask):
    edges = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    size = edges[1::2] - edges[::2]
    return int(size.max(initial=0)), edges[::2][size >= 3]


def near(x, hz):
    return np.abs(1200 * np.log2(np.maximum(x, .001) / hz)) <= 50


def latency(t, starts, onset):
    return round(float((t[starts[0] + 2] - onset) * 1000), 3) if len(starts) else ""


def info(i):
    r = LABELS[i]
    return dict(id=i, onset_s=ONSET[i], part=r["part"], note=r["note"],
                previous=LABELS[i - 1]["note"] if i else "", repeat=int(r["repeat"]),
                guide_hz=GUIDE[i], next_s=float(r["next_s"]))


def groups(r):
    yield "all"
    yield r["part"]
    if r["part"] in ("Up", "Down"):
        yield "scale"
    if r["repeat"]:
        yield "repeats"
    else:
        yield "changes"
        yield "fast" if r["next_s"] - r["onset_s"] < .4 else "slow"
    if r["note"] in ("C6", "D6", "E6"):
        yield "top"
    if r["note"] == "D4":
        yield "D4"
    a = r["onset_s"]
    if a in FG:
        yield "F4_G4"
    if a in (34.517, 74.266):
        yield "F4_G4_controls"
    if a == 23.447:
        yield "C5_C6"
    if a in (40.886, 52.076):
        yield "scale_" + r["note"]


def event(t, y, i):
    r, a, f = LABELS[i], ONSET[i], GUIDE[i]
    nxt = float(r["next_s"])
    grace = 0 if i + 1 < len(LABELS) and int(LABELS[i + 1]["repeat"]) else .1
    pre, first, later, stop, end = np.searchsorted(
        t, [a - .1, a, a + .1, min(a + .5, nxt), min(a + .5, nxt + grace)])
    match = near(y[pre:end], f)
    before = runs(match[:first - pre])[0] >= 3
    longest, acquired = runs(match[first - pre:])
    good = match[first - pre:stop - pre]
    _, strict = runs(good)
    voiced = y[first:stop] > 0
    wrong = voiced & ~good
    previous = near(y[first:stop], GUIDE[i - 1]) & wrong if i and not int(r["repeat"]) else np.zeros_like(wrong)
    # A reversion is a return to the immediately previous, distinct pitch.
    tail = previous[strict[0] + 3:] if len(strict) else previous[:0]
    after = y[later:stop]
    post = good[later - first:]
    stable = int(len(acquired) > 0)
    state = "hit" if stable else "brief" if longest else "off_only" if y[first:end].any() else "blank_only"
    prior = 0
    if not stable and len(after):
        for j in range(i - 1, max(i - 4, -1), -1):
            if near(after, GUIDE[j]).all():
                prior = i - j
                break
    return dict(state=state, hit=stable, strict=int(len(strict) > 0),
                first_stable_ms=latency(t[first:end], acquired, a),
                preexisting=int(before), hit_preexisting=int(stable and before),
                near_run=longest, wrong_run=runs(wrong)[0], prior_held=int(prior > 0),
                prior_distance=prior or "", previous_hops=int(previous.sum()),
                previous_run=runs(previous)[0], reverted=int(runs(tail)[0] >= 3),
                reversion_hops=int(tail.sum()),
                frames=len(after), near=int(post.sum()), off=int(((after > 0) & ~post).sum()),
                blank=int((after == 0).sum()), strict_frames=len(voiced), strict_near=int(good.sum()),
                strict_blank=int((~voiced).sum()), strict_wrong=int(wrong.sum()))


def partial(t, y, window):
    a, b, f, high = window
    i = ONSET.index(a)
    start, end = np.searchsorted(t, [a, b])
    hz = y[start:end]
    good, suspect, old = near(hz, f), near(hz, high), near(hz, GUIDE[i - 1])
    off = (hz > 0) & ~good
    flags = good.astype(int) + old.astype(int) + suspect.astype(int)
    check(np.all(flags <= 1), "Overlapping window bands")
    longest, bad = runs(suspect)
    _, correct = runs(good)
    return dict(frames=len(hz), near=int(good.sum()), suspect=int(suspect.sum()),
                previous=int(old.sum()), other=int((off & ~suspect & ~old).sum()),
                blank=int((hz == 0).sum()), suspect_runs=len(bad), flagged=int(len(bad) > 0),
                suspect_run=longest, wrong_run=runs(off)[0],
                first_stable_ms=latency(t[start:end], correct, a))


def range_stats(t, y, prefix, details):
    a, b = np.searchsorted(t, [ONSET[0], 95.650])
    hz = y[a:b]
    row = {"frames": len(hz)}
    for name, mask in (("high", hz > 1500), ("low", (hz > 0) & (hz < 240)), ("blank", hz == 0)):
        longest, starts = runs(mask)
        row.update({name: int(mask.sum()), name + "_runs": len(starts), name + "_run": longest})
        edges = np.flatnonzero(np.diff(np.r_[False, mask, False]))
        for i, j in zip(edges[::2], edges[1::2]):
            details.append(dict(**prefix, band=name, first_s=round(float(t[a + i]), 6),
                                last_s=round(float(t[a + j - 1]), 6), frames=j - i,
                                stable=int(j - i >= 3), median_hz=round(float(np.median(hz[i:j])), 3)))
    return row


def review_cases(t, y):
    """Exploratory review prompted by intermediate builds. No target changes."""
    intervals = (
        (7.417, 7.737, "low_7", 0),
        (25.400, 25.982, "low_tail", 41),
        (25.982, 26.200, "low_next", 41),
        (78.582, 78.867, "F4_a", 2223),
        (82.591, 82.936, "F4_b", 2223),
        (86.897, 87.171, "F4_c", 2223),
    )
    for a, b, name, f in intervals:
        i = ONSET.index(a) if a != 25.400 else ONSET.index(24.962)
        start, end = np.searchsorted(t, [a, b])
        hz = y[start:end]
        good = near(hz, GUIDE[i])
        low, high = (hz > 0) & (hz < 240), hz > 1500
        selected = near(hz, f) if f else low
        previous = near(hz, GUIDE[i - 1]) & ~good
        yield dict(case=name, start_s=a, end_s=b, guide_hz=GUIDE[i], alternative_hz=f or "",
                   frames=len(hz), near=int(good.sum()), blank=int((hz == 0).sum()),
                   low=int(low.sum()), high=int(high.sum()), previous=int(previous.sum()),
                   suspect=int(selected.sum()), suspect_run=runs(selected)[0],
                   near_run=runs(good)[0])


def fine_errors(t, before, after):
    """Compare disjoint sustained measurements on the same samples."""
    blocks = []
    for i, row in enumerate(LABELS):
        a = ONSET[i]
        lo, hi = np.searchsorted(t, [a + .1, min(a + .5, float(row["next_s"]))])
        pair = np.column_stack((before[lo:hi], after[lo:hi]))
        blocks.append(np.abs(1200 * np.log2(np.maximum(pair, .001) / GUIDE[i])))
    return np.vstack(blocks)


def fine_summary(errors):
    matched = (errors <= 50).all(axis=1)
    out = {"frames": len(errors), "matched": int(matched.sum())}
    for k, v in enumerate(("v011", "v012")):
        values = errors[:, k]
        out.update(merged(v, dict(within_5c=int((values <= 5).sum()),
                                  within_15c=int((values <= 15).sum()),
                                  within_50c=int((values <= 50).sum()),
                                  matched_p50_c=percentile(values[matched].tolist(), 50),
                                  matched_p90_c=percentile(values[matched].tolist(), 90))))
    return out


def boundary(t, y, target_hz):
    """Separate physical pitch accuracy from chromatic target hysteresis."""
    values = []
    for i, label in enumerate(LABELS):
        if label["note"] != "D4":
            continue
        a = ONSET[i]
        start, end = np.searchsorted(t, [a, min(a + .5, float(label["next_s"]))])
        hz, target = y[start:end], target_hz[start:end]
        good = near(hz, GUIDE[i])
        d4 = abs(target - 293.665) < .1
        eb4 = abs(target - 311.127) < .1
        played = hz[good]
        values.append(dict(onset_s=a, guide_hz=GUIDE[i], frames=len(hz), near=int(good.sum()),
                           target_d4=int((good & d4).sum()), target_eb4=int((good & eb4).sum()),
                           target_other=int((good & ~d4 & ~eb4).sum()),
                           above_midpoint=int((played >= 440 * 2 ** ((62.5 - 69) / 12)).sum()),
                           median_hz=round(float(np.median(played)), 3) if len(played) else ""))
    return values


def screen_probes(t, y, screen_runs):
    """Replay each out-of-band screen observation with 150 ms on either side."""
    results = []
    for r in screen_runs:
        if r["band"] == "blank":
            continue
        a, b = r["first_s"] - .15, r["last_s"] + .025 + .15
        start, end = np.searchsorted(t, [a, b])
        flags = near(y[start:end], r["median_hz"])
        longest, stable = runs(flags)
        results.append(dict(screen_s=r["first_s"], screen_hz=r["median_hz"],
                            screen_frames=r["frames"], band=r["band"],
                            suspect=int(flags.sum()), suspect_run=longest, flagged=int(len(stable) > 0)))
    return results


def merged(prefix, stats):
    return {prefix + "_" + k: v for k, v in stats.items()}


def compare(base, candidate):
    delta = ""
    if base["hit"] and candidate["hit"]:
        delta = round(candidate["first_stable_ms"] - base["first_stable_ms"], 3)
    return dict(gained=int(candidate["hit"] > base["hit"]), lost=int(candidate["hit"] < base["hit"]),
                strict_gained=int(candidate["strict"] > base["strict"]),
                strict_lost=int(candidate["strict"] < base["strict"]), delta_ms=delta,
                slower_gt_hop=int(delta != "" and delta > HOP_MS + .001),
                **merged("v011", base), **merged("v012", candidate))


def percentile(values, pct):
    return round(float(np.percentile(values, pct)), 3) if values else ""


def aggregate(rows, prefix, kind):
    fields = {
        "event": ("hit", "strict", "preexisting", "hit_preexisting", "prior_held",
                  "previous_hops", "reverted", "reversion_hops", "frames", "near", "off", "blank",
                  "strict_frames", "strict_near", "strict_wrong", "strict_blank"),
        "window": ("frames", "near", "previous", "suspect", "other", "blank",
                   "flagged", "suspect_runs"),
        "range": ("frames", "high", "low", "blank", "high_runs", "low_runs", "blank_runs"),
    }[kind]
    maxima = {"event": ("wrong_run", "previous_run"), "window": ("suspect_run", "wrong_run"),
              "range": ("high_run", "low_run", "blank_run")}[kind]
    stats = {k: sum(r[prefix + k] for r in rows) for k in fields}
    stats.update({k: max(r[prefix + k] for r in rows) for k in maxima})
    if kind == "event":
        starts = Counter()
        hits = [r[prefix + "first_stable_ms"] for r in rows if r[prefix + "hit"]]
        for row in rows:
            starts[row.get("pad", 0)] += row[prefix + "hit"]
        step = HOP_MS if prefix else 25
        stats.update(misses=len(rows) - len(hits), worst_start=min(starts.values()),
                     previous_mean_ms=round(step * stats["previous_hops"] / len(rows), 3),
                     previous_max_ms=round(step * stats["previous_run"], 3),
                     wrong_max_ms=round(step * stats["wrong_run"], 3),
                     best_start=max(starts.values()), p50_ms=percentile(hits, 50),
                     p90_ms=percentile(hits, 90),
                     coverage_pct=round(100 * stats["near"] / stats["frames"], 3),
                     **{k: sum(r[prefix + "state"] == k for r in rows)
                        for k in ("blank_only", "brief", "off_only")})
    return stats


def paired(rows, kind="event"):
    result = {"n": len(rows)}
    if kind == "event":
        deltas = [r["delta_ms"] for r in rows if r["delta_ms"] != ""]
        result.update({f: sum(r[f] for r in rows) for f in
                       ("gained", "lost", "strict_gained", "strict_lost", "slower_gt_hop")})
        result.update(matched=len(deltas), delta_p50_ms=percentile(deltas, 50),
                      delta_p90_ms=percentile(deltas, 90))
    for ver in ("v011", "v012"):
        result.update(merged(ver, aggregate(rows, ver + "_", kind)))
    return result


def bucket(rows):
    result = defaultdict(list)
    for row in rows:
        for g in groups(row):
            result[g].append(row)
    return result


def screen(out):
    t, target, y = np.loadtxt(HERE / "screen.csv", delimiter=",", skiprows=1).T
    check(np.array_equal((np.arange(3877) + .5) / 40, t), "Screen sampling mismatch")
    rows = [{**info(i), **event(t, y, i)} for i in range(len(LABELS))]
    summary = [dict(group=k, n=len(v), **aggregate(v, "", "event")) for k, v in bucket(rows).items()]
    details = []
    range_stats(t, y, {}, details)
    check(sum(r["hit"] for r in rows) == 117 and sum(r["prior_held"] for r in rows) == 24
          and sum(r["prior_distance"] == 1 for r in rows) == 20
          and sum(r["band"] != "blank" for r in details) == 15, "Screen baseline changed")
    save(out / "screen_events.csv", rows)
    save(out / "screen_summary.csv", summary)
    save(out / "screen_runs.csv", details)
    save(out / "screen_d4.csv", boundary(t, y, target))
    save(out / "screen_windows.csv", [dict(onset_s=w[0], **partial(t, y, w)) for w in WINDOWS])
    return details


def check_stages(pairs):
    frozen = read(HERE / "v011_stages.csv")
    check(len(frozen) == len(pairs) == 2628, "Missing diagnostic rows")
    counts = Counter()
    for probe, row in zip(frozen, pairs):
        check((probe["mode"], int(probe["pad"]), int(probe["i"]), float(probe["t"])) ==
              (row["mode"], row["pad"], row["id"], row["onset_s"]), "Probe order mismatch")
        for field in ("state", "hit", "first_stable_ms", "near_run", "frames", "near", "blank", "off"):
            check(probe[field] == str(row["v011_" + field]), f"Probe disagreement on {field}")
        counts[row["mode"], probe["cause"]] += 1
    for mode, expected in zip(MODES, [(134, 29, 64, 19), (158, 19, 68, 27)]):
        check(tuple(counts[mode, k] for k in ("rejected", "lost", "hmm", "winnerOrOutput"))
              == expected, "Incorrect v0.0.11 miss attribution")


def targets(mode, summary, attacks, windows):
    g = {r["group"]: r for r in summary}
    w = windows[0]
    j = int(mode == "strong")
    expected = [(1068, 988, 194, 279, 201, 30, 296, 299, 244, 0, 133, 83, 83),
                (1042, 957, 224, 260, 180, 27, 287, 303, 233, 6, 129, 81, 93)][j]
    seen = (g["all"]["v011_hit"], g["all"]["v011_strict"], g["all"]["v011_prior_held"],
            g["fast"]["v011_hit"], g["fast"]["v011_strict"], g["fast"]["v011_worst_start"],
            g["scale"]["v011_hit"], w["v011_suspect"], w["v011_near"], w["v011_blank"],
            *(r["v011_suspect"] for r in windows[1:]))
    check(seen == expected and w["v011_frames"] == 615 and g["fast"]["n"] == 441
          and g["all"]["n"] == 1314 and g["F4_G4"]["v011_hit"] == g["C5_C6"]["v011_hit"] == 0,
          f"Baseline disagreement for {mode}, saw {seen}")
    result = []

    def target(tag, r, metric, limit, upper=False):
        x = r["v012_" + metric]
        result.append(dict(mode=mode, group=tag, metric=metric, baseline=r["v011_" + metric],
                           candidate=x, rule="max" if upper else "min", threshold=limit,
                           met=int(x <= limit if upper else x >= limit)))

    target("F4_G4", g["F4_G4"], "hit", 27)
    for a in FG:
        target(f"F4_G4_{a}", attacks[ONSET.index(a)], "hit", 5)
    target("fast", g["fast"], "strict", expected[4] + 45)
    target("fast", g["fast"], "hit", expected[3] + 1)
    target("fast", g["fast"], "worst_start", expected[5])
    target("all", g["all"], "hit", (1118, 1097)[j])
    target("scale", g["scale"], "hit", expected[6])
    for name in ("scale_A5", "scale_C5"):
        target(name, g[name], "hit", g[name]["v011_hit"] + 1)
    target("windows", w, "suspect", (149, 151)[j], True)
    target("windows", w, "near", expected[8] + 1)
    target("windows", w, "blank", expected[9], True)
    target("C5_C6", g["C5_C6"], "hit", 6)
    return result


def compare_replays(out, base, candidate, pads, screen_runs):
    tables = defaultdict(list)
    for mode in MODES:
        pairs, windows, streams, errors = [], [], [], []
        for pad in pads:
            name = key(mode, pad)
            t, old = validate(base[name], pad)
            _, new = validate(candidate[name], pad)
            identity = dict(mode=mode, pad=pad)
            errors.append(fine_errors(t, old, new))
            tables["fine_pitch"].append(dict(**identity, **fine_summary(errors[-1])))
            run = [{**identity, **info(i), **compare(event(t, old, i), event(t, new, i))}
                   for i in range(len(LABELS))]
            for group, rows in bucket(run).items():
                tables["per_start"].append(dict(**identity, group=group, **paired(rows)))
            pairs.extend(run)
            for w in WINDOWS:
                a, b, good, high = w
                start, end = np.searchsorted(t, [a, b])
                was = near(old[start:end], high)
                now = new[start:end]
                current = near(now, high)
                prev = near(now, GUIDE[ONSET.index(a) - 1])
                other = (now > 0) & ~prev & ~current & ~near(now, good)
                windows.append(dict(**identity, start_s=a, end_s=b, guide_hz=good, suspect_hz=high,
                                    **merged("v011", partial(t, old, w)),
                                    **merged("v012", partial(t, new, w)),
                                    suspect_to_near=int((was & near(now, good)).sum()),
                                    suspect_to_previous=int((was & prev).sum()),
                                    suspect_to_other=int((was & other).sum()),
                                    suspect_to_blank=int((was & (now == 0)).sum()),
                                    newly_suspect=int((~was & current).sum())))
            stats = {}
            for ver, hz in (("v011", old), ("v012", new)):
                stats.update(merged(ver, range_stats(t, hz, dict(**identity, version=ver),
                                                    tables["runs"])))
                array = base[name] if ver == "v011" else candidate[name]
                for row in boundary(t, hz, array[:, 3]):
                    tables["d4"].append(dict(**identity, version=ver, **row))
                for row in review_cases(t, hz):
                    tables["exploratory"].append(dict(**identity, version=ver, **row))
                for row in screen_probes(t, hz, screen_runs):
                    tables["screen_probes"].append(dict(**identity, version=ver, **row))
            streams.append(dict(**identity, **stats))
            i, j = np.searchsorted(t, [ONSET[0], 95.650])

            def band(hz):
                cut = hz[i:j]
                return np.select([cut == 0, cut < 240, cut > 1500], [0, 1, 3], default=2)

            before, after = band(old), band(new)
            names = ["blank", "low", "in_range", "high"]
            for source, src in enumerate(names):
                for destination, dst in enumerate(names):
                    count = int(((before == source) & (after == destination)).sum())
                    tables["range_changes"].append(dict(**identity, source=src, candidate=dst,
                                                        frames=count))
        tables["fine_pitch"].append(dict(mode=mode, pad="all", **fine_summary(np.vstack(errors))))
        summary = [dict(mode=mode, group=g, **paired(rows)) for g, rows in bucket(pairs).items()]
        attacks = [dict(mode=mode, **info(i), **paired(pairs[i::len(LABELS)]))
                   for i in range(len(LABELS))]
        window_summary = []
        for start in ["all"] + [w[0] for w in WINDOWS]:
            rows = [r for r in windows if start == "all" or r["start_s"] == start]
            sums = {k: sum(r[k] for r in rows) for k in
                    ("suspect_to_near", "suspect_to_previous", "suspect_to_other", "suspect_to_blank", "newly_suspect")}
            window_summary.append(dict(mode=mode, start_s=start, **paired(rows, "window"), **sums))
        tables["event_pairs"].extend(pairs)
        tables["event_summary"].extend(summary)
        tables["by_attack"].extend(attacks)
        tables["window_pairs"].extend(windows)
        tables["window_summary"].extend(window_summary)
        tables["range_pairs"].extend(streams)
        tables["range_summary"].append(dict(mode=mode, **paired(streams, "range")))
        if pads == PADS:
            tables["targets"].extend(targets(mode, summary, attacks, window_summary))
        print(f"{mode}, {len(pads)} starts. Baseline to candidate")
        for row in summary:
            if row["group"] in ("all", "fast", "scale", "F4_G4", "C5_C6", "top"):
                print(f"  {row['group']:<7} n={row['n']:4d} hits {row['v011_hit']:4d} -> "
                      f"{row['v012_hit']:4d} (+{row['gained']} -{row['lost']}), strict "
                      f"{row['v011_strict']} -> {row['v012_strict']} "
                      f"(+{row['strict_gained']} -{row['strict_lost']})")
        w = window_summary[0]
        print("  windows", *(f"{k} {w['v011_' + k]} -> {w['v012_' + k]}"
                             for k in ("suspect", "near", "previous", "other", "blank")))
    if pads == PADS:
        check_stages(tables["event_pairs"])
    for name, rows in tables.items():
        save(out / (name + ".csv"), rows)
    save(out / "regressions.csv", [r for r in tables["event_pairs"] if
         r["lost"] or r["strict_lost"] or r["slower_gt_hop"] or
         r["v012_reverted"] > r["v011_reverted"]], tables["event_pairs"][0].keys())


def main(args):
    for line in (HERE / "frozen.sha256").read_text().splitlines():
        hash_, path = line.split()
        check(digest(HERE / path) == hash_, "Frozen input mismatch for " + path)
    check(len(LABELS) == 146 and sum(int(r["repeat"]) for r in LABELS) == 20,
          "Label count mismatch")
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    if args.extra and args.src:
        raise ValueError("--extra is only needed with --candidate")
    screen_runs = screen(out)
    for pads, tag in [(PADS, ""), (EXTRA, "_extra")]:
        if tag and not (args.extra or (args.src and (args.src / "v012_extra.npz").exists())):
            continue
        base = load(HERE / ("v011" + tag), pads)
        if args.src:
            candidate = load(args.src / ("v012" + tag), pads)
        else:
            path = args.extra if tag else args.candidate
            if args.play and (path / "play.sha256").exists():
                check(digest(args.play) == (path / "play.sha256").read_text().strip(),
                      "Driver mismatch")
            archive(path, out / ("v012" + tag), pads, args.play)
            candidate = load(out / ("v012" + tag), pads)
        target = out / "extra" if tag else out
        target.mkdir(parents=True, exist_ok=True)
        compare_replays(target, base, candidate, pads, screen_runs)
    print("Verified baseline, stage annotations, phone observations and native trace digests.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--candidate", type=Path, help="Directory of eighteen play CSVs")
    source.add_argument("--src", type=Path, help="Recheck previously archived candidate traces")
    parser.add_argument("--extra", type=Path, help="Directory of four additional sub-block CSVs")
    parser.add_argument("--play", type=Path, help="Record the executable digest for new traces")
    parser.add_argument("--out", type=Path, required=True)
    main(parser.parse_args())
