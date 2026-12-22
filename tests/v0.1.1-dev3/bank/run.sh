#!/usr/bin/env bash
# Direct host replay. Only source PCM and archived reference tables may be reused.
set -euo pipefail
: "${APP:?Android project}" "${AUDIO:?Expanded recording bank}" "${SCRATCH:?Fresh working directory}"
here="$(cd "$(dirname "$0")" && pwd)"
export DEV="$(cd "$here/../../.." && pwd)"
export APP="$(realpath "$APP")" AUDIO="$(realpath "$AUDIO")" JOBS="${JOBS:-6}"
mkdir -p "$SCRATCH"
export SCRATCH="$(realpath "$SCRATCH")"
export BASE_CORE="${BASE_CORE:-$SCRATCH/previous/core.a}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$DEV/tests/release18/prestudy/utils:$DEV/tests/release16"
cd "$DEV"
old="$DEV/tests/v0.1.1-dev2/bank"
score="$DEV/tests/v0.1.1-dev1/bank"
export LAB="$SCRATCH/lab" BIN="$SCRATCH/native" OUT="$SCRATCH/pilot"
out="$SCRATCH/results"
mkdir -p "$out" "$LAB"
if (( $# == 0 )); then set -- prepare compile main controls range tails score levels compare; fi
for stage in "$@"; do
    printf '%s %s\n' "$stage" "$(date -u +%T)"
    case "$stage" in
        prepare)
            if [[ ! -d "$LAB/pcm" ]]; then
                python3 tests/release17/decay/bank.py prep
            fi
            python3 "$old/verify_inputs.py" "$AUDIO" "$LAB" "${DEV1_CACHE:--}" "$out/inputs.csv.gz"
            opts=()
            if [[ -n "${DEV2_CACHE:-}" ]]; then opts+=(--cache "$DEV2_CACHE"); fi
            if [[ -n "${DEV2_RESULTS:-}" ]]; then opts+=(--results "$DEV2_RESULTS"); fi
            python3 "$here/baseline.py" --root "$SCRATCH/base" --inputs "$out/inputs.csv.gz" "${opts[@]}"
            ;;
        compile)
            : "${BASE_APP:?Original dev2 Android project}"
            if [[ ! -f "$BASE_CORE" ]]; then
                python3 tests/range/native.py --app-root "$BASE_APP" --out "$(dirname "$BASE_CORE")"
            fi
            python3 tests/range/native.py --app-root "$APP" --out "$BIN"
            ;;
        main)
            if [[ -e "$LAB/cache" ]]; then
                echo "Use a fresh SCRATCH folder for each full candidate run." >&2
                exit 2
            fi
            python3 "$old/replay.py" --work "$LAB" --build "$BIN" --app "$APP" --jobs "$JOBS"
            ;;
        controls|range|tails|levels)
            # Keep the exact dev2 job plans, host drivers and historical filenames.
            bash "$old/run.sh" "$stage"
            ;;
        score)
            python3 "$score/score.py" --work "$LAB" --out "$out" --build "$BIN" --app "$APP" --audio "$AUDIO" --wait 7200
            python3 "$score/pairs.py" "$out" --baseline "$SCRATCH/base/bank"
            python3 "$score/bass.py" --work "$LAB" --out "$out" --build "$BIN"
            ;;
        compare)
            : "${BASE_APP:?Original dev2 Android project}"
            headers="$APP"
            if [[ -d "$SCRATCH/frozen-app" ]]; then headers="$SCRATCH/frozen-app"; fi
            python3 "$here/audit.py" --root "$SCRATCH" --app "$headers" --base-app "$BASE_APP" --base-core "$BASE_CORE" --jobs "$JOBS"
            ;;
        *) echo "Unknown stage $stage" >&2; exit 2 ;;
    esac
done
