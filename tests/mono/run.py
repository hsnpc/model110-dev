#!/usr/bin/env python3
"""Compile a host-side driver and score a prebuilt MODEL110 native library."""

import argparse
import csv
import io
import math
import os
from pathlib import Path
import statistics
import subprocess
import tempfile
import time
from collections import defaultdict


HERE = Path(__file__).resolve().parent
DEFAULT_APP = HERE.parents[2] / "InstrumentTuner110_Android"
# Predefined acceptance limits, per independent trial, in elapsed audio time.
# Fields are maximum first correct ms and minimum run of consecutive correct frames.
GUARDS = {
    "weak_start": (150, 3), "quiet_room": (150, 3), "boundary": (150, 6),
    "upper_root": (150, 6), "lower_root": (150, 6), "phase": (200, 25),
    "phase_motion": (200, 25),
    "hold": (200, 30), "turn": (200, 30), "subbass": (500, 25),
    "bass_control": (220, 25),
}
DIAGNOSTIC = {"mixed", "parallel", "thump", "knock", "sparse_hold", "sparse_turn",
              "two_strings", "sparse_bass"}


def build_and_run(args, cpp):
    core = args.core_lib.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="mono-daily-") as tmp:
        exe = Path(tmp) / ("daily.exe" if os.name == "nt" else "daily")
        subprocess.run([args.cxx, "-std=c++17", "-O2", "-Wall", "-Wextra",
                        "-I", str(cpp), str(HERE / "daily.cpp"), str(core),
                        "-o", str(exe)], check=True)
        return subprocess.run([str(exe)], stdout=subprocess.PIPE,
                              text=True, check=True).stdout


def scoring_window(group):
    if group in {"turn", "sparse_turn"}:
        return 1350, 1650
    if group in {"hold", "sparse_hold", "two_strings"}:
        return 450, 2200
    if group in {"phase", "phase_motion", "subbass", "bass_control", "sparse_bass"}:
        return 600, 1400
    if group in {"knock", "thump"}:
        return 0, 800
    if group in {"weak_start", "quiet_room", "parallel"}:
        return 0, 250
    return 0, 300


