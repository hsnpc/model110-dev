"""Check frozen v0.0.10 signatures and scoring invariants for both builds."""

import argparse
import csv
from pathlib import Path

import numpy as np

from replay import MODES, PADS
from score import VERSIONS, close, read, run


def require(test, reason):
    if not test:
        raise ValueError(reason)


def validate(inp, out):
    def lines(filename):
        with (out / filename).open(newline="") as f:
            return list(csv.DictReader(f))

    require(run(np.array([0, 1, 1, 0, 1, 1, 1], bool))[1].tolist() == [4], "Consecutive run error")
    test = np.array([0, 110, 220, 221, 230, 440])
    require(np.flatnonzero(close(test, 220)).tolist() == [2, 3], "Cents tolerance error")
    expected = read("v010_original.csv")
    with (inp / "v010.csv").open(newline="") as f:
        actual = list(csv.DictReader(f))
    require(len(actual) == len(expected) == 54, "Expected 54 native runs")
    for row, prior in zip(actual, expected):
        require(all(row[k] == prior[k] for k in prior), f"Prior CSV differs for {prior['trace']}")
    windows = lines("window_pairs.csv")
    require(len(windows) == 2 * 9 * 9 + 2, "Wrong number of windows")
    for r in windows:
        for v in VERSIONS:
            n = sum(int(r[v + "_" + k]) for k in ("near", "off", "blank"))
            require(n == int(r[v + "_n"]), f"Bad partition for {r['id']}")
            require(int(r[v + "_off"]) == int(r[v + "_other"]) + int(r[v + "_suspect"]),
                    f"Bad off-target split for {r['id']}")
        for k in ("near", "off", "blank"):
            incoming = sum(int(r[c]) for c in r if c.endswith("_to_" + k))
            outgoing = sum(int(r[c]) for c in r if c.startswith(k + "_to_"))
            require(int(r["v011_" + k]) - int(r["v010_" + k]) == incoming - outgoing,
                    f"Transition mismatch for {r['id']}")
    totals = {(r["mode"], r["panel"]): r for r in lines("window_summary.csv")}
    piano = {(r["mode"], r["group"]): r for r in lines("piano_summary.csv")}

    def baseline(r, fields, numbers):
        values = tuple(int(r["v010_" + k]) for k in fields.split())
        require(values == numbers, f"Unexpected baseline {values} vs {numbers}")

    baseline(totals["standard", "decision_110"], "n near suspect other blank", (110, 0, 103, 3, 4))
    for i, mode in enumerate(MODES):
        baseline(totals[mode, "primary"], "n near suspect other blank",
                 [(1908, 1314, 409, 11, 174), (1908, 1435, 444, 9, 20)][i])
        for label, results in {
            "fifth": ((2, 96), (3, 96)), "turn": ((9, 41), (9, 42)),
            "fourth": ((3, 47), (1, 9)), "low": ((8, 37), (7, 33)),
            "third": ((0, 0), (0, 0)), "octave": ((0, 0), (0, 0)),
        }.items():
            baseline(totals[mode, label], "flagged max_suspect_run", results[i])
        baseline(piano[mode, "chromatic"], "hit low high", [(1222, 132, 143), (1262, 132, 145)][i])
        baseline(piano[mode, "F7-C8"], "hit low high", [(61, 4, 10), (76, 6, 11)][i])
        for label, counts in {"black": (299, 301), "c8_louder": (34, 34), "c8_weaker": (0, 0)}.items():
            baseline(piano[mode, label], "hit", (counts[i],))
    events = lines("piano_pairs.csv")
    require(len(events) == len(PADS) * len(MODES) * 219, "Wrong number of piano pairs")
    for r in piano.values():
        require(int(r["v011_hit"]) - int(r["v010_hit"]) == int(r["gained"]) - int(r["lost"]),
                f"Unpaired piano hit in {r['group']}")
        for v in VERSIONS:
            require(sum(int(r[v + "_" + k]) for k in ("hit", "brief", "off_only", "blank_only"))
                    == int(r["n"]), f"Bad hit partition for {r['group']}")
            require(sum(int(r[v + "_" + k]) for k in ("near", "off", "blank"))
                    == int(r[v + "_frames"]), f"Bad frame partition for {r['group']}")
    phone = {r["group"]: r for r in lines("screen_summary.csv")}
    require(int(phone["chromatic"]["screen_hit"]) == 147, "Screen extraction differs")
    print("Verified 54 prior CSV hashes, fixed baseline metrics and paired partitions.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src", type=Path, required=True, help="Directory with the v010.csv manifest")
    p.add_argument("--out", type=Path, required=True, help="Directory of score.py outputs to check")
    args = p.parse_args()
    validate(args.src, args.out)
