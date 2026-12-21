#!/bin/bash
set -euo pipefail
: "${APP:?}" "${CORE:?}" "${AUDIO:?}" "${SCRATCH:?}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
p=tests/release16/motion
python3 "$p/composite.py" --app "$APP" --core "$CORE" --audio "$AUDIO" --out "$SCRATCH/composite"
python3 "$p/duets.py" --app "$APP" --core "$CORE" --out "$SCRATCH/duets"
python3 "$p/shapes.py" --app "$APP" --core "$CORE" --out "$SCRATCH/shapes"
