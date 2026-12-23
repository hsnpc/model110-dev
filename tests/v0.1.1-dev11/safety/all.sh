#!/usr/bin/env bash
# Run all native checks in a fresh scratch directory or reuse a completed dev10 comparison.
set -euo pipefail
: "${APP6:?dev6 Android project}" "${APP9:?dev9 Android project}" "${APP10:?dev10 Android project}" "${APP11:?dev11 Android project}"
: "${AUDIO:?recording bank}" "${SCRATCH:?clean absolute working directory}"
here="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$here/../../.." && pwd)"
prior="$d/tests/v0.1.1-dev10/safety"
w="$SCRATCH"
out="${OUT:-$w/report}"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 JOBS="${JOBS:-2}"
export PYTHONPATH="$d/tests/release18/prestudy/utils:$d/tests/release16"
export BASE10="$w/base/dev10/native"
export NATIVE11="${NATIVE11:-$w/native}"
mkdir -p "$w" "$out"
if [[ ! -d "$w/base" ]]; then
    SCRATCH="$w/base" OUT="$w/base/report" bash "$prior/replay.sh"
fi
python3 "$here/match.py" "$w" "$w/controls" base
python3 "$here/recorded.py" "$AUDIO" - "$w/recorded/plan" --plan
function new_panels() {
    local version="$1" app="$2" native="$3"
    python3 "$here/recorded.py" "$AUDIO" "$native/continuity" "$w/recorded/$version"
    python3 "$here/late.py" "$AUDIO" "$w/late" "$version" "$app" "$native/core.a"
}
new_panels dev9 "$APP9" "$w/base/dev9/native"
new_panels dev10 "$APP10" "$BASE10"
python3 "$here/recorded_score.py" "$w/recorded" "$w/controls/recorded" dev9 dev10
python3 "$here/late_score.py" "$w/late" "$w/controls/late" dev9 dev10
common=(beats expanded trough deep reversals short boundary focus gaps limit stress blind confirm extended sweep)
other=(continuity valley drift neighbor cancel step slow)
bash "$here/replay.sh" observer build "${common[@]}"
if [[ ! -f "$NATIVE11/core.a" ]]; then
    python3 "$d/tests/range/native.py" --app-root "$APP11" --out "$NATIVE11"
fi
bash "$here/replay.sh" final build
new_panels dev11 "$APP11" "$w/final/dev10/native"
python3 "$here/recorded_score.py" "$w/recorded" "$out/recorded" dev9 dev10 dev11
python3 "$here/late_score.py" "$w/late" "$out/late" dev9 dev10 dev11
python3 "$here/stationary.py" "$out/stationary" "$APP9" "$w/base/dev9/native/core.a" \
    "$APP10" "$BASE10/core.a" "$APP11" "$w/final/dev10/native/core.a"
bash "$here/replay.sh" final "${common[@]}" "${other[@]}"
python3 "$d/tests/v0.1.1-dev1/beats/verify.py" "$w/final/dev10/results/beats"
python3 "$here/match.py" "$w" "$out" release
python3 "$here/verify.py" "$out"
