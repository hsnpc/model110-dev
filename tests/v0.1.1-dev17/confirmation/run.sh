#!/usr/bin/env bash
# The original and candidate apps use separate host-core archives.
set -euo pipefail
: "${DEV:?}" "${APP15:?}" "${APP16:?}" "${APP17:?}" "${AUDIO:?}" "${SCRATCH:?}"
HERE=$(cd "$(dirname "$0")" && pwd)
T="$DEV/tests/v0.1.1-dev16"
V="$DEV/validation/v0.1.1-dev16"
export OUT="${OUT:-$SCRATCH/confirmation17}" CACHE="${CACHE:-$SCRATCH/cache17}"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 JOBS="${JOBS:-2}"
export PYTHONPATH="$HERE:$T:$DEV/tests/v0.1.1-dev15:$DEV/tests/v0.1.1-dev14:$DEV/tests/release18/prestudy/utils:$DEV/tests/release16:$DEV/tests/v0.1.1-dev12:$DEV/tests/v0.1.1-dev11:$DEV/tests/v0.1.1-dev10:$DEV/tests/v0.1.1-dev9:$DEV/tests/v0.1.1-dev6"
for i in 15 16; do export "CORE$i=$SCRATCH/dev$i/native/core.a"; done
export CANDIDATE_HOME="${CANDIDATE_HOME:-$SCRATCH/dev17}"
export CORE17="$CANDIDATE_HOME/native/core.a"
mkdir -p "$OUT" "$CACHE"
for stage; do
    case "$stage" in
    build)
        for i in 15 16 17; do
            v="APP$i"
            home="$SCRATCH/dev$i"
            if [ "$i" = 17 ]; then home="$CANDIDATE_HOME"; fi
            python "$DEV/tests/range/native.py" --app-root "${!v}" --out "$home/native"
        done
        python - <<'PY'
from render import *
for v in ('15','16','17'):
    p.c.driver(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),Path(os.environ['CANDIDATE_HOME']) if v=='17' else W/('dev'+v))
PY
        ;;
    inputs)
        python "$HERE/confirm_inputs.py"
        python "$HERE/calibration.py" freeze
        ;;
    baseline)
        python "$T/confirmation/replay.py" 15 "$CACHE/prior" "$CACHE/control-cache"
        cmp "$CACHE/prior/jobs15.csv" "$V/confirmation/jobs15.csv"
        python "$HERE/prior.py" 16
        python "$HERE/gaps.py" 16
        python "$HERE/veto.py" 16
        python "$HERE/shifts.py" 16
        ;;
    blind)
        python "$HERE/blind_cache.py" build
        python "$HERE/blind_cache.py" 0 1
        ;;
    component)
        python "$HERE/gaps.py" 17
        python "$HERE/veto.py" 17
        python "$HERE/shifts.py" 17
        python "$HERE/shift_stats.py" 17
        ;;
    confirm)
        python "$HERE/exclusion.py"
        python "$HERE/score_reserve.py" "${CANDIDATE_SHA:?set frozen native archive SHA-256}"
        python "$HERE/summarize_confirmation.py"
        ;;
    verify)
        python "$HERE/verify_results.py"
        ;;
    prior-delta)
        python "$HERE/prior_delta.py"
        ;;
    additional)
        python "$HERE/prior.py" 17
        python "$HERE/prior.py" prior
        python "$HERE/horizon17.py"
        python "$HERE/calibration.py" dd5534a69e3f70db3e772904657a5bf75d78028f1359497513f015b86c69b06b
        python "$HERE/calibration_summary.py"
        ;;
    *) echo "Unknown stage $stage" >&2; exit 2;;
    esac
done
