#!/usr/bin/env bash
# Replay release 15 with the frozen release 14 archive.
set -euo pipefail
cd "$(dirname "$0")/../../.."
R=tests/release15/range
export REGRESSION_REFERENCE=14
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export JOBS=${JOBS:-3}
export APP=${APP:-"$PWD/../InstrumentTuner110_Android"}
export AUDIO=${AUDIO:-"$PWD/../InstrumentTuner110_RealAudio"}
: "${LAB:?Specify an absolute scratch path}"
export REGRESSION_BASE="$LAB/ref"
export OLD_BIN="$LAB/old"
export BIN="$LAB/new"
export OUT="$LAB/out"
[[ "$LAB" = /* && "$(realpath -m "$LAB")/" != "$PWD/validation/"* ]]
[[ -z "${PYTHONOPTIMIZE:-}" ]]
mkdir -p "$OUT"
case "${1:-}" in
    setup)
        python3 tests/release10/regression/storage.py --archive validation/v014/regression --restore "$REGRESSION_BASE"
        python3 "$R/link.py" "$OLD_APP" "$OLD_CORE" "$OLD_BIN"
        python3 tests/release10/regression/baseline.py --base "$REGRESSION_BASE" --build "$OLD_BIN" \
            --audio "$AUDIO" --out "$OUT/v014-crosscheck.json"
        ;;
    cache)
        for part in native probes; do
            python3 tests/range8/cache.py --audio "$AUDIO" --plan "$REGRESSION_BASE/range/$part.csv" \
                --cache "$LAB/cache/$part" --jobs "$JOBS"
        done
        ;;
    link)
        python3 "$R/link.py" "$APP" "$NEW_CORE" "$BIN"
        ;;
    native|probes)
        if [[ -f "$LAB/cache/$1/manifest.json" ]]; then export CACHE="$LAB/cache"; else unset CACHE; fi
        python3 tests/release13/regression/prioritized.py "$1"
        ;;
    controlled|edges|audio|legacy|poly|strikes)
        bash tests/release10/regression/replay.sh "$1"
        ;;
    review) python3 "$R/review.py" ;;
    neighbors|descending)
        python3 "$R/$1.py" "$2"
        ;;
    mic)
        mkdir -p "$OUT/pro-mic"
        cp "$REGRESSION_BASE"/pro-mic/v014.{csv,json} "$OUT/pro-mic/"
        python3 "$R/pro_mic.py" v015
        python3 "$R/pro_mic.py" compare
        ;;
    audit)
        python3 "$R/timing.py"
        python3 "$R/audit.py"
        python3 "$R/isolated.py"
        ;;
    all)
        for part in setup link native probes controlled audio edges mic poly strikes legacy review audit; do
            bash "$R/replay.sh" "$part"
            if [[ "$part" == link ]]; then
                for step in v014 v015 compare; do
                    bash "$R/replay.sh" neighbors "$step"
                    bash "$R/replay.sh" descending "$step"
                done
            fi
        done
        ;;
    *) echo "Choose all, setup, cache, link, native, probes, controlled, audio, edges, poly, strikes, review, neighbors, descending, mic, legacy or audit." >&2; exit 2 ;;
esac
