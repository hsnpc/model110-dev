"""Score the P4-only experiment and the integrated build at the same alignment."""
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "field"))
from capture import HOP, Trial, digest, save
from score import TURNS, timing

old, isolated, integrated, out = map(Path, sys.argv[1:])
out.mkdir(parents=True, exist_ok=True)
clock = Trial("2603", "standard", 256).clock()
rows, excerpts, hashes = [], [], []
reference = None
for label, directory in (("v012", old), ("P4", isolated), ("v013", integrated)):
    table = directory / "band.csv"
    log = directory / "band.log"
    data = np.loadtxt(table, skiprows=1, delimiter=",")
    if data.shape != (len(clock), 20) or not np.isfinite(data).all():
        raise ValueError(f"Incomplete or invalid stream in {table}")
    np.testing.assert_array_equal(data[:, 0], np.arange(1, len(clock) + 1) * HOP)
    if reference is None:
        reference = data
    hashes.append(dict(variant=label, hops=len(data), detector_sha256=digest(log),
                       band_csv_sha256=digest(table),
                       voicing_changes=int(np.sum(data[:, 1] != reference[:, 1])),
                       hz_changes=int(np.sum(data[:, 2] != reference[:, 2])),
                       band_record_changes=int(np.sum(np.any(data[:, 4:] != reference[:, 4:], axis=1)))))
    for turn in TURNS:
        row = dict(variant=label, turn=turn["turn"], cross_s=int(turn["cross_tick"]) / 48000)
        result = timing(clock, data[:, 2], turn)
        row.update(mono_ms=result["delay_ms"], mono_reversal=result["reversal"])
        for i in range(4):
            hz = data[:, 4 + 4 * i] / (i + 1)
            row[f"h{i+1}_ms"] = timing(clock, hz, turn)["delay_ms"]
        rows.append(row)
    for start, stop in [(61.0, 62.2), (105.0, 107.8), (167.9, 169.5)]:
        for j in np.flatnonzero((clock >= start) & (clock < stop)):
            row = dict(variant=label, sample=int(data[j, 0]), video_s=round(clock[j], 6),
                       hz=round(data[j, 2], 5), target_hz=round(data[j, 3], 5))
            for i in range(4):
                row[f"h{i+1}_hz"] = round(data[j, 4 + 4 * i], 5)
                row[f"h{i+1}_confidence"] = data[j, 7 + 4 * i]
            excerpts.append(row)

save(out / "streams.csv", hashes)
save(out / "crossings.csv", rows)
save(out / "excerpts.csv", excerpts)
if hashes[0]["detector_sha256"] != hashes[1]["detector_sha256"] or hashes[1]["voicing_changes"]:
    raise ValueError("Unexpected detector changes in the isolated output experiment")
print(json.dumps(hashes, indent=2))
