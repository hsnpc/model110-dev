#!/usr/bin/env bash
# Run both MONO engines against identical waveforms, using fresh scratch space.
set -euo pipefail
: "${APP6:?Dev6 Android source}" "${APP7:?Dev7 Android source}" "${AUDIO:?Expanded audio bank}" "${SCRATCH:?Empty scratch directory}"
here="$(cd "$(dirname "$0")" && pwd)"
export BASE_RUN="$SCRATCH/dev6" BASE_APP="$APP6"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
d="$(cd "$here/../../.." && pwd)"
export PYTHONPATH="$d/tests/release18/prestudy/utils:$d/tests/release16"
APP="$APP6" SCRATCH="$BASE_RUN" bash "$here/arm.sh" build beats expanded
APP="$APP7" SCRATCH="$SCRATCH/dev7" bash "$here/arm.sh" build beats expanded reversals continuity limit cancel stress blind short confirm valley drift neighbor step sweep slow extended
python3 "$here/compare.py" "$SCRATCH" "$SCRATCH/report"
python3 "$here/changed.py" "$APP6" "$APP7" "$AUDIO" "$SCRATCH" "$SCRATCH/report"
python3 "$here/windows.py" "$SCRATCH" "$SCRATCH/report"
python3 "$here/nearby.py" "$APP6" "$APP7" "$AUDIO" "$SCRATCH" "$SCRATCH/report"
python3 "$here/cancel_check.py" "$APP7" "$SCRATCH" "$SCRATCH/report"
python3 "$here/ablation.py" "$APP6" "$APP7" "$AUDIO" "$SCRATCH" "$SCRATCH/report"
