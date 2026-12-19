"""Check the paired field scorer with known controls and an optional full release."""

import argparse
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import field


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def table(folder, name, *keys):
    rows = field.read_csv(folder / (name + ".csv"))
    index = {tuple(row[k] for k in keys): row for row in rows}
    check(len(index) == len(rows), f"Duplicate keys in {name}")
    return index


def validate(directory):
    cases = list(product(field.CLIPS, field.score.MODES, field.score.PADS))
    trace_names = {"-".join(map(str, row)) for row in cases}
    with TemporaryDirectory() as tmp:
        for version in ("v011", "v010", "v012"):
            if version == "v012" and directory is None:
                break
            print(f"Testing scorer with {version}")
            result = Path(tmp) / version
            src = directory if version == "v012" else field.BASE
            manifest = table(src, version, "trace")
            check({k for (k,) in manifest} == trace_names, f"Incomplete manifest for {version}")
            field.compare(src, result, cases, candidate=version, quiet=True)
            events = table(result, "piano_pairs", "mode", "pad", "onset_s")
            panels = table(result, "window_pairs", "mode", "pad", "id")
            piano = table(result, "piano_summary", "mode", "group")
            harp = table(result, "window_summary", "mode", "panel")
            check(len(events) == 3942 and len(panels) == 164, "Incomplete test set")
            for i, mode in enumerate(field.score.MODES):
                for group, expected in {"all212": (1521, 1563), "C6-C8": (331, 358),
                                        "c8_louder": (34, 34), "c8_weaker": (16, 0)}.items():
                    check(int(piano[mode, group]["v011_hit"]) == expected[i], f"Baseline drift in {group}")
                check(int(piano[mode, "all212"]["v011_strict"]) == (982, 1080)[i], "No-grace drift")
                check(int(harp[mode, "primary"]["v011_suspect"]) == (8, 263)[i], "Primary drift")
                check(int(harp[mode, "fifth"]["v011_suspect"]) == 0, "Fifth drift")
            if version == "v011":
                check(not field.read_csv(result / "piano_audit.csv"), "Spurious piano difference")
                check(not field.read_csv(result / "changes.csv"), "Spurious pitch difference")
            elif version == "v010":
                check(piano["standard", "c8_weaker"]["lost"] == "16", "Missed known piano losses")
                check(piano["standard", "c8_louder"]["slower_gt_hop"] == "5", "Missed known delays")
                for i, mode in enumerate(field.score.MODES):
                    check(int(harp[mode, "fifth"]["v012_flagged"]) == (2, 3)[i], "Missed fifth runs")
            else:
                for report in result.glob("*.csv"):
                    check(report.read_bytes() == (directory / report.name).read_bytes(),
                          f"New score differs from {report.name}")
    print("Field scorer checks passed.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--release", type=Path, help="Full field capture and CSV report directory")
    validate(p.parse_args().release)
