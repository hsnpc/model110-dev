#!/usr/bin/env bash
# Optional reproduction of the exact screening and finalization sequence used for this report.
# The independent run.sh route can also use the final core throughout in a fresh workspace.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
: "${DEV:?}" "${PREAPP:?screening project}" "${PRECORE:?screening core.a}" "${APP16:?final project}" "${CORE16:?final core.a}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 JOBS="${JOBS:-4}"
export LAB="$PWD/bank/lab" AUDIO="$PWD/audio"
export PYTHONPATH="$DEV/tests/release18/prestudy/utils:$DEV/tests/release16:$DEV/tests/v0.1.1-dev12/bank:$DEV/tests/v0.1.1-dev15/bank"
mkdir -p report/screen
for stage;do
    case "$stage" in
        screen-bank) APP16="$PREAPP" CORE16="$PRECORE" bash "$here/run.sh" bank;;
        screen-safety) APP16="$PREAPP" CORE16="$PRECORE" bash "$here/run.sh" safety interference;;
        final-bank)
            python3 -B "$here/rescreen.py"
            bash "$here/run.sh" inspect
            ;;
        final-safety)
            python3 -B "$here/recheck_safety.py"
            ;;
        *) echo "Unknown stage $stage" >&2; exit 2;;
    esac
done
