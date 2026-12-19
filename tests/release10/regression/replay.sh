#!/usr/bin/env bash
# The candidate output directory is a separate build directory until validation finishes.
set -euo pipefail
cd "$(dirname "$0")/../../.."
DEV=$(pwd)
export APP=${APP:-"$DEV/../InstrumentTuner110_Android"}
export AUDIO=${AUDIO:-"$DEV/../InstrumentTuner110_RealAudio"}
: "${BIN:?Candidate native build directory}"
: "${OLD_BIN:?Baseline native build directory}"
: "${OUT:?Use a fresh output directory}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export JOBS=${JOBS:-2}
for folder in "$OUT" "$BIN" "$OLD_BIN" "$AUDIO" "$APP"; do
    [[ "$folder" == /* ]] || { echo "Use absolute paths" >&2; exit 2; }
done
[[ "$(realpath -m "$OUT")" != "$DEV/validation/"* ]]
mkdir -p "$OUT"
if [[ -e "$OUT/STOP" ]]; then echo "Stopped before $1" >&2; exit 125; fi
export REGRESSION_REFERENCE=${REGRESSION_REFERENCE:-9}
printf -v reference 'v%03d' "$REGRESSION_REFERENCE"
printf -v candidate '%03d' "$((REGRESSION_REFERENCE + 1))"
export REGRESSION_BASE=${REGRESSION_BASE:-"$DEV/validation/$reference/regression"}
BASE="$REGRESSION_BASE"
[[ "$BASE" == /* && -s "$BASE/range/catalog.csv" ]]
[[ "$(realpath -m "$OUT")/" != "$(realpath -m "$BASE")/"* ]]
HERE=tests/release10/regression
case "$1" in
    daily|live|gemini|dynamics)
        python3 tests/release9/guard.py --app "$APP" --audio "$AUDIO" --build "$BIN" --out "$OUT" --jobs "$((JOBS<2 ? 1 : 2))" "$1" ;;
    native|probes|controlled)
        bash tests/range8/replay.sh "$1"
        python3 "$HERE/compare.py" "$1" ;;
    audio)
        mkdir -p "$OUT/range"
        cp "$BASE/range/catalog.csv" "$OUT/range/"
        python3 tests/range/verify_run.py --root "$OUT/range" --audio "$AUDIO" > "$OUT/range/integrity.json" ;;
    overtones)
        python3 tests/trace8/overtones.py --play "$BIN/play" --out "$OUT/overtones${candidate}.csv" ;;
    strikes)
        python3 tests/trace8/strikes.py "$OLD_BIN/jobs" "$BIN/jobs" "$OUT/strikes.csv" ;;
    legacy)
        T=$(mktemp -d)
        trap 'rm -rf "$T"' EXIT
        cp validation/real/clips.csv "$T/"
        ln -s "$AUDIO/clips" "$T/clips"
        python3 tests/real/alignment.py --corpus "$T" --out "$OUT/real" --play "$BIN/play" --jobs "$JOBS"
        python3 tests/real/handoff.py --corpus "$T" --out "$OUT/real" --play "$BIN/play"
        python3 tests/real/measure.py --corpus "$T" --out "$OUT/real" --play "$BIN/play" --jobs "$JOBS"
        python3 tests/real/summarize.py --corpus "$T" --run "$OUT/real"
        python3 tests/real/continuity.py --run "$OUT/real"
        python3 tests/real/compare.py --base "$BASE/real" --run "$OUT/real"
        python3 "$HERE/compare.py" legacy ;;
    edges|poly|summary) python3 "$HERE/compare.py" "$1" ;;
    *) echo "Unknown stage $1" >&2; exit 1 ;;
esac