def evaluate(key, frames):
    group, case, mode, sr = key
    start, end = scoring_window(group)
    hit = miss = wrong = down = down2 = up = streak = best = 0
    late_hit = late_miss = late_wrong = 0
    first = first_ok = settled = None
    errors, phase_steps, phase_residuals = [], [], []
    last_phase = None
    run = 0
    limit = 50 if group in {"weak_start", "quiet_room", "parallel"} else 35
    for f in frames:
        t = float(f["ms"])
        error = None
        if f["tracked"] == "1":
            if first is None:
                first = t
            error = 1200 * math.log2(float(f["hz"]) / float(f["base_hz"])) - float(f["offset_c"])
        correct = error is not None and abs(error) <= limit
        if correct:
            if first_ok is None:
                first_ok = t
            hit += 1
            streak += 1
            best = max(streak, best)
        else:
            streak = 0
            if error is None:
                miss += 1
            else:
                wrong += 1
                up += abs(error - 1200) <= limit
                down += abs(error + 1200) <= limit
                down2 += abs(error + 2400) <= limit
        if group in {"turn", "sparse_turn"} and t >= 1150:
            run = run + 1 if correct and abs(error) <= .5 else 0
            if run == 3 and settled is None:
                settled = t - 1150
        if not start <= t <= end:
            continue
        if correct:
            late_hit += 1
        elif error is None:
            late_miss += 1
        else:
            late_wrong += 1
        if error is not None:
            errors.append(abs(error))
        if group in {"phase", "phase_motion"}:
            phase = float(f["phase_rad"]) if correct and f["phase_ok"] == "1" else None
            if phase is not None and last_phase is not None:
                prior, prior_t = last_phase
                step = math.remainder(phase - prior, math.tau)
                expected = math.tau * (float(f["base_hz"]) - 440.) * (t - prior_t) / 1000
                phase_steps.append(abs(step))
                phase_residuals.append(abs(math.remainder(step - expected, math.tau)))
            last_phase = None if phase is None else (phase, t)

    errors.sort()
    median = errors[len(errors) // 2] if errors else None
    peak = max(errors, default=None)
    max_step = max(phase_steps, default=None)
    max_residual = max(phase_residuals, default=None)
    reasons = []
    if group in GUARDS:
        deadline, consecutive = GUARDS[group]
        if first_ok is None or first_ok > deadline:
            reasons.append("acquisition")
        if best < consecutive:
            reasons.append("coverage")
        # The C0 pickup attack is measured independently from the stable plateau.
        if wrong and not (group == "subbass" and mode == "pickup"):
            reasons.append("wrong")
        if start and (late_miss or late_wrong or not late_hit):
            reasons.append("sustain")
        if group == "hold" and (peak is None or peak > .20):
            reasons.append("hold")
        if group == "turn" and (median is None or median > .35 or settled is None):
            reasons.append("turn")
        if group == "phase" and (len(phase_steps) < 25 or max_step > .01):
            reasons.append("phase")
        if group == "phase_motion" and (len(phase_steps) < 25 or max_residual > .03):
            reasons.append("phase_motion")
        status = "FAIL" if reasons else "PASS"
    elif group in DIAGNOSTIC:
        status = "OBS"
    else:
        raise ValueError(f"Unclassified test group {group!r}")
    return dict(group=group, case=case, mode=mode, sr=sr, gate_dbfs=frames[0]["gate_dbfs"],
                status=status, failures="+".join(reasons), frames=len(frames), correct=hit,
                missing=miss, wrong=wrong, down_oct=down, down_2oct=down2, up_oct=up,
                other=wrong-down-down2-up, first_ms=first, first_correct_ms=first_ok,
                longest_correct=best, start_ms=start, end_ms=end, window_correct=late_hit,
                window_missing=late_miss, window_wrong=late_wrong, peak_abs_c=peak,
                upper_median_abs_c=median, settled_after_turn_ms=settled,
                phase_pairs=len(phase_steps), max_phase_step_rad=max_step,
                max_phase_error_rad=max_residual)


def summarize(raw):
    cases = defaultdict(list)
    for frame in csv.DictReader(io.StringIO(raw)):
        key = tuple(frame[k] for k in ("group", "case", "mode", "sr"))
        cases[key].append(frame)
    if len(cases) != 315 or {k[0] for k in cases} != set(GUARDS) | DIAGNOSTIC:
        raise RuntimeError(f"Incomplete daily matrix ({len(cases)} cases)")
    return [evaluate(key, frames) for key, frames in cases.items()]


def display(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["group"], r["mode"])].append(r)
    print("status group         mode      trials noHit hadErr | correct missing wrong   -1   -2   +1 | firstOK p50/max ms")
    for (group, mode), subset in groups.items():
        status = "FAIL" if any(x["status"] == "FAIL" for x in subset) else subset[0]["status"]
        no_hit = sum(x["correct"] == 0 for x in subset)
        has_error = sum(x["wrong"] > 0 for x in subset)
        times = [x["first_correct_ms"] for x in subset if x["first_correct_ms"] is not None]
        latency = f"{statistics.median(times):.1f}/{max(times):.1f}" if times else "-"
        counts = [sum(x[k] for x in subset) for k in
                  ("correct", "missing", "wrong", "down_oct", "down_2oct", "up_oct")]
        print(f"{status:6} {group:13} {mode:9} {len(subset):5} {no_hit:5} {has_error:6} |"
              f" {counts[0]:7} {counts[1]:7} {counts[2]:5} {counts[3]:4} {counts[4]:4}"
              f" {counts[5]:4} | {latency}")
    print("OBS groups have no acceptance threshold. Counts include acquisition and decay.")
    print("The pickup C0 attack is diagnostic. Its steady pitch is guarded.")
    for r in rows:
        if r["group"] not in {"turn", "sparse_turn", "hold", "sparse_hold", "phase", "phase_motion", "two_strings"}:
            continue
        value = ("max_phase_error_rad" if r["group"] == "phase_motion" else
                 "max_phase_step_rad" if r["group"] == "phase" else
                 "upper_median_abs_c" if "turn" in r["group"] else "peak_abs_c")
        reading = "-" if r[value] is None else f"{r[value]:.6f}"
        suffix = ""
        if "turn" in r["group"]:
            t = r["settled_after_turn_ms"]
            suffix = " settled_ms=" + ("-" if t is None else f"{t:.1f}")
        print(f"{r['status']:6} {r['case']:18} {r['mode']:8} {r['sr']} {value}={reading}{suffix}")
    failed = [r for r in rows if r["status"] == "FAIL"]
    for row in failed[:10]:
        print(f"FAIL {row['group']} {row['case']} {row['mode']} {row['sr']} {row['failures']}")
    if len(failed) > 10:
        print(f"... {len(failed)-10} more failures. Use --csv for all cases.")
    return len(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-root", type=Path, default=DEFAULT_APP,
                        help="Android project directory containing app/ (default: sibling InstrumentTuner110_Android)")
    parser.add_argument("--core-lib", required=True, type=Path, help="Host C++17 static library")
    parser.add_argument("--cxx", default=os.environ.get("CXX", "c++"), help="Compiler executable")
    parser.add_argument("--csv", type=Path, help="Save per-trial metrics")
    parser.add_argument("--frames", type=Path, help="Save raw per-frame data")
    args = parser.parse_args()
    args.app_root = args.app_root.resolve()
    cpp = args.app_root / "app/src/main/cpp"
    if not (cpp / "tuner.hpp").is_file():
        parser.error(f"Missing {cpp / 'tuner.hpp'}. Extract the Android ZIP alongside the Dev folder or set --app-root.")
    paths = [p.resolve() for p in (args.core_lib, args.frames, args.csv) if p is not None]
    if len(paths) != len(set(paths)):
        parser.error("Use distinct paths for the library and each output")
    started = time.monotonic()
    raw = build_and_run(args, cpp)
    rows = summarize(raw)
    if args.frames:
        args.frames.parent.mkdir(parents=True, exist_ok=True)
        args.frames.write_text(raw, encoding="utf-8")
    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8") as target:
            writer = csv.DictWriter(target, fieldnames=list(rows[0]))
            writer.writeheader()
            for row in rows:
                writer.writerow({k: round(v, 8) if isinstance(v, float) else v for k, v in row.items()})
    failed = display(rows)
    observed = sum(r["status"] == "OBS" for r in rows)
    print(f"{len(rows)} trials, {len(rows)-observed} guarded, {observed} diagnostic,"
          f" {failed} failed ({time.monotonic() - started:.1f} s)")
    return int(failed != 0)


if __name__ == "__main__":
    raise SystemExit(main())
