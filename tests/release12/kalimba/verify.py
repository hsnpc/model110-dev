"""Check paired score arithmetic and compare regenerated release tables with the archive."""

import argparse
from pathlib import Path

from replay import EXTRA, MODES, PADS, read


def require(cond, message):
    if not cond:
        raise ValueError(message)


def check_tables(src, pads):
    event = read(src / "event_pairs.csv")
    windows = read(src / "window_pairs.csv")
    changes = read(src / "regressions.csv")
    summary = read(src / "event_summary.csv")
    expected = [(m, str(p), str(i)) for m in MODES for p in pads for i in range(146)]
    require([(r["mode"], r["pad"], r["id"]) for r in event] == expected, "Unpaired events")
    require(len(windows) == len(pads) * 6, "Unpaired windows")
    for row in event:
        for version in ("v011_", "v012_"):
            def value(field):
                return int(row[version + field])

            require(value("hit") >= value("strict") and
                    value("hit") == (row[version + "first_stable_ms"] != "") and
                    value("hit") == (value("near_run") >= 3), "Incorrect stable pitch flag")
            require(value("near") + value("off") + value("blank") == value("frames"),
                    "Incorrect coverage")
            require(value("strict_near") + value("strict_wrong") + value("strict_blank") ==
                    value("strict_frames"), "Incorrect strict coverage")
            require(value("reverted") <= value("strict") and value("prior_held") <= 1 - value("hit"),
                    "Invalid hold or reversion")
        for field, prefix in (("hit", ""), ("strict", "strict_")):
            diff = int(row["v012_" + field]) - int(row["v011_" + field])
            require(int(row[prefix + "gained"]) == max(diff, 0) and
                    int(row[prefix + "lost"]) == max(-diff, 0), "Unpaired gain or loss")
    for row in windows:
        moved = sum(int(row[k]) for k in row if k.startswith("suspect_to_"))
        require(int(row["v011_suspect"]) - moved + int(row["newly_suspect"]) ==
                int(row["v012_suspect"]), "Incorrect suspect transitions")
        for v in ("v011_", "v012_"):
            require(sum(int(row[v + k]) for k in ("near", "previous", "suspect", "other", "blank"))
                    == int(row[v + "frames"]), "Incorrect alternative classification")
    bands = read(src / "range_changes.csv")
    require(len(bands) == len(pads) * 32, "Incomplete range comparison")
    for r in read(src / "range_pairs.csv"):
        seen = [b for b in bands if b["mode"] == r["mode"] and b["pad"] == r["pad"]]
        require(sum(int(b["frames"]) for b in seen) == int(r["v011_frames"]),
                "Incorrect number of continuous frames")
        for v, col in (("v011_", "source"), ("v012_", "candidate")):
            for name in ("high", "low", "blank"):
                require(sum(int(b["frames"]) for b in seen if b[col] == name) == int(r[v + name]),
                        "Incorrect transition count")
    for item in read(src / "fine_pitch.csv"):
        if item["pad"] != "all":
            continue
        total, = [r for r in summary if r["mode"] == item["mode"] and r["group"] == "all"]
        for prefix in ("v011_", "v012_"):
            require(item["frames"] == total[prefix + "frames"] and
                    item[prefix + "within_50c"] == total[prefix + "near"] and
                    int(item["matched"]) <= int(total[prefix + "near"]), "Sustained grid mismatch")
    for row in summary:
        for field, prefix in (("hit", ""), ("strict", "strict_")):
            diff = int(row["v012_" + field]) - int(row["v011_" + field])
            require(diff == int(row[prefix + "gained"]) - int(row[prefix + "lost"]),
                    "Incorrect paired totals")
    require(changes == [r for r in event if any(int(r[k]) for k in ("lost", "strict_lost", "slower_gt_hop"))
                        or r["v012_reverted"] > r["v011_reverted"]], "Incomplete regression review")
    print(f"Checked {len(event)} paired attacks, {len(windows)} paired windows and "
          f"{len(changes)} entries for review")


def main(args):
    check_tables(args.out, PADS)
    if (args.src / "v012_extra.npz").exists():
        check_tables(args.out / "extra", EXTRA)
    csvs = {p.relative_to(args.src) for p in args.src.rglob("*.csv")
            if p.name not in ("v012.csv", "v012_extra.csv")}
    require(csvs == {p.relative_to(args.out) for p in args.out.rglob("*.csv")}, "CSV list differs")
    for name in sorted(csvs):
        require((args.src / name).read_bytes() == (args.out / name).read_bytes(),
                f"Rescored table differs from the archive at {name}")
    print(f"Reproduced all {len(csvs)} score tables exactly")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", type=Path, required=True, help="Archived validation directory")
    parser.add_argument("--out", type=Path, required=True, help="Freshly rescored comparison")
    main(parser.parse_args())
