#!/usr/bin/env bash
# Replay a candidate against archived dev1 observations with the same input hashes.
set -euo pipefail
: "${APP:?Android project}" "${AUDIO:?Expanded audio directory}" "${CORE:?Native core.a}" "${SCRATCH:?Empty work directory}"
here="$(cd "$(dirname "$0")" && pwd)"
pkg="$(cd "$here/../../../validation/v0.1.1-dev2/reversals" && pwd)"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 "$here/test_score.py"
for suffix in "" "/transfer" "/confirm" "/confirm/transfer"; do
    opts=()
    if [[ "$suffix" = /confirm* ]]; then opts+=(--confirm); fi
    if [[ "$suffix" = */transfer ]]; then opts+=(--transfer); fi
    old="$SCRATCH/old$suffix"
    new="$SCRATCH/new$suffix"
    python3 "$here/capture.py" --audio "$AUDIO" --app "$APP" --core "$CORE" --work "$new" --jobs "${JOBS:-2}" "${opts[@]}"
    python3 "$here/reference.py" --work "$new" --out "$old" --package "$pkg$suffix"
    python3 "$here/compare.py" --dev1 "$old" --dev2 "$new" --out "$SCRATCH/comparison$suffix"
done
python3 "$here/audit.py" "$SCRATCH/comparison"
python3 "$here/report.py" "$SCRATCH/comparison"
