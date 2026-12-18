#!/usr/bin/env python3
"""Portable C++17 20-Suite Regression & Code-Hygiene Verifier for MODEL 110 (v0.0.7, adapted from v0.0.5).

Requires ONLY Python 3.8+ standard library and `g++` with C++17 support (no pip packages).

Examples:
  # 1. Verify a candidate `app/src/main/cpp` folder (works with or without field `.f32` fixtures):
  python3 run_suites.py /path/to/InstrumentTuner110_Android/app/src/main/cpp replay/candidate

  # 2. Enforce that all 11 optional field-audio `.f32` fixtures are present and tested:
  python3 run_suites.py /path/to/app/src/main/cpp replay/full --require-fixtures

  # 3. Force zero-fixture portable mode (simulates an external sandbox without `.mp4` videos):
  python3 run_suites.py /path/to/app/src/main/cpp replay/portable --no-fixtures
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
import pathlib
import re
import subprocess
import shlex
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
SUITES_DIR = HERE / "suites"

FLAGS = ["-std=c++17", "-O3", "-Wall", "-Wextra", "-Werror"]
MAX_JOBS = 3


def core_sources(cpp_dir: pathlib.Path) -> list:
    """Read the literal list shared with CMake. Never evaluate arbitrary CMake."""
    manifest = cpp_dir / "core_sources.cmake"
    if not manifest.exists():
        return ["tuner.cpp"]  # Original 0.0.5 source layout.
    content = re.sub(r"#[^\n]*", "", manifest.read_text(encoding="utf-8"))
    matches = re.findall(r"\bset\s*\(\s*TUNER_CORE_SOURCES\s+([^()]*)\)", content)
    if len(matches) != 1:
        raise ValueError(f"{manifest}: expected one literal set(TUNER_CORE_SOURCES ...)")
    names = shlex.split(matches[0])
    if not names or len(set(names)) != len(names):
        raise ValueError(f"{manifest}: empty or duplicate entries")
    for name in names:
        path = pathlib.Path(name)
        if path.is_absolute() or ".." in path.parts or path.suffix != ".cpp" or "$" in name:
            raise ValueError(f"{manifest}: expected a relative .cpp file, got {name!r}")
    return names


def uses_guarded_range(cpp_dir: pathlib.Path) -> bool:
    """Select release invariants from the project, or use declared constants for standalone C++ trees."""
    gradle = cpp_dir.parent.parent.parent / "build.gradle"
    if gradle.is_file():
        match = re.search(r"^\s*versionCode\s+(\d+)\b", gradle.read_text(encoding="utf-8"), re.MULTILINE)
        if match:
            return int(match.group(1)) >= 7
    header = (cpp_dir / "tuner.hpp").read_text(encoding="latin-1")
    return "minPolyAnalysisHz" in header or "maxPolyAnalysisHz" in header


def check_cpp_hygiene(cpp_dir: pathlib.Path, sources: list) -> dict:
    report = {"files": {}, "abi_ok": True, "ascii_ok": True, "comments_ok": True, "notes": []}
    names = ["tuner.hpp", *sources]
    for filename in ["tone_synth.hpp", "android_jni_bridge.cpp", "core_sources.cmake"]:
        if (cpp_dir / filename).is_file():
            names.append(filename)
    names.extend(str(p.relative_to(cpp_dir)) for p in sorted(cpp_dir.rglob("*.hpp")))
    for name in dict.fromkeys(names):
        raw = (cpp_dir / name).read_bytes()
        bad = sum(b > 127 for b in raw)
        report["files"][name] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                                 "non_ascii": bad}
        if bad:
            report["ascii_ok"] = False
            report["notes"].append(f"Non-ASCII bytes in {name}: {bad}")
        if name in sources and b".mp4" in raw:
            report["comments_ok"] = False
            report["notes"].append(f"Media filename in {name}")

    # Keep the old JSON key for summary.py. These are constant checks, not a full ABI test.
    hpp_txt = (cpp_dir / "tuner.hpp").read_text(encoding="latin-1")
    limits = {"minAnalysisHz": "16.0", "maxAnalysisHz": "4800.0", "harmonicCount": "4"}
    if uses_guarded_range(cpp_dir):
        limits.update(minAnalysisHz="13.5", maxAnalysisHz="4900.0",
                      minPolyAnalysisHz="16.0", maxPolyAnalysisHz="4800.0")
    report["expected_constants"] = limits
    for name, value in limits.items():
        pattern = rf"\b{re.escape(name)}\s*=\s*{re.escape(value)}\s*;"
        if not re.search(pattern, hpp_txt):
            report["abi_ok"] = False
            report["notes"].append(f"Constant changed in tuner.hpp: expected {name} = {value}")
    return report


def compile_core(cxx, cpp_dir, sources, build_dir, workers):
    def compile_one(item):
        index, src = item
        obj = build_dir / f"core_{index}.o"
        subprocess.run([cxx, *FLAGS, f"-I{cpp_dir}", "-c", str(cpp_dir / src), "-o", str(obj)],
                       check=True)
        return str(obj)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(compile_one, enumerate(sources)))


def count_checks(lines):
    passed = sum(line.startswith("[PASS]") for line in lines)
    failed = sum(line.startswith("[FAIL]") for line in lines)
    skipped = sum(line.startswith("[SKIP]") for line in lines)
    # Legato emits only a representative subset of successful permutations.
    summary = re.search(r"=== Suite 20 Summary:\s*(\d+)\s+passed,\s*(\d+)\s+failed\s*===",
                        "\n".join(lines))
    if summary:
        passed, failed = map(int, summary.groups())
    return passed, skipped, failed


def verify_jni_portable_slice(cpp_dir: pathlib.Path, build_dir: pathlib.Path, cxx: str) -> dict:
    bridge = cpp_dir / "android_jni_bridge.cpp"
    if not bridge.exists():
        return {"ran": False, "passed": True, "detail": "android_jni_bridge.cpp not in cpp_dir (skipped)"}
    txt = bridge.read_text(encoding="utf-8")
    if "const char* modeToJson" not in txt or "inline float applySmoothPreGainBlock" not in txt:
        return {"ran": True, "passed": False, "detail": "Expected StackJsonWriter / applySmoothPreGainBlock symbols missing"}
    s_idx = txt.index("const char* modeToJson")
    e_idx = txt.index("inline float applySmoothPreGainBlock")
    e2_idx = txt.index("\n}\n", e_idx) + 3
    portable_slice = txt[s_idx:e2_idx]

    harness = build_dir / "verify_jni_portable.cpp"
    exe = build_dir / "verify_jni_portable"
    harness.write_text(
        f"""#include "tuner.hpp"
