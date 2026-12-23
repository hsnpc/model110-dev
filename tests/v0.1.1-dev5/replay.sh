#!/usr/bin/env bash
# Run from the extracted Dev project. All outputs go to SCRATCH.
set -euo pipefail
: "${APP4:?Absolute path to 0.1.1-dev4}" "${APP5:?Absolute path to 0.1.1-dev5}" "${SCRATCH:?Separate absolute working directory}"
T="$(cd "$(dirname "$0")" && pwd)"
D="$(cd "$T/../.." && pwd)"
cd "$D"
mkdir -p "$SCRATCH"
V="$(realpath "$SCRATCH")"
R="$V/export"
G="$D/tests/v0.1.1-dev2"
J="$D/tests/v0.1.1-dev3"
L="$D/tests/v0.1.1-dev4"
M="$D/validation/v0.1.1-dev4"
export BASE_APP="$(realpath "$APP4")" FINAL_APP="$(realpath "$APP5")"
export BASE_CORE="$V/base/core.a" FINAL_CORE="$V/native/core.a"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 JOBS="${JOBS:-2}"
export PYTHONPATH="$D/tests/release18/prestudy/utils:$D/tests/release16"
c="$R/curves"
mkdir -p "$R/build" "$R/holdout" "$c"
compile_driver(){
    "${CXX:-g++}" -O3 -Wall -Wextra -Werror -std=c++17 -I"$1/app/src/main/cpp" \
        "$G/continuity/driver.cpp" "$2/core.a" -pthread -o "$2/continuity"
}
capture_panel(){
    local group="$1" version="$2" app="$3" core="$4" panel file
    file="$T/holdout/new.py"
    if [[ "$group" == prior ]]; then file="$L/holdout/trials.py"; fi
    for panel in baseline confirm; do
        python3 "$file" --app "$app" --core "$core" --audio "${AUDIO:?Expanded bank}" \
             --panel "$panel" --work "$V/$group/$panel/$version"
    done
}
if [[ $# == 0 ]]; then set -- build baseline curves host sanitize; fi
for phase; do
case "$phase" in
build)
    (cd "$BASE_APP" && sha256sum --check --quiet "$M/build/dev4.sha256")
    python3 "$T/check_app.py" "$FINAL_APP" "$R/build/dev5.sha256" | tee "$R/build/app.log"
    cmp "$R/build/dev5.sha256" "$D/validation/v0.1.1-dev5/build/dev5.sha256"
    python3 tests/range/native.py --app-root "$BASE_APP" --out "$V/base"
    python3 tests/range/native.py --app-root "$FINAL_APP" --out "$V/native"
    compile_driver "$BASE_APP" "$V/base"
    compile_driver "$FINAL_APP" "$V/native"
    (cd "$V/native" && sha256sum core.a play jobs continuity) > "$R/build/native.sha256"
    cp "$V/native/build.json" "$R/build/"
    python3 "$T/real/stages.py" A --app4 "$BASE_APP" --app5 "$FINAL_APP" --core4 "$BASE_CORE" --out "$V/a"
    compile_driver "$FINAL_APP" "$V/a"
    ;;
baseline)
    python3 "$T/curves/limit.py" "$V/base/continuity" "$c/limit4.csv"
    cmp "$c/limit4.csv" "$D/validation/v0.1.1-dev5/curves/limit4.csv"
    ;;
