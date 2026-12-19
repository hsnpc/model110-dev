"""Check the archived replay set and recalculate all paired field score files."""

import argparse
import tempfile
from pathlib import Path

from capture import HERE, MODES, check, digest, read
from score import compare

SOURCE = HERE.parents[2] / "validation" / "v013" / "field"


def verify(root):
    for panel in ("primary", "stress"):
        reference = read(root / f"v012-{panel}.csv")
        candidate = read(root / f"v013-{panel}.csv")
        check([(x["trace"], x["above_full_scale"]) for x in reference] ==
              [(x["trace"], x["above_full_scale"]) for x in candidate],
              f"Input clipping counts differ in {panel}")
    for version in ("v012", "v013"):
        drivers = set()
        for panel in ("primary", "stress"):
            manifest = read(root / f"{version}-{panel}.csv")
            drivers.update(r["play_sha256"] for r in manifest)
        check(len(drivers) == 1, f"Driver identity changed between panels {version}")
        print(version, next(iter(drivers)))
    with tempfile.TemporaryDirectory() as tmp:
        for panel in ("primary", "stress"):
            compare(root / "v012", root / "v013", Path(tmp), panel)
            tables = list((Path(tmp) / panel).glob("*.csv"))
            check(len(tables) == (13 if panel == "primary" else 12), f"Missing tables {panel}")
            for table in tables:
                check(digest(table) == digest(root / panel / table.name), table.name)
            print("Verified", panel, len(tables), "tables")
    attacks = read(root / "primary" / "attacks.csv")
    tuning = read(root / "primary" / "tuning.csv")
    for i, mode in enumerate(MODES):
        base = [x for x in attacks if x["mode"] == mode and x["protocol"] == "full"]
        for metric, counts in {"all": (1457, 1465), "clear": (1439, 1446),
                               "changes": (1206, 1206), "fast": (474, 469)}.items():
            check(sum(int(r["strict_12"]) for r in base if r["subset"] == metric) == counts[i],
                  f"Historical strike count mismatch {mode} {metric}")
        one, = [x for x in tuning if x["mode"] == mode]
        check((int(one["crossed_12"]), int(one["late_12"])) == ((285, 19), (292, 27))[i],
              f"Historical motion count mismatch {mode}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=SOURCE)
    verify(parser.parse_args().root)
