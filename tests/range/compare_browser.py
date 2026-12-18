"""Build the offline MONO comparison page from two matching replay directories."""
import argparse
import csv
import json
from pathlib import Path
import re

VALIDATION = Path(__file__).resolve().parents[2] / "validation"
MODES = ("standard", "strong")
INPUT_FIELDS = ("case", "suite", "id", "rate", "a4", "shift", "lock", "level_db",
                "delay_ms", "tail_id", "ratio_c", "gain_scale", "note", "dynamic",
                "instrument", "aim_hz")
CLIP_FIELDS = ("family", "instrument", "note", "dynamic", "band", "source", "review", "clip")


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def catalog(path):
    clips = {}
    for row in read(path):
        if row["id"] in clips or not re.fullmatch(r"clips/[A-Za-z0-9_.-]+\.flac", row["clip"]):
            raise ValueError(f"Invalid or duplicate clip {row['id']}")
        clips[row["id"]] = {key: row[key] for key in CLIP_FIELDS}
    return clips


def trials(directory):
    rows = {}
    for row in read(directory / "trials.csv"):
        key = row["case"], row["mode"]
        if key in rows or row["mode"] not in MODES:
            raise ValueError(f"Invalid or duplicate trial in {directory}: {key}")
        rows[key] = row
    manifest = directory / "run.json"
    if manifest.is_file():
        run = json.loads(manifest.read_text(encoding="utf-8"))
        if len(rows) != run["trials"] or len(rows) != run["cases"] * 2:
            raise ValueError(f"Incomplete run in {directory}")
    return rows


def measurement(row):
    # Verify the few outcome flags that the page derives from the frame strip.
    track = row["track"]
    flags = {"stable": "+++" in track, "no_output": set(track) == {"-"},
             "any_wrong": bool(set(track) & set("dDuUx")), "octave": bool(set(track) & set("dDuU"))}
    if not re.fullmatch(r"[+dDuUx-]+", track) or any(int(row[k]) != v for k, v in flags.items()):
        raise ValueError(f"Inconsistent frame flags in {row['case']} {row['mode']}")
    return dict(track=track, hit=float(row["first_hit_ms"]) if row["first_hit_ms"] else None,
                hz=float(row["first_hz"]) if row["first_hz"] else None, full=int(row["late_full"]))


def paired(before, after, clips):
    old, new = trials(before), trials(after)
    if not old or old.keys() != new.keys():
        raise ValueError(f"Empty or mismatched case/mode pairs in {before} and {after}")
    cases = sorted({key[0] for key in old})
    for case in cases:
        if any((case, mode) not in old for mode in MODES):
            raise ValueError(f"Missing noise suppression mode in {case}")
        ref = old[case, MODES[0]]
        clip = clips[ref["id"]]
        if any(clip[k] != ref[k] for k in ("instrument", "note", "dynamic")):
            raise ValueError(f"Catalog label mismatch for {case}")
        item = dict(id=ref["id"], case=case, suite=ref["suite"], rate=int(ref["rate"]),
                    a4=float(ref["a4"]), shift=float(ref["shift"]), level=float(ref["level_db"]),
                    delay=float(ref["delay_ms"]), tail=ref["tail_id"], aim=float(ref["aim_hz"]))
        for mode in MODES:
            pair = old[case, mode], new[case, mode]
            for key in INPUT_FIELDS:
                if any(row[key] != ref[key] for row in pair):
                    raise ValueError(f"Different input in {case} {mode}: {key}")
            item[mode] = [measurement(row) for row in pair]
        yield item


def export(before, after, output, native_only=False):
    clips = catalog(before / "catalog.csv")
    cases = list(paired(before / "native", after / "native", clips))
    if len(cases) != len(clips) or {r["id"] for r in cases} != clips.keys():
        raise ValueError("Native cases must cover the catalog exactly once")
    if not native_only:
        cases.extend(paired(before / "probes", after / "probes", clips))
    payload = json.dumps([clips, cases], separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    template = Path(__file__).with_name("compare.html").read_text(encoding="utf-8")
    marker = "/*DATA*/[{},[]]"
    if template.count(marker) != 1:
        raise ValueError("Missing data placeholder")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(template.replace(marker, payload), encoding="utf-8")
    print(f"{output} · {len(clips):,} recordings · {len(cases):,} cases · {2 * len(cases):,} paired trials")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, default=VALIDATION / "range")
    parser.add_argument("--after", type=Path, default=VALIDATION / "v007/range")
    parser.add_argument("--html", type=Path, default=VALIDATION / "v007/index.html")
    parser.add_argument("--native-only", action="store_true", help="Omit transformed probes")
    args = parser.parse_args()
    export(args.before, args.after, args.html, args.native_only)