curves)
    exe="$V/native/continuity"
    python3 "$T/curves/confirm5.py" "$c" "$exe" "$V/confirm-native5.npz"
    python3 "$T/early.py" "$c"
    python3 "$T/exit_compare.py" "$c" | tee "$c/equal-time.log"
    python3 "$T/curves/monitor.py" "$c"
    python3 "$T/curves/long_note.py" "$c" "$V/base/continuity" "$exe"
    python3 "$T/curves/limit.py" "$V/a/continuity" "$c/expiry-only.csv"
    python3 "$T/curves/limit.py" "$exe" "$c/limit5.csv"
    python3 "$T/curves/limit_score.py" "$c/limit4.csv" "$c/limit5.csv" "$c/limit-summary.csv"
    python3 "$J/curves/sweep.py" --app "$FINAL_APP" --core "$FINAL_CORE" --out "$c" --label dev5 --jobs "$JOBS"
    python3 "$T/sweep_score.py" "$c"
    python3 "$T/curves/compare.py" "$c"
    python3 "$J/curves/slow.py" "$c/slow" dev5 "$exe"
    for label in blind stress; do
        python3 "$L/stress.py" "$FINAL_APP" "$FINAL_CORE" "$c/${label}5.csv" "$label"
    done
    python3 "$T/stress_score.py" "$c"
    python3 "$T/step.py" "$c"
    python3 "$T/next_turn.py" "$c"
    python3 "$T/cut.py" --base_app "$BASE_APP" --base_core "$BASE_CORE" --app "$FINAL_APP" \
         --core "$FINAL_CORE" --jobs "$JOBS" --out "$c"
    python3 "$T/curves/matched.py" "$c"
    ;;
hold4)
    capture_panel new dev4 "$BASE_APP" "$BASE_CORE"
    capture_panel prior dev4 "$BASE_APP" "$BASE_CORE"
    python3 "$J/holdout/capture.py" --app "$BASE_APP" --core "$BASE_CORE" --audio "$AUDIO" --work "$V/hist/dev4" --jobs "$JOBS"
    ;;
hold5)
    for group in new prior; do
        capture_panel "$group" dev5 "$FINAL_APP" "$FINAL_CORE"
        for panel in baseline confirm; do
            d="$V/$group/$panel"
            python3 "$T/holdout/compare.py" pair "$d/dev4" "$d/dev5" "$R/holdout/$group-$panel"
        done
    done
    python3 "$J/holdout/capture.py" --app "$FINAL_APP" --core "$FINAL_CORE" --audio "$AUDIO" --work "$V/hist/dev5" --jobs "$JOBS"
    python3 "$T/holdout/compare.py" historical "$V/hist/dev4" "$V/hist/dev5" "$R/holdout/historical"
    h="$R/holdout/plateau"
    m="$M/holdout/plateau"
    python3 "$L/holdout/plateau.py" --audio "$AUDIO" --out "$h" --reuse-plan "$m/plan.csv" \
        --plan-sha "$(sha256sum "$m/plan.csv" | cut -d' ' -f1)" --dev3-app "$BASE_APP" --dev3-core "$BASE_CORE" \
        --first-app "$FINAL_APP" --first-core "$V/a/core.a" --dev4-app "$FINAL_APP" --dev4-core "$FINAL_CORE"
    python3 "$L/holdout/plateau_score.py" "$h"
    python3 "$T/holdout/label.py" "$h"
    python3 "$T/holdout/summary.py" "$R/holdout"
    ;;
host)
    APP="$FINAL_APP" SCRATCH="$V" bash "$G/replay.sh" host 2>&1 | tee "$R/build/host.log"
    ;;
sidecar)
    APP="$FINAL_APP" CORE="$FINAL_CORE" SCRATCH="$V/budget" bash "$G/sidecar.sh" 2>&1 | tee "$R/build/sidecar.log"
    ;;
sanitize)
    APP="$FINAL_APP" SCRATCH="$V/san" bash "$G/sanitize.sh" 2>&1 | tee "$R/build/sanitize.log"
    ;;
timing)
    python3 "$T/benchmark.py" "$R/build"
    ;;
viewer)
    cp "${REAL_WORK:?See real/README.md}/results/peaks.csv" "$V/peaks.csv"
    mkdir -p "$R/real"
    cp "$V/peaks.csv" "$R/real/"
    python3 "$T/viewer.py" "$R" "$REAL_WORK/dev4" "$REAL_WORK/dev5"
    node "$T/check_viewer.cjs" "$R/index.html" | tee "$R/build/viewer.log"
    ;;
*) echo "Unknown phase $phase" >&2; exit 2 ;;
esac
done
