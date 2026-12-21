#!/bin/bash
# Use one native worker by default, or opt in to separate generators.
set -euo pipefail
: "${APP:?}" "${CORE:?}" "${AUDIO:?}" "${SCRATCH:?}" "${VERSION:?}" "${RESULTS:?}"
p=tests/release16/motion
mkdir -p "$SCRATCH"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
if [[ "${MOTION_JOBS:-1}" == 1 ]]; then
    bash "$p/legacy.sh"
    bash "$p/extended.sh"
elif [[ "$MOTION_JOBS" == 2 ]]; then
    bash "$p/legacy.sh" > "$SCRATCH/legacy.log" 2>&1 &
    legacy=$!
    bash "$p/extended.sh"
    wait "$legacy"
else
    echo "MOTION_JOBS must be 1 or 2" >&2
    exit 2
fi
python3 "$p/score16.py" --scratch "$SCRATCH" --tag "$VERSION" --out "$RESULTS"
if [[ "$VERSION" == v016 ]]; then
    python3 "$p/legacy_delta.py" "$RESULTS"
    python3 "$p/eligibility.py" "$RESULTS"
    python3 "$p/check.py" "$RESULTS"
fi
