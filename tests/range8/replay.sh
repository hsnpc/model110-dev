#!/usr/bin/env bash
# Replays use the published v0.0.7 plans and the executable supplied in BIN.
set -eu
cd "$(dirname "$0")/../.."
DEV=$(pwd)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
AUDIO=${AUDIO:-"$DEV/../InstrumentTuner110_RealAudio"}
BIN=${BIN:-"$DEV/build/production8"}
OUT=${OUT:-"$DEV/build/replay8"}
JOBS=${JOBS:-3}
BASE="$DEV/validation/v007"
R="$OUT/range"
L="$OUT/real"
if [[ "$OUT" != /* || "$BIN" != /* || "$AUDIO" != /* || "$(realpath -m "$OUT")" == "$BASE" ]]; then
    echo "Use absolute paths and keep the reference directory intact" >&2
    exit 1
fi
mkdir -p "$OUT"
case "${1:-help}" in
  cache)
    : "${CACHE:?Set CACHE to a scratch folder outside the Dev kit}"
    for part in probes native; do
        python3 tests/range8/cache.py --audio "$AUDIO" --plan "$BASE/range/$part.csv" --cache "$CACHE/$part" --jobs "$JOBS"
    done ;;
  native|probes)
    mkdir -p "$R"
    cp "$BASE/range/$1.csv" "$R/"
    entry=(tests/range/run.py)
    if [[ -n "${CACHE:-}" ]]; then
        entry=(tests/range8/cache.py --cache "$CACHE/$1")
    fi
    python3 "${entry[@]}" --audio "$AUDIO" --plan "$R/$1.csv" --out "$R/$1" --build "$BIN" --jobs "$JOBS" ;;
  controlled)
    python3 tests/range/controlled.py --build "$BIN" --out "$R/controlled" --jobs "$JOBS" ;;
  report)
    cp "$BASE/range/catalog.csv" "$R/"
    python3 tests/range/report.py --root "$R" --compare "$BASE/range"
    python3 tests/range/verify_run.py --root "$R" --audio "$AUDIO" > "$R/integrity.json"
    python3 tests/range8/compare.py --out "$OUT"
    python3 tests/range8/transitions.py --root "$R" ;;
  legacy)
    T=$(mktemp -d)
    trap 'rm -rf "$T"' EXIT
    cp validation/real/clips.csv "$T/"
    ln -s "$AUDIO/clips" "$T/clips"
    python3 tests/real/alignment.py --corpus "$T" --out "$L" --play "$BIN/play" --jobs "$JOBS"
    python3 tests/real/handoff.py --corpus "$T" --out "$L" --play "$BIN/play"
    python3 tests/real/measure.py --corpus "$T" --out "$L" --play "$BIN/play" --jobs "$JOBS"
    python3 tests/real/summarize.py --corpus "$T" --run "$L"
    python3 tests/real/continuity.py --run "$L"
    python3 tests/real/compare.py --base "$BASE/real" --run "$L"
    python3 tests/range8/decay.py --out "$OUT"
    python3 tests/range8/legacy.py --out "$OUT" ;;
  *) echo "Choose cache, native, probes, controlled, report or legacy" >&2; exit 1 ;;
esac
