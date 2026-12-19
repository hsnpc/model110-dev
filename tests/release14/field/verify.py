"""Recalculate all field tables and verify trace integrity without private audio."""

import argparse
import hashlib
import json
import io

import numpy as np
import tempfile
from pathlib import Path

from capture import HERE, MODES, check, digest, read
from score import compare

SOURCE = HERE.parents[2] / "validation" / "v014" / "field"


def historical_csv_digests(root):
    # Check all six fields of the older ordinary and swapped-gate baseline runs.
    manifest = root / "original-outputs.csv"
    if not manifest.is_file():
        check(root.resolve() != SOURCE.resolve(), "Missing historical output metadata")
        return
    rows = read(manifest)
    with np.load(root / "v013-primary.npz", allow_pickle=False) as data:
        check(sorted(data.files) == sorted(r["trace"] for r in rows), "Baseline inventory")
        for row in rows:
            arr = data[row["trace"]][:, :6]
            stream = io.BytesIO()
            np.savetxt(stream, arr, fmt="%d,%d" + ",%.17g" * 4,
                       header="sample,tracked,hz,target_hz,clarity,rms", comments="")
            check(int(row["rows"]) == len(arr) and
                  row["original_sha256"] == hashlib.sha256(stream.getvalue()).hexdigest(),
                  "Historical baseline disagreement " + row["trace"])
    print("Verified historical six-field outputs", len(rows))


def verify(root):
    historical_csv_digests(root)
    for panel in ("primary", "stress"):
        reference = read(root / f"v013-{panel}.csv")
        candidate = read(root / f"v014-{panel}.csv")
        check([(x["trace"], x["above_full_scale"]) for x in reference] ==
              [(x["trace"], x["above_full_scale"]) for x in candidate],
              f"Input clipping counts differ in {panel}")
    for version in ("v013", "v014"):
        drivers = set()
        for panel in ("primary", "stress"):
            manifest = read(root / f"{version}-{panel}.csv")
            drivers.update(r["play_sha256"] for r in manifest)
        check(len(drivers) == 1, f"Driver identity changed between panels {version}")
        if (root / "builds.csv").is_file() or root.resolve() == SOURCE.resolve():
            record, = [r for r in read(root / "builds.csv") if r["version"] == version]
            check(record["play_sha256"] in drivers, "Unexpected field driver " + version)
            manifest = root.parent / "metadata" / ("host13.json" if version == "v013" else "host.json")
            if manifest.is_file() and root.resolve() == SOURCE.resolve():
                check(record["core_sha256"] == json.loads(manifest.read_text())["core_sha256"],
                      "Field core differs from release core " + version)
            check(record["base_driver_sha256"] == digest(HERE.parents[1] / "real/play.cpp"),
                  "Changed gain driver")
        print(version, next(iter(drivers)))
    with tempfile.TemporaryDirectory() as tmp:
        for panel in ("primary", "stress"):
            compare(root / "v013", root / "v014", Path(tmp), panel)
            tables = list((Path(tmp) / panel).glob("*.csv"))
            check(len(tables) == (15 if panel == "primary" else 14), f"Missing tables {panel}")
            for table in tables:
                check(digest(table) == digest(root / panel / table.name), table.name)
            print("Verified", panel, len(tables), "tables")
    attacks = read(root / "primary" / "attacks.csv")
    tuning = read(root / "primary" / "tuning.csv")
    for i, mode in enumerate(MODES):
        base = [x for x in attacks if x["mode"] == mode and x["protocol"] == "full"]
        for metric, counts, n in (("all", (626, 640, 639, 625), 702), ("clear", (573, 587, 586, 572), 630)):
            row, = [r for r in base if r["subset"] == metric]
            check((int(row["strict_13"]), int(row["trials"])) == (counts[i], n),
                  f"Historical strike count mismatch {mode} {metric}")
            check(int(row["strict_14"]) - int(row["strict_13"]) == int(row["gained"]) - int(row["lost"]),
                  f"Paired accounting mismatch {mode} {metric}")
        one, = [x for x in tuning if x["mode"] == mode]
        check(tuple(int(one[k]) for k in ("trials", "timely_13", "early_13", "late_13")) ==
              ((225, 167, 3, 37), (225, 157, 6, 44), (225, 161, 6, 42), (225, 165, 3, 38))[i],
              f"Historical motion count mismatch {mode}")
    print("Verified historical counts and paired accounting")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=SOURCE)
    verify(parser.parse_args().root)
