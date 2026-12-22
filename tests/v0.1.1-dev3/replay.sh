#!/usr/bin/env bash
# Start in a fresh scratch folder. See README.md for optional stages and inputs.
set -euo pipefail
: "${APP:?Candidate Android folder}" "${SCRATCH:?Fresh work folder}"
here="$(cd "$(dirname "$0")" && pwd)"
export DEV="$(cd "$here/../.." && pwd)"
mkdir -p "$SCRATCH"
export APP="$(realpath "$APP")" SCRATCH="$(realpath "$SCRATCH")"
export FINAL_APP="$APP" FINAL_CORE="$SCRATCH/native/core.a" CORE="$SCRATCH/native/core.a"
export BASE_CORE="${BASE_CORE:-$SCRATCH/base/core.a}"
export JOBS="${JOBS:-2}" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$DEV/tests/release18/prestudy/utils:$DEV/tests/release16"
g="$DEV/tests/v0.1.1-dev2"
kit="$DEV/validation/v0.1.1-dev3"
o="$SCRATCH/export"
mkdir -p "$o"/{build,continuity,observer,curves,beats,short,reversals}
cd "$DEV"
if [[ $# == 0 ]]; then set -- build host continuity curves beats short reversals; fi
for stage; do
  case "$stage" in
    build)
      python3 "$here/check_app.py" "$APP" "$o/build/dev3.sha256"
      cmp "$kit/build/dev3.sha256" "$o/build/dev3.sha256"
      python3 tests/range/native.py --app-root "$APP" --out "$SCRATCH/native"
      ;;
    base)
      python3 tests/range/native.py --app-root "${BASE_APP:?Dev2 Android folder}" --out "$SCRATCH/base"
      ;;
    host)
      bash "$g/replay.sh" host
      ;;
    sanitize)
      SCRATCH="$SCRATCH/san" bash "$g/sanitize.sh"
      ;;
    benchmark)
      python3 "$here/observer/benchmark.py" "$o/build"
      ;;
    continuity|short|beats|reversals)
      bash "$g/replay.sh" "$stage"
      python3 "$here/compare.py" "$SCRATCH" "$o" "$stage"
      if [[ "$stage" = beats ]]; then
        python3 "$here/rings.py" "$APP" "$SCRATCH/results/beats" "$o/beats"
      fi
      ;;
    curves)
      python3 "$here/curves/sweep.py" --app "$APP" --core "$CORE" --out "$o/curves" --label dev3 --jobs "$JOBS"
      if [[ ! -f "$o/curves/dev2.csv" ]]; then cp "$kit/curves/dev2."{csv,npz} "$o/curves"; fi
      python3 "$here/curves/score.py" "$o/curves"
      python3 "$here/curves/transitions.py" "$o/curves"
      python3 - "$APP" "$CORE" "$SCRATCH" "$g" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0,str(Path(sys.argv[4])/'continuity'))
from probe import compile_driver
compile_driver(*map(Path,sys.argv[1:4]))
PY
      python3 "$here/curves/slow.py" "$o/curves/slow" dev3 "$SCRATCH/continuity"
      ;;
    step)
      python3 "$here/curves/confirm.py" "$o/curves"
      python3 "$here/curves/review.py" "$o/curves"
      python3 "$here/curves/step.py" "$o/curves"
      ;;
    baseline)
      python3 "$here/curves/sweep.py" --app "$BASE_APP" --core "$BASE_CORE" --out "$o/curves" --label dev2 --jobs "$JOBS"
      python3 "$here/observer/cutoffs.py" "$o/observer"
      python3 "$here/observer/observe.py" --app "$BASE_APP" --core "$BASE_CORE" --scratch "$SCRATCH/obs2" --out "$o/observer/dev2.csv" --jobs "$JOBS"
      ;;
    observer)
      python3 "$here/observer/observe.py" --app "$APP" --core "$CORE" --scratch "$SCRATCH/obs3" --out "$o/observer/dev3.csv" \
        --streams "$SCRATCH/results/continuity/candidate.csv" --jobs "$JOBS"
      python3 "$here/observer/report.py" "$o/observer"
      python3 "$here/curves/cut.py" --base_app "$BASE_APP" --base_core "$BASE_CORE" --app "$APP" --core "$CORE" --out "$o/curves" --jobs "$JOBS"
      ;;
    bank)
      SCRATCH="$SCRATCH/bank" bash "$here/bank/run.sh"
      ;;
    holdout|motion)
      SCRATCH="$SCRATCH/$stage" bash "$here/$stage/replay.sh"
      ;;
    rings)
      python3 "$here/affected_rings.py" "$kit" "$o/continuity"
      ;;
    *) echo "Unrecognized stage $stage" >&2; exit 2 ;;
  esac
done
