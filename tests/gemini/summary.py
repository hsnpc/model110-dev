#!/usr/bin/env python3
"""Read one or more MODEL 110 results.json files or run directories."""
import argparse
import json
from pathlib import Path


def describe_run(folder: Path) -> dict:
    filename = folder / "results.json" if folder.is_dir() else folder
    run = json.loads(filename.read_text(encoding="utf-8"))
    print(f"=== {folder} ===")
    sources = run.get("core_sources", ["tuner.cpp"])
    core_bytes = sum(run["hygiene"]["files"][src]["bytes"] for src in sources)
    print(f"  core       {len(sources)} source files, {core_bytes} bytes")
    if run.get("core_lib"):
        print(f"  prebuilt   {run['core_lib']} (SHA-256 {run['core_lib_sha256']})")
    print(f"  suites     {run['suites_passed']}/{run['suites_total']} passed")
    print(f"  checks     {run['active_checks_passed']} passed, {run['checks_failed']} failed")
    if "field_checks_passed" in run:
        print(f"  recordings {run['field_checks_passed']} passed, {run['field_checks_failed']} failed, "
              f"{run['optional_fixture_checks_skipped']} skipped (included in check totals where run)")
    else:
        print(f"  legacy     {run['optional_fixture_checks_skipped']} reported skips, "
              "recording passes not separately counted")
    print(f"  seconds    core compilation={run['compile_tuner_seconds']}, total={run['total_seconds']}")
    for test in run["suites"]:
        status = "PASS" if test["passed"] else "FAIL"
        print(f"    [{status}] {test['suite']:<43} pass={test['active_checks_passed']:>3} "
              f"skip={test['optional_fixture_checks_skipped']} fail={test['checks_failed']} "
              f"({test['duration_s']:.2f}s)")
    return run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="+")
    args = parser.parse_args()
    reports = [describe_run(folder) for folder in args.runs]
    if len(reports) == 2:
        keys = ("active_checks_passed", "optional_fixture_checks_skipped", "checks_failed")
        counts = [{s["suite"]: tuple(s[key] for key in keys) for s in report["suites"]}
                  for report in reports]
        first, second = counts
        print("=== Changed suite counts (pass, skip, fail) ===")
        for suite in sorted(set(first) | set(second)):
            if first.get(suite) != second.get(suite):
                print(f"  {suite} {first.get(suite)} -> {second.get(suite)}")
        if first == second:
            print("  No changes in counts. See logs for numeric values.")


if __name__ == "__main__":
    main()
