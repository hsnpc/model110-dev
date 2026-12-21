#!/usr/bin/env bash
# Run from the development kit root using a new, external LAB directory.
set -euo pipefail
cd "$(dirname "$0")/../../.."
: "${LAB:?Set LAB to a fresh absolute scratch folder}"
: "${OLD_APP:?Set OLD_APP to the v0.0.15 Android source root}"
export APP=${APP:-"$(realpath ../InstrumentTuner110_Android)"}
export AUDIO=${AUDIO:-"$(realpath ../InstrumentTuner110_RealAudio)"}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export JOBS=${JOBS:-3}
export OLD_BIN="$LAB/batch" BIN="$LAB/final" OUT="$LAB/report"
export REGRESSION_BASE="$LAB/reference" REGRESSION_REFERENCE=15
export CACHE="$LAB/cache"
[[ "$LAB" == /* && "$(realpath -m "$LAB")/" != "$PWD/"* && -z "${PYTHONOPTIMIZE:-}" ]]
T=tests/release16
P=tests/release10/regression
REF="$REGRESSION_BASE/range"
mkdir -p "$OUT/range" "$LAB/gates"
case "${1:-all}" in
    setup)
        python3 "$P/storage.py" --archive validation/v015/range --restore "$REGRESSION_BASE"
        python3 tests/range/native.py --app-root "$OLD_APP" --out "$OLD_BIN"
        python3 "$P/baseline.py" --base "$REGRESSION_BASE" --audio "$AUDIO" --build "$OLD_BIN" --out "$OUT/v015-crosscheck.json"
        cp "$REF"/{catalog,native,probes}.csv "$OUT/range/"
        for panel in native probes; do
            python3 tests/range8/cache.py --audio "$AUDIO" --plan "$REF/$panel.csv" --cache "$CACHE/$panel" --jobs "$JOBS"
        done
        ;;
    trace)
        python3 "$T/gates/instrument.py" "$OLD_APP" "$OLD_BIN"
        python3 "$T/gates/play.py" "$REF" "$LAB" "$LAB/gates" trace "$JOBS"
        python3 "$T/gates/design.py" "$REF" "$LAB/gates"
        ;;
    ablate)
        for part in focus other pairs raw shifted; do
            python3 "$T/gates/play.py" "$REF" "$LAB" "$LAB/gates" "$part" "$JOBS"
        done
        python3 "$T/gates/report.py" "$REF" "$LAB/gates"
        python3 "$T/gates/interactions.py" "$LAB/gates" plan
        python3 "$T/gates/play.py" "$REF" "$LAB" "$LAB/gates" closure "$JOBS"
        python3 "$T/gates/interactions.py" "$LAB/gates"
        python3 "$T/gates/paired_controls.py" "$LAB/gates" plan
        python3 "$T/gates/play.py" "$REF" "$LAB" "$LAB/gates" mask "$JOBS"
        python3 "$T/gates/paired_controls.py" "$LAB/gates"
        python3 "$T/gates/viewer.py" "$LAB/gates"
        ;;
    build)
        python3 tests/range/native.py --app-root "$APP" --out "$BIN" ;;
    native|probes)
        python3 tests/range8/cache.py --audio "$AUDIO" --plan "$REF/$1.csv" --cache "$CACHE/$1" \
            --build "$BIN" --out "$OUT/range/$1" --jobs "$JOBS"
        python3 "$P/compare.py" "$1" ;;
    controlled)
        python3 tests/range/controlled.py --build "$BIN" --out "$OUT/range/controlled"
        python3 "$P/compare.py" controlled ;;
    transfer) python3 "$T/range/transfer.py" ;;
    audio|poly|legacy|edges|strikes|overtones)
        bash "$P/replay.sh" "$1" ;;
    mic)
        mkdir -p "$OUT/pro-mic"
        cp "$REGRESSION_BASE"/pro-mic/v015.{csv,json} "$OUT/pro-mic/"
        python3 "$T/range/pro_mic.py" v016
        python3 "$T/range/pro_mic.py" compare ;;
    audit)
        python3 "$T/range/timing.py"
        python3 "$T/range/audit.py"
        python3 "$T/range/isolated.py"
        python3 "$T/range/late.py" ;;
    all)
        for stage in setup trace ablate build native probes controlled audio mic transfer legacy edges poly strikes overtones audit; do
            bash "$T/range/replay.sh" "$stage"
        done ;;
    *) echo "Unknown replay stage" >&2; exit 2 ;;
esac
