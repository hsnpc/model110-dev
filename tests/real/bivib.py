#!/usr/bin/env python3
"""List, obtain or index BiVib piano recordings from Zenodo record 2573232."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import urllib.request
import wave

RECORD = "2573232"
DOI = "10.5281/zenodo." + RECORD
API = "https://zenodo.org/api/records/" + RECORD
GROUPS = {"upright": (22, 15.14), "grand": (26, 17.92)}
HEADER = "id,source,instrument,midi,dynamic,path,url,sha256,channel,start_s,end_s"
SETS = {"grand-open", "grand-removed", "grand-closed",
        "upright-open", "upright-semi-open", "upright-closed"}
NOTE = re.compile(r"([A-Ga-g])([#b]?)([0-8])_(\d{1,3})_(\d{1,3})\.wav", re.I)
CHUNK = 1024 * 1024


def digest(path, algorithm="sha256"):
    value = hashlib.new(algorithm)
    with path.open("rb") as src:
        for data in iter(lambda: src.read(CHUNK), b""):
            value.update(data)
    return value.hexdigest()


def selected(group):
    return list(GROUPS) if group == "both" else [group]


def names(group):
    for piano in selected(group):
        for i in range(1, GROUPS[piano][0] + 1):
            yield f"{piano.title()}.7z.{i:03d}"


def api_files(group):
    with urllib.request.urlopen(API, timeout=60) as resp:
        record = json.load(resp)
    doi = (record.get("doi") or record.get("metadata", {}).get("doi")
           or record.get("pids", {}).get("doi", {}).get("identifier"))
    if str(record["id"]) != RECORD or doi != DOI:
        raise ValueError("Zenodo ID or DOI differs from the pinned release")
    files = record["files"]
    if isinstance(files, dict):
        files = files["entries"]
    else:
        files = {f["key"]: f for f in files}
    parts = []
    for name in names(group):
        f = files[name]
        size = int(f["size"])
        if size <= 0 or not re.fullmatch(r"md5:[0-9a-f]{32}", f["checksum"]):
            raise ValueError("Unexpected length or checksum for " + name)
        parts.append((name, size, f["checksum"].split(":")[1]))
    return parts


def save_part(path, size, expected):
    url = API + "/files/" + path.name + "/content"
    tmp = None
    try:
        with urllib.request.urlopen(url, timeout=180) as src, \
                tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as dest:
            tmp = Path(dest.name)
            md5 = hashlib.md5()  # Zenodo's published file checksum.
            for block in iter(lambda: src.read(CHUNK), b""):
                if dest.tell() + len(block) > size:
                    raise ValueError(f"Oversize response for {path.name}")
                dest.write(block)
                md5.update(block)
            if dest.tell() != size or md5.hexdigest() != expected:
                raise ValueError(f"Size or checksum mismatch for {path.name}")
        tmp.replace(path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def collect(group, folder, fetch):
    pending = []
    for name, size, md5 in api_files(group):
        path = folder / name
        good = path.is_file() and path.stat().st_size == size and digest(path, "md5") == md5
        print("verified" if good else "needed", name, size, "md5:" + md5, flush=True)
        if not good:
            pending.append((path, size, md5))
    total = sum(part[1] for part in pending)
    base = folder.resolve()
    while not base.exists():
        base = base.parent
    space = shutil.disk_usage(base).free
    print(f"Downloads pending {total:,} bytes, free {space:,} bytes. Extraction needs additional space.")
    if not fetch or not pending:
        return
    if space < total + 256 * CHUNK:
        raise ValueError("Insufficient space for pending files plus 256 MiB headroom")
    folder.mkdir(parents=True, exist_ok=True)
    for path, size, md5 in pending:
        print("Downloading", path.name, flush=True)
        save_part(path, size, md5)
        print("Verified", path.name, flush=True)


def sample_set(path):
    # Require the audio subtree and a documented piano/lid pair.
    parts = [s.lower() for s in path.parent.parts]
    if "binaural" not in parts or any("vibration" in s or s == "ir" for s in parts):
        return None
    label = "-".join(parts[len(parts) - parts[::-1].index("binaural"):])
    label = re.sub(r"[ _-]+", "-", label).replace("semiopen", "semi-open")
    return label if label in SETS else None


def sample_key(path):
    match = NOTE.fullmatch(path.name)
    if not match:
        raise ValueError(f"Unexpected BiVib note name {path}")
    name, accidental, octave, lo, hi = match.groups()
    pitch = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}[name.lower()]
    pitch += {"#": 1, "b": -1, "": 0}[accidental.lower()]
    midi = (int(octave) + 1) * 12 + pitch
    if not 21 <= midi <= 108 or not 12 <= int(lo) <= 111 or not int(lo) <= int(hi) <= 127:
        raise ValueError(f"Out-of-range MIDI key or velocity in {path}")
    return midi, int(lo)


def index(root, out, group, strict):
    if not root.is_dir():
        raise ValueError(f"Missing extraction folder {root}")
    rows = {}
    for path in root.resolve().rglob("*"):
        if path.suffix.lower() != ".wav" or path.name.startswith(".") or not path.is_file():
            continue
        instrument = sample_set(path)
        if not instrument or instrument.split("-")[0] not in selected(group):
            continue
        midi, velocity = sample_key(path)
        key = instrument, midi, velocity
        if key in rows:
            raise ValueError(f"Duplicate piano/lid/key/velocity {key}")
        with wave.open(str(path), "rb") as audio:
            if (audio.getnchannels(), audio.getframerate(), audio.getsampwidth()) != (2, 96000, 3):
                raise ValueError(f"Expected stereo 96 kHz, 24-bit PCM in {path}")
            if not audio.getnframes():
                raise ValueError(f"Empty WAV {path}")
            audio.setpos(audio.getnframes() - 1)
            if len(audio.readframes(1)) != 6:
                raise ValueError(f"Truncated WAV {path}")
        rel = Path(os.path.relpath(path, out.resolve().parent)).as_posix()
        rows[key] = [f"bivib_{instrument}_{midi:03d}_{velocity:03d}", "BiVib", instrument,
                     midi, velocity, rel, "https://doi.org/" + DOI, digest(path), 0, 0, ""]
    if not rows:
        raise ValueError("No matching binaural samples. See BIVIB.md for the folder layout.")
    incomplete = []
    for instrument in sorted(SETS):
        if instrument.split("-")[0] not in selected(group):
            continue
        counts = {midi: 0 for midi in range(21, 109)}
        for label, midi, velocity in rows:
            if label == instrument:
                counts[midi] += 1
        full = sum(n == 10 for n in counts.values())
        print(f"{instrument}: {sum(counts.values())} WAVs, {full}/88 keys with ten velocities")
        if full != 88:
            incomplete.append(instrument)
    if incomplete:
        if strict:
            raise ValueError("Incomplete sets: " + ", ".join(incomplete))
        print("Partial coverage: " + ", ".join(incomplete), file=sys.stderr)
    if out.suffix.lower() != ".csv":
        raise ValueError("Use a .csv file as --out")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp)
        writer.writerow(HEADER.split(","))
        writer.writerows(rows[key] for key in sorted(rows))
    print(f"Wrote {len(rows)} rows to {out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--check", action="store_true", help="Read metadata and verify local parts")
    actions.add_argument("--fetch", action="store_true", help="Download missing or corrupt parts")
    actions.add_argument("--index", type=Path, metavar="ROOT", help="Index local extracted WAVs")
    parser.add_argument("--group", choices=["upright", "grand", "both"], default="both")
    parser.add_argument("--parts", type=Path, default=Path("recordings/bivib/parts"))
    parser.add_argument("--out", type=Path, default=Path("recordings/bivib/manifest.csv"))
    parser.add_argument("--strict", action="store_true", help="Require all three lids per selected piano")
    args = parser.parse_args()
    if args.strict and args.index is None:
        parser.error("--strict requires --index")
    try:
        if args.index is not None:
            index(args.index, args.out, args.group, args.strict)
        elif args.fetch or args.check:
            collect(args.group, args.parts, args.fetch)
        else:
            print("Offline plan for", DOI)
            for piano in selected(args.group):
                count, gb = GROUPS[piano]
                print(f"{piano}: {count} parts, about {gb:.2f} GB compressed")
            print(*names(args.group), sep="\n")
    except (OSError, ValueError, KeyError, TypeError, EOFError, wave.Error) as exc:
        parser.exit(1, f"BiVib: {exc}\n")


if __name__ == "__main__":
    main()
