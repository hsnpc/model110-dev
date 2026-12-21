#!/bin/bash
# Run from the developer kit with a fresh scratch path. Uses one worker.
set -euo pipefail
: "${APP:?}" "${CORE:?}" "${AUDIO:?}" "${SCRATCH:?}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$SCRATCH"
s=tests/motion9/synthetic
r=tests/motion9/recorded
g++ -std=c++17 -O3 -Wall -Wextra -Werror -I"$APP/app/src/main/cpp" tests/real/play.cpp "$CORE" -pthread -o "$SCRATCH/play"
for panel in beat-holdout overlap synthetic recorded; do
    echo "Replaying $panel"
    dir="$SCRATCH/$panel"
    case "$panel" in
        beat-holdout) script=beat_holdout.py ;;
        overlap) script=overlap.py ;;
        synthetic) script=run.py ;;
        recorded)
            python3 "$r/run.py" --corpus "$AUDIO" --play "$SCRATCH/play" --out "$dir"
            python3 "$r/compare.py" "$dir"
            python3 "$r/response.py" "$dir"
            continue ;;
    esac
    python3 "$s/$script" --app-root "$APP" --core-lib "$CORE" --out "$dir"
done