#include <algorithm>
#include <cmath>
#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <iostream>
using namespace model110;
{portable_slice}
int main() {{
    float blk[256] = {{0.0f}};
    blk[5] = 0.25f;
    for (int i = 0; i < 256; ++i) if (i != 5) blk[i] = 0.008f * std::sin(0.1f * i);
    int hold = 0;
    float gAfter = applySmoothPreGainBlock(blk, 256, 15.5f, 15.5f, 0.25f, hold);
    if (gAfter < 10.0f || std::abs(blk[5]) > 0.89f) return 2;
    Frame f{{}};
    f.sequence = 42; f.mode = Mode::mono; f.activeMode = Mode::mono;
    f.matchedString = 3; f.stringCount = 4; f.mono.detection = Detection::tracked;
    f.mono.targetHz = 97.99886; f.mono.hz = 89.80; f.mono.cents = -151.312;
    for (std::size_t i = 0; i < harmonicCount; ++i) {{
        f.harmonics[i].order = static_cast<unsigned>(i + 1);
        f.harmonics[i].detection = Detection::tracked;
        f.harmonics[i].targetHz = 97.99886 * (i + 1);
        f.harmonics[i].hz = 89.80 * (i + 1);
    }}
    StackJsonWriter w;
    serializeFrameJson(f, w);
    std::cout << w.buf << "\\n";
    return 0;
}}
""",
        encoding="utf-8",
    )
    subprocess.run(
        [cxx, *FLAGS, f"-I{cpp_dir}", str(harness), "-o", str(exe)],
        check=True,
    )
    out = subprocess.run([str(exe)], check=True, capture_output=True, text=True).stdout.strip()
    parsed = json.loads(out)
    ok = parsed.get("sequence") == 42 and parsed.get("matchedString") == 3 and len(parsed.get("harmonics", [])) == 4
    return {"ran": True, "passed": ok, "json_bytes": len(out)}


def main() -> int:
    ap = argparse.ArgumentParser(description="Build and run the MODEL 110 host regression suites.")
    ap.add_argument("cpp_dir", type=pathlib.Path, help="Native source root (app/src/main/cpp)")
    ap.add_argument("out_dir", type=pathlib.Path, nargs="?", default=HERE / "replay" / "run",
                    help="Output directory for results.json and suite logs")
    ap.add_argument("--fixtures-dir", type=pathlib.Path, default=HERE / "fixtures",
                    help="Directory of 48 kHz mono float32 recordings")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--require-fixtures", action="store_true",
                      help="Require all 11 recordings listed in fixtures-sha256.txt")
    mode.add_argument("--no-fixtures", action="store_true", help="Disable recording replays")
    ap.add_argument("--legacy-cutoff", action="store_true", help="Require the original 4800 Hz rejection at A4=490 Hz")
    ap.add_argument("--only", nargs="+", default=[], help="Select suite names by substring")
    ap.add_argument("--cxx", default=os.environ.get("CXX", "g++"), help="C++17 host compiler")
    ap.add_argument("--jobs", type=int, default=min(MAX_JOBS, os.cpu_count() or 2),
                    help="Parallel compilation and suite workers (capped at 3)")
    ap.add_argument("--core-lib", type=pathlib.Path,
                    help="Link an existing host static library built from this source version")
    ap.add_argument("--dry-run", action="store_true", help="Validate inputs and list build plan only")
    args = ap.parse_args()
    cpp_dir = args.cpp_dir.resolve()
    out_dir = args.out_dir.resolve()
    workers = max(1, min(args.jobs, MAX_JOBS))
    fixtures = args.fixtures_dir.resolve()
    core_lib = args.core_lib.resolve() if args.core_lib else None
    if core_lib and not core_lib.is_file():
        ap.error(f"Missing host archive: {core_lib}")
    if args.require_fixtures:
        names = [line.split()[1] for line in (HERE / "fixtures-sha256.txt").read_text().splitlines()
                 if line.strip() and not line.lstrip().startswith("#")]
        missing = [name for name in names if not (fixtures / name).is_file()
                   or (fixtures / name).stat().st_size < 4096 * 4
                   or (fixtures / name).stat().st_size % 4]
        if missing:
            ap.error("Missing or invalid recordings: " + ", ".join(missing))

    started = time.monotonic()
    sources = core_sources(cpp_dir)
    hygiene = check_cpp_hygiene(cpp_dir, sources)
    if hygiene["notes"]:
        print("[HYGIENE FAIL]", *hygiene["notes"])
        return 1
    print(f"[HYGIENE OK] ASCII, public constants and media-name checks ({len(sources)} sources)")
    suites = sorted(SUITES_DIR.glob("test_*.cpp"))
    if args.only:
        suites = [s for s in suites if any(token in s.name for token in args.only)]
    if not (cpp_dir / "tone_synth.hpp").exists():
        if any(s.name == "test_tone_synth.cpp" for s in suites):
            print("[SKIP SUITE] Missing tone_synth.hpp")
        suites = [s for s in suites if s.name != "test_tone_synth.cpp"]
    if not suites:
        ap.error("No matching runnable suites")
    if args.dry_run:
        print(f"{args.cxx} {' '.join(FLAGS)} (jobs={workers})")
        print("Host archive:", core_lib or "compile from source")
        print("Sources:", *sources)
        print(f"Suites ({len(suites)}):", *(s.name for s in suites))
        return 0

    (out_dir / "logs").mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, MODEL110_FIXTURES_DIR=str(fixtures),
               MODEL110_REQUIRE_FIXTURES=str(int(args.require_fixtures)),
               MODEL110_NO_FIXTURES=str(int(args.no_fixtures)))
    with tempfile.TemporaryDirectory(prefix="model110_suites_") as tmp:
        build_dir = pathlib.Path(tmp)
        if core_lib:
            inputs = [str(core_lib)]
            compile_s = 0.0
            print(f"[PREBUILT] {core_lib} (core compilation skipped)")
        else:
            t0 = time.monotonic()
            inputs = compile_core(args.cxx, cpp_dir, sources, build_dir, workers)
            compile_s = round(time.monotonic() - t0, 3)
            print(f"[COMPILE OK] {len(inputs)} translation units in {compile_s}s")
        jni_res = verify_jni_portable_slice(cpp_dir, build_dir, args.cxx)
        if not jni_res["passed"]:
            print("[JNI PORTABLE FAIL]", jni_res)
            return 1
        if jni_res["ran"]:
            print(f"[JNI PORTABLE OK] pre-gain and frame JSON ({jni_res['json_bytes']}B)")
        else:
            print("[JNI PORTABLE SKIP]", jni_res["detail"])

        guarded_cutoff = uses_guarded_range(cpp_dir) and not args.legacy_cutoff

        def compile_and_run(src):
            exe = build_dir / src.stem
            # The archive must follow the test object for GNU ld.
            extra = ["-DMODEL110_GUARDED_C8"] if guarded_cutoff and src.name == "test_v005_mono_crossval_and_octave.cpp" else []
            subprocess.run([args.cxx, *FLAGS, *extra, f"-I{cpp_dir}", f"-I{SUITES_DIR}", str(src),
                            *inputs, "-o", str(exe), "-lm", "-pthread"], check=True)
            start = time.monotonic()
            proc = subprocess.run([str(exe)], env=env, capture_output=True, text=True)
            elapsed = round(time.monotonic() - start, 3)
            (out_dir / "logs" / f"{src.stem}.txt").write_text(proc.stdout + proc.stderr, encoding="utf-8")
            lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
            passed, skipped, failed = count_checks(lines)
            if proc.returncode != 0 and not failed:
                failed = 1
                lines.append(f"[FAIL] abnormal exit {proc.returncode}: {proc.stderr.strip()}")
            if not (passed or skipped or failed):
                failed = 1
                lines.append("[FAIL] no test results emitted")
            record = {
                "suite": src.name, "passed": failed == 0, "returncode": proc.returncode,
                "duration_s": elapsed, "active_checks_passed": passed,
                "optional_fixture_checks_skipped": skipped, "checks_failed": failed,
                "field_checks_passed": sum(line.startswith("[PASS] [FIELD]") for line in lines),
                "field_checks_failed": sum(line.startswith("[FAIL] [FIELD]") for line in lines),
                "lines": lines,
            }
            tag = "FAIL" if failed else "PASS"
            print(f"[{tag}] {src.name:<43} {elapsed:>6.2f}s  pass={passed} skip={skipped} fail={failed}",
                  flush=True)
            for line in lines:
                if line.startswith(("[FAIL]", "[SKIP]")):
                    print("       " + line, flush=True)
            return record

        # Run the timing benchmark without parallel suite traffic.
        timing = "test_v005_treble_sidecar_48k.cpp"
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            records = list(pool.map(compile_and_run, [s for s in suites if s.name != timing]))
        records.extend(compile_and_run(s) for s in suites if s.name == timing)
        records.sort(key=lambda r: r["suite"])

    failed_names = [r["suite"] for r in records if not r["passed"]]
    stats = {
        "guarded_cutoff": guarded_cutoff, "cpp_dir": str(cpp_dir), "core_sources": sources, "hygiene": hygiene,
        "core_lib": str(core_lib) if core_lib else None,
        "core_lib_sha256": hashlib.sha256(core_lib.read_bytes()).hexdigest() if core_lib else None,
        "compiler": args.cxx, "flags": FLAGS, "jobs": workers,
        "jni_portable": jni_res, "compile_tuner_seconds": compile_s,
        "total_seconds": round(time.monotonic() - started, 3),
        "suites_total": len(records), "suites_passed": len(records) - len(failed_names),
        "suites_failed": len(failed_names), "failed_suite_names": failed_names,
        "require_fixtures": args.require_fixtures, "no_fixtures": args.no_fixtures,
        "suites": records,
    }
    for key in ["active_checks_passed", "optional_fixture_checks_skipped", "checks_failed",
                "field_checks_passed", "field_checks_failed"]:
        stats[key] = sum(r[key] for r in records)
    (out_dir / "results.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8")
    print(f"\n=== SUMMARY: {stats['suites_passed']}/{stats['suites_total']} suites PASSED | "
          f"checks: {stats['active_checks_passed']} passed (including {stats['field_checks_passed']} field), "
          f"{stats['optional_fixture_checks_skipped']} fixture-skipped, {stats['checks_failed']} failed | "
          f"{stats['total_seconds']}s ===")
    return 1 if failed_names else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"[BUILD ERROR] {exc}")
