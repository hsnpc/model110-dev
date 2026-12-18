#!/usr/bin/env python3
"""Build once and run the portable v0.0.6 checks. No Android SDK required."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from gemini.run_suites import compile_core, core_sources, FLAGS

HERE = Path(__file__).resolve().parent
DEFAULT_APP = HERE.parents[1] / "InstrumentTuner110_Android"


def run(*cmd, **kwargs):
    subprocess.run([str(x) for x in cmd], check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-root", type=Path, default=DEFAULT_APP,
                        help="Android project directory containing app/ (default: sibling InstrumentTuner110_Android)")
    parser.add_argument("--out", type=Path, default=HERE.parent / "build" / "host")
    parser.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    parser.add_argument("--jobs", type=int, choices=(1, 2, 3), default=3)
    parser.add_argument("--daily-only", action="store_true", help="Skip the extended Gemini suites")
    args = parser.parse_args()
    args.app_root = args.app_root.resolve()
    cpp = args.app_root / "app/src/main/cpp"
    if not (cpp / "tuner.hpp").is_file():
        parser.error(f"Missing {cpp / 'tuner.hpp'}. Extract the Android ZIP alongside the Dev folder or set --app-root.")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    lib = out / "libtuner110_core.a"
    sources = core_sources(cpp)
    print("Compiling", len(sources), "translation units", flush=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        objects = compile_core(args.cxx, cpp, sources, work, args.jobs)
        run(os.environ.get("AR", "ar"), "rcs", work / lib.name, *objects)
        (work / lib.name).replace(lib)
        run(args.cxx, *FLAGS, "-I" + str(cpp), HERE / "mono" / "transitions.cpp", lib,
            "-o", work / "transitions")
        with (out / "transitions.csv").open("w", encoding="utf-8") as stream:
            run(work / "transitions", stdout=stream)
        print("PASS 36 treble transitions", flush=True)
        run(sys.executable, HERE / "mono" / "run.py", "--app-root", args.app_root,
            "--core-lib", lib, "--cxx", args.cxx,
            "--csv", out / "trials.csv", "--frames", out / "frames.csv")
        if not args.daily_only:
            run(sys.executable, HERE / "gemini" / "run_suites.py", cpp, out / "suites",
                "--cxx", args.cxx, "--jobs", args.jobs, "--core-lib", lib, "--no-fixtures")
    print("Results:", out)


if __name__ == "__main__":
    main()

