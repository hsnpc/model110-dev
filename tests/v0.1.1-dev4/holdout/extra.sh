#!/usr/bin/env bash
# Two candidate captures and the three-build plateau probe.
set -euo pipefail
: "${AUDIO:?}" "${SCRATCH:?}" "${FIRST_APP:?}" "${FIRST_CORE:?}" "${FINAL_APP:?}" "${FINAL_CORE:?}"
: "${BASE_APP:?}" "${BASE_CORE:?}"
here="$(cd "$(dirname "$0")" && pwd)"
dev="$(cd "$here/../../.." && pwd)"
export PYTHONPATH="$dev/tests/release18/prestudy/utils:$dev/tests/release16"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
root="$(realpath "$SCRATCH")"
first="$root/first"
if [[ "${1:-}" != "plateau" ]]; then
    SCRATCH="$first" FINAL_APP="$FIRST_APP" FINAL_CORE="$FIRST_CORE" \
        bash "$here/replay.sh" historical baseline4 confirm4
    python3 "$here/freeze.py" --first "$first" --final "$root" --out "$root/export"
fi
plan="$dev/validation/v0.1.1-dev4/holdout/plateau/plan.csv"
python3 "$here/plateau.py" --audio "$AUDIO" --out "$root/export/plateau" \
    --reuse-plan "$plan" --plan-sha d8948ae81f1c036e214f6212bb5c008886920b2bfee2d02b2e6c3cd62e4462e2 \
    --dev3-app "$BASE_APP" --dev3-core "$BASE_CORE" --first-app "$FIRST_APP" --first-core "$FIRST_CORE" \
    --dev4-app "$FINAL_APP" --dev4-core "$FINAL_CORE"
python3 "$here/plateau_score.py" "$root/export/plateau"
python3 "$here/audit.py" "$root/export"
