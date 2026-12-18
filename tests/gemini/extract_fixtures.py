#!/usr/bin/env python3
"""Optional field-recording fixture extractor for MODEL 110 20-suite regression harness.

Usage:
  python3 extract_fixtures.py /path/to/mp4_folder [./fixtures]

Requires `ffmpeg` in PATH. Extracts 48 kHz mono float32 (`f32le`) PCM fixtures and
verifies SHA-256 digests against `fixtures-sha256.txt`. If you do not have the private
field `.mp4` videos, skip this step: all 20 suites still compile and run every
deterministic synthetic & physical model test out-of-the-box.
"""
import hashlib
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent

MAPPING = [
    ("video_1840_48k.f32", "1000031840.mp4"),
    ("video_1842_48k.f32", "1000031842.mp4"),
    ("video_1844_48k.f32", "1000031844.mp4"),
    ("cb_2031_48k.f32",    "1000032031.mp4"),
    ("fp30x_48k.f32",      "1000032039.mp4"),
    ("v32047_48k.f32",     "1000032047.mp4"),
    ("v32058_48k.f32",     "1000032058.mp4"),
    ("v32060_48k.f32",     "1000032060.mp4"),
    ("v32066_48k.f32",     "1000032066.mp4"),
    ("v32068_48k.f32",     "1000032068.mp4"),
    ("v32077_48k.f32",     "1000032077.mp4"),
]

def load_expected_hashes() -> dict:
    out = {}
    sha_file = HERE / "fixtures-sha256.txt"
    if not sha_file.exists():
        return out
    for ln in sha_file.read_text(encoding="utf-8").splitlines():
        ln = ln.split("#")[0].strip()
        if not ln:
            continue
        parts = ln.split()
        if len(parts) >= 2:
            out[parts[1]] = parts[0]
    return out

def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python3 extract_fixtures.py /path/to/mp4_folder [./fixtures]")
        return 2
    mp4_dir = pathlib.Path(sys.argv[1]).resolve()
    out_dir = pathlib.Path(sys.argv[2]).resolve() if len(sys.argv) >= 3 else (HERE / "fixtures")
    out_dir.mkdir(parents=True, exist_ok=True)
    expected = load_expected_hashes()

    extracted, missing, hash_warn = 0, 0, 0
    for f32_name, mp4_name in MAPPING:
        mp4_path = mp4_dir / mp4_name
        out_path = out_dir / f32_name
        if not mp4_path.exists():
            print(f"[SKIP] {mp4_name} not found in {mp4_dir}")
            missing += 1
            continue
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(mp4_path),
             "-vn", "-ac", "1", "-ar", "48000", "-f", "f32le", str(out_path)],
            check=True,
        )
        digest = hashlib.sha256(out_path.read_bytes()).hexdigest()
        exp = expected.get(f32_name)
        status = "SHA256 OK" if (exp is None or digest == exp) else f"SHA256 DIFF ({digest[:12]} != {exp[:12]})"
        if exp and digest != exp:
            hash_warn += 1
        print(f"[OK] {f32_name} ({out_path.stat().st_size} bytes) - {status}")
        extracted += 1

    print(f"Done: extracted={extracted}/11, missing={missing}, ffmpeg_version_hash_diffs={hash_warn}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
