#!/usr/bin/env bash
# Compare two complete host replays. All candidate streams are played directly.
set -euo pipefail
: "${APP:?Candidate Android project}" "${BASE_APP:?Original dev4 Android project}"
: "${AUDIO:?Expanded recording bank}" "${SCRATCH:?Fresh working directory}"
here="$(cd "$(dirname "$0")" && pwd)"
export DEV="$(cd "$here/../../.." && pwd)"
mkdir -p "$SCRATCH"
export SCRATCH="$(realpath "$SCRATCH")"
export BASE_CORE="${BASE_CORE:-$SCRATCH/previous/core.a}"
export JOBS="${JOBS:-6}" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$DEV/tests/release18/prestudy/utils:$DEV/tests/release16"
mkdir -p "$SCRATCH/lab" "$SCRATCH/results"
cd "$DEV"
if (( $# == 0 )); then set -- prepare compile main controls range tails score levels compare; fi
for stage in "$@"; do
    if [[ "$stage" == compare ]]; then
        if [[ ! -f "$SCRATCH/fixed-dev4/records.csv" ]]; then
            python3 "$here/harmonic.py" --root "$SCRATCH" --app "$BASE_APP" --core "$BASE_CORE" --stage dev4 --jobs "$JOBS"
        fi
    fi
    case "$stage" in
        prepare)
            export LAB="$SCRATCH/lab" BIN="$SCRATCH/native" OUT="$SCRATCH/pilot"
            if [[ ! -d "$LAB/pcm" ]]; then
                python3 tests/release17/decay/bank.py prep
            fi
            python3 tests/v0.1.1-dev2/bank/verify_inputs.py "$AUDIO" "$LAB" - "$SCRATCH/results/inputs.csv.gz"
            opts=()
            if [[ -n "${DEV4_CACHE:-}" ]]; then opts+=(--cache "$DEV4_CACHE"); fi
            if [[ -n "${DEV4_RESULTS:-}" ]]; then opts+=(--live "$DEV4_RESULTS"); fi
            python3 "$here/reference.py" --root "$SCRATCH" "${opts[@]}"
            ;;
        compile|main|controls|range|tails|levels|score)
            bash tests/v0.1.1-dev3/bank/run.sh "$stage"
            ;;
        compare)
            python3 "$here/assess.py" --root "$SCRATCH" --app "$APP" --base-app "$BASE_APP" --base-core "$BASE_CORE" --jobs "$JOBS"
            python3 "$here/harmonic.py" --root "$SCRATCH" --app "$APP" --core "$SCRATCH/native/core.a" --stage dev5 --jobs "$JOBS"
            ;;
        *) echo "Unknown stage $stage" >&2; exit 2 ;;
    esac
done
