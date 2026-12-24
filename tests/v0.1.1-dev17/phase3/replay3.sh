#!/usr/bin/env bash
# Set these five paths to absolute locations, and use a new scratch directory.
set -euo pipefail
: "${DEV:?}" "${AUDIO:?}" "${APP15:?}" "${X:?}" "${SCRATCH:?}"
D=$DEV
T=$D/tests/v0.1.1-dev16
HERE=$(cd "$(dirname "$0")" && pwd)
export DEV AUDIO APP15 SCRATCH X
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 JOBS=1
export PYTHONPATH="$T:$D/tests/v0.1.1-dev15:$D/tests/v0.1.1-dev14:$D/tests/release18/prestudy/utils:$D/tests/release16:$D/tests/v0.1.1-dev12:$D/tests/v0.1.1-dev11:$D/tests/v0.1.1-dev10:$D/tests/v0.1.1-dev9:$D/tests/v0.1.1-dev6"
export CORE15=$SCRATCH/dev15/native/core.a OBSERVER=$SCRATCH/devtrace/probe
export PHASECACHE=$SCRATCH/matched REPORT3=$SCRATCH/report
(cd "$X" && sha256sum --check "$HERE/study.sha256")
mkdir -p "$SCRATCH" "$REPORT3"
cd "$DEV"
python3 tests/range/native.py --app-root "$APP15" --out "$SCRATCH/dev15/native"
python3 - <<'PY'
from render import *
p.c.driver(Path(os.environ['APP15']), Path(os.environ['CORE15']), W/'dev15')
PY
python3 "$T/instrument.py"
python3 "$T/render.py" 15:controls
python3 "$HERE/capture3.py" | tee "$REPORT3/capture.log"
python3 "$HERE/diagnose3.py"
python3 "$HERE/summarize3.py" | tee "$REPORT3/summary.log"
