#!/usr/bin/env bash
# Replay matching trials on the supplied candidate archive. Return failures
# without deleting diagnostics. The baseline validation folder is read only.
set -eu
cd "$(dirname "$0")/../.."
DEV=$(pwd)
APP=${APP:-"$DEV/../InstrumentTuner110_Android"}
AUDIO=${AUDIO:-"$DEV/../InstrumentTuner110_RealAudio"}
: "${BIN:?Set BIN to a compiled candidate directory}"
: "${OUT:?Set OUT to a new candidate result directory}"
JOBS=${JOBS:-1}
[[ "$JOBS" == 1 || "$JOBS" == 2 ]]
BASE="$DEV/validation/v008"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$OUT"
[[ "$(realpath "$OUT")" != "$BASE" && "$(realpath "$OUT")" != "$BASE/"* ]]
G=(python3 tests/release9/guard.py --app "$APP" --audio "$AUDIO" --build "$BIN" --out "$OUT" --jobs "$JOBS")
case "$1" in
  daily|gemini|live|edges|dynamics) "${G[@]}" "$1" ;;
  guard-report) "${G[@]}" report ;;
  native|probes|controlled)
    # Existing renderers and replay plans remain unchanged.
    export APP AUDIO BIN OUT JOBS
    bash tests/range8/replay.sh "$1" ;;
  range-report)
    cp "$BASE/range/catalog.csv" "$OUT/range/catalog.csv"
    shift
    python3 tests/release9/range_report.py --out "$OUT" --audio "$AUDIO" "$@" ;;
  legacy)
    export APP AUDIO BIN OUT JOBS
    bash tests/range8/replay.sh legacy
    python3 tests/real/compare.py --base "$BASE/real" --run "$OUT/real"
    python3 tests/release9/legacy_report.py --out "$OUT" ;;
  poly)
    python3 tests/release9/poly.py --app "$APP" --build "$BIN" --old-build "${OLD_BIN:?Set OLD_BIN to a v0.0.8 build}" --out "$OUT/poly" ;;
  *) echo "Choose daily, gemini, live, edges, dynamics, guard-report, native, probes, controlled, range-report, legacy or poly" >&2; exit 1 ;;
esac
