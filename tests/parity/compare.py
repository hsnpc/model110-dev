#!/usr/bin/env python3
"""Compare the v0.0.5 public Frame stream from two native DSP archives."""
import argparse
import collections
import concurrent.futures
import csv
import hashlib
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
DEFAULT_APP = HERE.parents[2] / "InstrumentTuner110_Android"
FIELD_COUNT = 82


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def coverage(rows):
    result, errors = {}, []
    for rate in ("44100", "48000"):
        group = [r for r in rows if r["rate"] == rate]
        once = [r for r in group if r["stream"] == "once"]
        chunks = [r for r in group if r["stream"] == "chunks"]
        # Only the test-stream name is allowed to differ between these two feeds.
        if not once or len(once) != len(chunks) or any(
            x[k] != y[k] for x, y in zip(once, chunks) for k in x if k != "stream"
        ):
            errors.append(f"{rate}: chunk invariance failed")
        tracked = [r for r in group if r["mono.detection"] == "1"]
        lanes = [r for r in group if any(r[f"strings[{k}].detection"] == "1" for k in range(8))]
        counters = {
            "direct_frames": sum(r["stream"] != "bridge" for r in group),
            "bridge_snapshots": sum(r["stream"] == "bridge" for r in group),
            "paired_chunk_frames": len(once),
            "mono_tracked": len(tracked),
            "below_45_hz": sum(float.fromhex(r["mono.hz"]) < 45 for r in tracked),
            "above_2500_hz": sum(float.fromhex(r["mono.hz"]) > 2500 for r in tracked),
            "fourth_partial": sum(r["harmonics[3].detection"] == "1" for r in group),
            "poly6_tracked": sum(r["stringCount"] == "6" for r in lanes),
            "poly8_tracked": sum(r["stringCount"] == "8" for r in lanes),
            "muted": sum(r["muted"] == "1" for r in group),
            "clipped": sum(r["clipped"] == "1" for r in group),
        }
        result[rate] = counters
        for label, count in counters.items():
            if not count:
                errors.append(f"{rate}: no coverage for {label}")
    return result, errors


def run(compiler, obj, archive, stem, work, out):
    binary = work / stem
    subprocess.run([compiler, str(obj), str(archive), "-pthread", "-o", str(binary)], check=True)
    path = out / (stem + ".tsv")
    with path.open("wb") as fp:
        subprocess.run([str(binary)], stdout=fp, check=True)
    with path.open(encoding="ascii", newline="") as fp:
        reader = csv.DictReader(fp, delimiter="\t")
        fields = reader.fieldnames
        if not fields or len(set(fields)) != FIELD_COUNT + 3 or len(fields) != FIELD_COUNT + 3:
            raise ValueError(f"{stem}: unexpected trace schema")
        rows = list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError(f"{stem}: malformed trace")
    counts, errors = coverage(rows)
    return fields, rows, {
        "archive_sha256": sha256(archive),
        "trace_sha256": sha256(path),
        "rows": len(rows),
        "coverage": counts,
        "errors": errors,
    }


def changes(fields, before, after):
    counts, examples = collections.Counter(), []
    different = 0
    for ordinal, (x, y) in enumerate(itertools.zip_longest(before, after), 1):
        if x == y:
            continue
        different += 1
        keys = [k for k in fields if x.get(k) != y.get(k)] if x and y else ["absent_row"]
        counts.update(keys)
        if len(examples) < 8:
            row = x or y
            examples.append({
                "row": ordinal,
                **{k: row[k] for k in ("rate", "stream", "segment", "sequence", "inputSamples")},
                "changes": {k: [(x or {}).get(k), (y or {}).get(k)] for k in keys[:8]},
            })
    return {"different_rows": different, "by_field": dict(counts), "examples": examples}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-root", type=Path, default=DEFAULT_APP,
                        help="Android project directory containing app/ (default: sibling InstrumentTuner110_Android)")
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--out", type=Path, help="Keep both traces and summary.json in this directory")
    args = parser.parse_args()
    args.app_root = args.app_root.resolve()
    cpp = args.app_root / "app/src/main/cpp"
    if not (cpp / "tuner.hpp").is_file():
        parser.error(f"Missing {cpp / 'tuner.hpp'}. Extract the Android ZIP alongside the Dev folder or set --app-root.")
    compiler = os.environ.get("CXX", "g++")
    with tempfile.TemporaryDirectory(prefix="model110-parity-") as tmp:
        work = Path(tmp)
        out = args.out or work
        out.mkdir(parents=True, exist_ok=True)
        obj = work / "frames.o"
        subprocess.run([compiler, "-std=c++17", "-O3", "-Wall", "-Wextra", "-Werror",
                        "-I", str(cpp), "-c", str(HERE / "frames.cpp"), "-o", str(obj)], check=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(run, compiler, obj, path.resolve(), name, work, out)
                    for path, name in [(args.baseline, "baseline"), (args.candidate, "candidate")]]
            (keys, before, old), (other_keys, after, new) = [job.result() for job in jobs]
        if keys != other_keys:
            raise ValueError("trace headers differ")
        delta = changes(keys, before, after)
        equal = old["trace_sha256"] == new["trace_sha256"] and not delta["different_rows"]
        passed = equal and not old["errors"] and not new["errors"]
        result = {
            "passed": passed, "identical": equal, "frame_fields": FIELD_COUNT,
            "compiler": subprocess.check_output([compiler, "--version"], text=True).splitlines()[0],
            "baseline": old, "candidate": new, **delta,
        }
        if args.out:
            (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(f"{'PASS' if passed else 'FAIL'}  baseline={len(before)}  candidate={len(after)}  "
              f"fields={FIELD_COUNT}  different_rows={delta['different_rows']}")
        for label, record in [("baseline", old), ("candidate", new)]:
            print(label, record["trace_sha256"])
            for err in record["errors"]:
                print(f"{label}: {err}", file=sys.stderr)
        if delta["different_rows"]:
            print(json.dumps(delta, indent=2))
        return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
