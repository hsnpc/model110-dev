#!/usr/bin/env bash
# All inputs are absolute paths. Start in a fresh scratch directory.
set -euo pipefail
export DEV=$(cd "$(dirname "$0")/../.." && pwd)
D=$DEV
T=$D/tests/v0.1.1-dev16
V=$D/validation/v0.1.1-dev16
: "${APP13:?}" "${APP14:?}" "${APP15:?}" "${APP16:?}" "${AUDIO:?}" "${SCRATCH:?}"
export APP13 APP14 APP15 APP16 AUDIO SCRATCH
export JOBS=${JOBS:-4} OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$T:$D/tests/v0.1.1-dev15:$D/tests/v0.1.1-dev14:$D/tests/release18/prestudy/utils:$D/tests/release16:$D/tests/v0.1.1-dev12:$D/tests/v0.1.1-dev11:$D/tests/v0.1.1-dev10:$D/tests/v0.1.1-dev9:$D/tests/v0.1.1-dev6"
mkdir -p "$SCRATCH" "$V/build"
for i in 13 14 15 16;do export "CORE$i=$SCRATCH/dev$i/native/core.a";done
cd "$DEV"
for stage;do
    case "$stage" in
    build)
        for i in 13 14 15 16;do
            var=APP$i
            python3 tests/range/native.py --app-root "${!var}" --out "$SCRATCH/dev$i/native"
        done
        python3 - <<'PY'
from render import *
for v in ('13','14','15','16'):
    p.c.driver(Path(os.environ['APP'+v]), Path(os.environ['CORE'+v]), W/('dev'+v))
PY
        ;;
    baseline)
        python3 "$T/render.py" 15:hist 14:hist 15:controls 15:starts 14:starts 15:sizes 14:sizes 13:controls
        ;;
    trace)
        python3 "$T/instrument.py"
        python3 "$T/observe.py"
        ;;
    candidate)
        python3 "$T/render.py" 16:hist 16:starts 16:sizes 16:controls
        ;;
    scoring)
        for item in history-legacy history-spec phase-15 cross-15 phase-13;do
            python3 "$T/paired16.py" "${item%-*}" "${item#*-}" 15 14 16
            python3 "$T/summarize.py" "$item"
        done
        python3 "$T/alignment.py"
        python3 "$T/partials.py"
        python3 "$T/expanded.py"
        python3 "$T/review.py"
        python3 "$T/excursions.py"
        ;;
    sanitize)
        APP=$APP16 SCRATCH=$SCRATCH/sanitize bash tests/v0.1.1-dev2/sanitize.sh
        python3 "$T/routes.py";;
    confirmation) bash "$T/confirmation/run.sh" "$V/confirmation";;
    stages) python3 "$T/stages.py";;
    offsets) python3 "$T/offsets.py";;
    viewer) python3 "$T/viewer.py";;
    recheck) python3 "$T/recheck.py";;
    controls) bash "$T/controls.sh";;
    untreated) python3 "$T/untreated.py";;
    harmonica) python3 "$T/harmonica.py";;
    host) APP=$APP16 SCRATCH=$SCRATCH/dev16 bash tests/v0.1.1-dev2/replay.sh host;;
    timing) BASE_APP=$APP15 FINAL_APP=$APP16 BASE_CORE=$CORE15 FINAL_CORE=$CORE16 python3 "$T/timing.py" "$V/build";;
    *) echo "Unrecognized stage $stage" >&2;exit 2;;
    esac
done
