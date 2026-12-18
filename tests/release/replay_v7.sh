#!/usr/bin/env bash
# Run one stage at a time. Use the same app and binary directory for each stage.
set -eu
cd "$(dirname "$0")/../.."
DEV=$(pwd)
APP=${APP:-"$DEV/../InstrumentTuner110_Android"}
AUDIO=${AUDIO:-"$DEV/../InstrumentTuner110_RealAudio"}
OUT=${OUT:-"$DEV/build/replay"}
BIN=${BIN:-"$DEV/build/production"}
JOBS=${JOBS:-3}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
R="$OUT/range"
B="$DEV/validation/range"
D="$OUT/dynamics"
mkdir -p "$OUT"
case "${1:-help}" in
  build)
    mkdir -p "$BIN"
    python3 tests/range/native.py --app-root "$APP" --out "$BIN"
    (cd "$APP" && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum) > "$OUT/app-files.sha256"
    cp "$BIN/build.json" "$OUT/build.json"
    ;;
  host)
    python3 tests/verify.py --app-root "$APP" --out "$OUT/host" --jobs "$((JOBS>3?3:JOBS))" --core-lib "$BIN/core.a" ;;
  edges)
    python3 tests/edges/replay.py --app-root "$APP" --out "$OUT/edges" --core-lib "$BIN/core.a" --jobs "$JOBS" ;;
  dynamics)
    cd tests/dynamics
    python3 dynamics.py --app-root "$APP" --core-lib "$BIN/core.a" --out "$D"
    python3 score.py --run "$D"
    python3 phase.py --run "$D"
    python3 gaps.py --app-root "$APP" --core-lib "$BIN/core.a" --out "$D"
    python3 recorded_turns.py --app-root "$APP" --corpus "$AUDIO" --core-lib "$BIN/core.a" --out "$D" ;;
  native|probes)
    mkdir -p "$R"
    cp "$B/$1.csv" "$R/"
    python3 tests/range/run.py --audio "$AUDIO" --plan "$R/$1.csv" --out "$R/$1" --build "$BIN" --jobs "$JOBS" ;;
  controlled)
    python3 tests/range/controlled.py --build "$BIN" --out "$R/controlled" --jobs "$JOBS" ;;
  report)
    cp "$B/catalog.csv" "$R/"
    python3 tests/range/report.py --root "$R" --compare "$B"
    python3 tests/range/verify_run.py --root "$R" --audio "$AUDIO" > "$R/integrity.json" ;;
  legacy)
    L="$OUT/real"
    M=$(mktemp -d)
    trap 'rm -rf "$M"' EXIT
    cp validation/real/clips.csv "$M/"
    ln -s "$AUDIO/clips" "$M/clips"
    cd tests/real
    python3 measure.py --corpus "$M" --out "$L" --play "$BIN/play" --jobs "$JOBS"
    python3 summarize.py --corpus "$M" --run "$L"
    python3 continuity.py --run "$L"
    python3 compare.py --run "$L"
    python3 alignment.py --corpus "$M" --out "$L" --play "$BIN/play" --jobs "$JOBS"
    python3 handoff.py --corpus "$M" --out "$L" --play "$BIN/play" ;;
  *) echo 'Choose one stage from build host edges dynamics native probes controlled report legacy' >&2; exit 1 ;;
esac
