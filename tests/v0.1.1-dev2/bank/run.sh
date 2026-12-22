#!/usr/bin/env bash
# Regenerate the host bank comparisons outside both delivery trees.
set -euo pipefail
: "${APP:?Android project}" "${AUDIO:?Expanded source recordings}" "${SCRATCH:?Dedicated workspace}"
HERE="$(cd "$(dirname "$0")" && pwd)"
export DEV="$(cd "$HERE/../../.." && pwd)"
cd "$DEV"
export A="$(realpath "$APP")" R="$(realpath "$AUDIO")"
mkdir -p "$SCRATCH"
s="$(realpath "$SCRATCH")"
export APP="$A" AUDIO="$R" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$DEV/tests/release18/prestudy/utils:$DEV/tests/release16"
export LAB="$s/lab" OUT="$s/pilot" BIN="$s/native" JOBS="${JOBS:-4}" TAIL_WORKERS="${JOBS:-4}"
t="$DEV/tests/v0.1.1-dev1/bank"
o="$s/results"
mkdir -p "$o" "$LAB"
case "${1:-all}" in
    all)
        steps='compile prepare main tails range controls score levels'
        if [[ -n "${BASE_CORE:-}" && -n "${BASE_APP:-}" ]]; then
            steps="$steps rings"
        fi
        steps="$steps compare"
        ;;
    *) steps="$*" ;;
esac
for stage in $steps; do
    printf '%s %s\n' "$stage" "$(date -u +%T)"
    case "$stage" in
        compile)
            python3 tests/range/native.py --app-root "$APP" --out "$BIN"
            ;;
        prepare)
            python3 tests/release17/decay/bank.py prep
            python3 "$HERE/verify_inputs.py" "$R" "$LAB" "${BASE_CACHE:--}" "$o/inputs.csv.gz"
            ;;
        main)
            python3 "$HERE/replay.py" --work "$LAB" --build "$BIN" --app "$APP" --jobs "$JOBS"
            ;;
        tails)
            mkdir -p "$s/tailbin" "$s/tailwork"
            cp "$BIN/core.a" "$s/tailbin/"
            (
                export B="$s/tailbin" W="$s/tailwork" O="$o/tails" LABEL=dev2
                for f in check overlap duet; do python3 "tests/release18/tails/$f.py"; done
            )
            python3 "$t/extra.py" --pcm "$LAB/pcm" --core "$BIN/core.a" --app "$APP" --out "$o" --jobs "$JOBS"
            ;;
        range)
            if [[ -f "$s/work/cache/manifest.json" ]]; then
                python3 tests/range8/cache.py --cache "$s/work/cache" --audio "$R" --build "$BIN" --out "$o/probes" --plan "$DEV/validation/v016/range/range/probes.csv" --jobs "$JOBS"
                continue
            fi
            python3 tests/range/run.py --audio "$R" --build "$BIN" --out "$o/probes" --plan "$DEV/validation/v016/range/range/probes.csv" --jobs "$JOBS"
            ;;
        controls)
            for f in acoustic field; do
                python3 tests/release18/controls/panels.py "$f" --app "$A" --audio "$R" --work "$s/work" --build "$BIN" --out "$o" --jobs "$(( JOBS > 1 ? 2 : 1 ))"
            done
            ;;
        score)
            python3 "$t/score.py" --work "$LAB" --out "$o" --build "$BIN" --app "$APP" --audio "$R" --wait 7200
            python3 "$t/pairs.py" "$o" --baseline "$DEV/validation/v0.1.1-dev1/bank"
            python3 "$t/bass.py" --work "$LAB" --out "$o" --build "$BIN"
            ;;
        rings)
            : "${BASE_APP:?Folder containing the 0.1.1-dev1 app}" "${BASE_CORE:?Original dev1 core.a}"
            python3 "$HERE/rings.py" --work "$LAB" --build "$BIN" --app "$APP" --out "$o" --base-app "$BASE_APP" --base-core "$BASE_CORE" --jobs "$JOBS"
            python3 "$HERE/displacements.py" --work "$LAB" --build "$BIN" --out "$o"
            python3 "$HERE/peaks.py" --work "$LAB" --build "$BIN" --out "$o"
            ;;
        levels)
            cp "$DEV/validation/v0.1.1-dev1/bank/treble-lines.csv" "$o"
            python3 "$t/levels.py" --pcm "$LAB/pcm" --bin "$s/tailbin" --out "$o" --jobs "$JOBS"
            ;;
        compare)
            python3 "$HERE/compare.py" --work "$LAB" --build "$BIN" --out "$o"
            ;;
        *) echo "Unsupported panel $stage" >&2; exit 2 ;;
    esac
done
