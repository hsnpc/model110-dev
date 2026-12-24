#!/usr/bin/env bash
# Run in a disposable copy of the kit. This writes new result tables there.
set -euo pipefail
P=$(cd "$(dirname "$0")" && pwd)
export DEV=$(cd "$P/../.." && pwd)
D=$DEV; V="$D/validation/v0.1.1-dev16"
R="$D/validation/v0.1.1-dev17"; T="$D/tests/v0.1.1-dev16"
export X="$P/study"
if [[ $# -eq 0 ]];then echo 'Choose stages in README.md, or use check for the archived tables.';exit 2;fi
if [[ $1 == check ]];then exec python3 -B "$P/verify.py";fi
: "${APP13:?}" "${APP15:?}" "${APP16:?}" "${APP17:?}" "${SCRATCH:?}" "${AUDIO:?}"
export APP13 APP15 APP16 APP17 AUDIO SCRATCH
export JOBS=${JOBS:-3} OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$P:$T:$D/tests/v0.1.1-dev15:$D/tests/v0.1.1-dev14:$D/tests/release18/prestudy/utils:$D/tests/release16:$D/tests/v0.1.1-dev12:$D/tests/v0.1.1-dev11:$D/tests/v0.1.1-dev10:$D/tests/v0.1.1-dev9:$D/tests/v0.1.1-dev6"
mkdir -p "$SCRATCH" "$R"/{evidence,panels,build,controls}
for i in 13 15 16;do export "CORE$i=$SCRATCH/dev$i/native/core.a";done
export CANDIDATE_HOME="$SCRATCH/final17" CORE17="$SCRATCH/final17/native/core.a"
cd "$SCRATCH"
for stage;do
case "$stage" in
sources)
    (cd "$APP17"; sha256sum --quiet -c "$R/build/frozen.sha256")
    (cd "$APP16"; sha256sum --quiet -c "$V/build/android/dev16.sha256")
    python3 "$P/precision/check_boundary.py" --dev16 "$V" --study "$X"
    ;;
variants)
    mkdir -p variants
    for delta in "$P"/variants/*.patch;do
        key=$(basename "$delta" .patch)
        base="$APP16"
        if [[ $key == initial ]];then base="$APP17";fi
        patch --silent --batch --fuzz=0 -o "variants/$key.cpp" "$base/app/src/main/cpp/mono/settling.cpp" "$delta"
    done
    (cd variants;sha256sum --quiet -c "$P/variants/checksums.sha256")
    ;;
build)
    for i in 13 15 16 17;do
        app=APP$i; core=CORE$i
        python3 "$D/tests/range/native.py" --app-root "${!app}" --out "$(dirname "${!core}")"
    done
    python3 - <<'PY'
from render import *
for v in ('13','15','16','17'):
    p.c.driver(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),W/('final17' if v=='17' else 'dev'+v))
PY
    python3 "$P/shadow.py" trial
    python3 "$P/shadow.py" final
    ;;
controls)
    python3 "$T/render.py" 15:controls 13:controls
    ;;
observe)
    python3 "$P/trace.py"
    ;;
arms)
    python3 "$P/projection.py"
    ;;
primary)
    python3 "$P/live17.py"
    python3 "$P/unchanged.py"
    ;;
reports)
    for job in report17 terminals evidence ledger;do python3 "$P/$job.py";done
    ;;
matrix)
    python3 "$P/fast17.py"
    python3 "$P/matrix17.py"
    python3 "$P/matrix17.py" aggregate
    python3 "$P/clusters.py"
    ;;
additional)
    bash "$P/stationary.sh"
    python3 "$P/offset17.py"
    ;;
margins)
    export OUT="$SCRATCH/crossings" CACHE="$SCRATCH/marginBase" GAPCACHE="$SCRATCH/marginBase"
    mkdir -p "$CACHE" "$OUT"
    for v in 16 17;do python3 "$P/confirmation/gaps.py" "$v";done
    mv "$CACHE/gap17" "$CACHE/gapFinal"
    APP17="$APP17" python3 "$P/confirmation/gaps.py" A8 variants/ab8.cpp
    cp "$CACHE/gapA8" "$CACHE/gap17"
    for v in 16 17 Final;do python3 "$P/margins.py" "$v";done
    python3 "$P/sweep.py"
    ;;
sanitize)
    APP="$APP17" SCRATCH="$SCRATCH/sanitize9" bash "$D/tests/v0.1.1-dev2/sanitize.sh"
    python3 "$P/routes17.py"
    ;;
host)
    APP="$APP17" SCRATCH="$CANDIDATE_HOME" bash "$D/tests/v0.1.1-dev2/replay.sh" host
    ;;
timing)
    BASE_APP="$APP16" BASE_CORE="$CORE16" FINAL_APP="$APP17" FINAL_CORE="$CORE17" python3 "$P/timing.py" "$R/build"
    ;;
viewer)
    python3 "$P/view17.py"
    node "$P/check_view.cjs" "$R/index.html"
    ;;
*) echo "Unknown stage $stage" >&2;exit 2;;
esac
done
