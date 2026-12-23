#!/usr/bin/env bash
# Paired native replays. Use a clean scratch directory outside either archive.
set -euo pipefail
: "${APP5:?dev5 Android root}" "${APP6:?dev6 Android root}" "${SCRATCH:?absolute work folder}"
T6="$(cd "$(dirname "$0")" && pwd)"
D="$(cd "$T6/../.." && pwd)"
cd "$D"
export DEV="$D" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$D/tests/release18/prestudy/utils:$D/tests/release16"
export JOBS="${JOBS:-3}" BASE_APP="$APP5" FINAL_APP="$APP6"
V="$SCRATCH"
Q="$V/dev5"
X="$V/dev6"
L="$Q/motion/dev5"
M="$X/motion/dev6"
R6="$V/report"
R="$D/validation/v0.1.1-dev5"
G="$D/tests/v0.1.1-dev2"
J="$D/tests/v0.1.1-dev3"
H="$D/tests/v0.1.1-dev4"
T="$D/tests/v0.1.1-dev5"
B="$Q/native/core.a"
F="$X/native/core.a"
A="$APP5"
A6="$APP6"
export BASE_CORE="$B" FINAL_CORE="$F" BASE_RUN="$Q" WORK_RUN="$X" REPORT="$V/extra"
mkdir -p "$R6"/{baseline,real,build,curves,holdout,safety,beats,bank} "$REPORT"
c="$R6/curves"
out="$R6/safety"
play_motion(){
    APP="$1" CORE="$2/native/core.a" SCRATCH="$2/motion/$3" bash "$G/motion/replay.sh" long-score controls travel field score
    APP="$1" SCRATCH="$2" bash "$G/replay.sh" continuity reversals
}
paired_arms(){
    local label="$1" app="$2" home="$3" engine="$4"
    ENGINE="$engine" bash "$T/safety/replay.sh" beats short valley drift
    python3 "$T6/scenes.py" --app "$app" --core "$home/native/core.a" --jobs "$JOBS" --out "$R6/beats/expanded$label.csv"
    for suite in bass swells; do
        more=()
        if [[ $suite == bass ]];then more+=(--blind);fi
        python3 "$T6/safety/$suite.py" --app "$app" --core "$home/native/core.a" "${more[@]}" --out "$V/$suite$label.csv" --jobs "$JOBS"
    done
}
capture(){
    local tag=dev$1 app="$2" run="$3" m="$3/motion/dev$1"
    python3 tests/release18/motion/panel.py --app "$app" --audio "$AUDIO" --core "$run/native/core.a" --out "$m/long" --scratch "$m/traces" --workers "$JOBS"
}
holdouts(){
    local tag=dev$1 app="$2" lib="$3"
    for set in fresh previous earlier;do
        case "$set" in
            fresh) script="$T6/holdout.py";;
            previous) script="$T/holdout/new.py";;
            earlier) script="$H/holdout/trials.py";;
        esac
        for panel in baseline confirm;do
            python3 "$script" --app "$app" --core "$lib" --audio "$AUDIO" --panel "$panel" --work "$V/hold/$set-$panel/$tag"
        done
    done
    python3 "$J/holdout/capture.py" --app "$app" --core "$lib" --audio "$AUDIO" --work "$V/hold/history/$tag" --jobs "$JOBS"
}
if (( $# == 0 ));then set -- build baseline bank5 candidate bank6 curves safety viewer host sanitize sidecar timing;fi
for stage;do
    echo "Starting $stage"
    case "$stage" in
    build)
        python3 "$T6/check_app.py" "$A6" "$R6/build/dev6.sha256" |tee "$R6/build/app.log"
        for i in 5 6; do
            var="APP$i"
            app="${!var}"
            dest="$V/dev$i/native"
            python3 tests/range/native.py --app-root "$app" --out "$dest"
            g++ -std=c++17 -O3 -I"$app/app/src/main/cpp" "$G/continuity/driver.cpp" "$dest/core.a" -pthread -o "$dest/continuity"
            (cd "$dest" && sha256sum core.a play jobs continuity) >"$R6/build/dev$i-native.sha256"
        done
        ;;

    baseline)
        capture 5 "$A" "$Q"
        python3 "$T6/audit.py" --base "$L" --audio "$AUDIO" --out "$R6/baseline"
        python3 "$T6/trace.py" --base "$L" --app "$A" --core "$B" --audio "$AUDIO" --out "$R6/baseline" --jobs "$JOBS"
        paired_arms 5 "$A" "$Q" dev4
        play_motion "$A" "$Q" dev5
        python3 "$T6/safety/reference.py" "$Q" "$out"
        holdouts 5 "$A" "$B"
        ;;
    bank5)
        b="$V/bank5"
        mkdir -p "$b/lab" "$b/results"
        ln -s "$Q/native" "$b/native"
        APP="$A" SCRATCH="$b" bash "$J/bank/run.sh" prepare main controls range tails score levels
        ;;
    candidate)
        capture 6 "$A6" "$X"
        python3 "$T6/audit.py" --base "$L" --candidate "$M" --audio "$AUDIO" --out "$R6/real"
        python3 "$T6/reflection.py" --base "$L" --app5 "$A" --core5 "$B" --app6 "$A6" --core6 "$F" --work "$V/reflect" --audio "$AUDIO" --out "$R6/real" --jobs "$JOBS"
        python3 "$T6/safety/statistics_real.py" --out "$R6/real"
        python3 "$T6/recordings.py" "$R6/real"
        common=(--audio "$AUDIO" --app "$A6" --core "$F" --app0 "$A" --core0 "$B" --out "$R6/real")
        python3 "$T6/extension.py" "${common[@]}" --work "$V/extend" --left "$L" --right "$M"
        python3 "$T6/continuation.py" "${common[@]}" --work "$V/continuation"
        paired_arms 6 "$A6" "$X" dev5
        play_motion "$A6" "$X" dev6
        holdouts 6 "$A6" "$F"
        ;;
    bank6)
        b="$V/bank6"
        python3 "$T6/bank/reference.py" "$b" "$V/bank5"
        ln -s "$X/native" "$b/native"
        APP="$A6" SCRATCH="$b" bash "$J/bank/run.sh" main controls range tails score levels
        python3 "$T6/bank/assess.py" --app "$A6" --base-app "$A" --base-core "$B" --root "$b" --jobs "$JOBS"
        cp -R "$b/compact/." "$R6/bank/"
        ;;
    curves)
        exe="$X/native/continuity"
        python3 "$T6/curves/confirm.py" "$c" "$exe" "$X/confirm.npz"
        python3 "$T6/step.py" "$c"
        python3 "$T/curves/limit.py" "$exe" "$c/limit6.csv"
        python3 "$T6/curves/limit_score.py" "$R/curves/limit5.csv" "$c/limit6.csv" "$c/limit-summary.csv"
        python3 "$T6/curves/long_note.py" "$c" "$Q/native/continuity" "$exe"
        python3 "$J/curves/sweep.py" --app "$A6" --core "$F" --out "$c" --label dev6 --jobs "$JOBS"
        python3 "$T6/curves/sweep_score.py" "$c"
        python3 "$J/curves/slow.py" "$c/slow" dev6 "$exe"
        for i in blind stress;do python3 "$H/stress.py" "$A6" "$F" "$c/${i}6.csv" "$i";done
        python3 "$T6/curves/stress_score.py" "$c"
        python3 "$T6/curves/cancellation.py" "$Q/native/continuity" "$exe" "$A6" "$F" "$c"
        ;;
    safety)
        for f in bass swells; do python3 "$T6/safety/$f.py" --base "$V/${f}5.csv" --candidate "$V/${f}6.csv" --out "$R6/real/$f.csv";done
        for src in drift valley;do cp "$REPORT/$src-dev4.csv" "$out/$src-dev5.csv";cp "$REPORT/$src-dev5.csv" "$out/$src-dev6.csv";done
        python3 "$T6/safety/guards.py" "$Q" "$X" "$out" beats short valley drift continuity reversals
        for i in beat_steps minima;do python3 "$T6/safety/$i.py" "$Q/results/beats" "$X/results/beats" "$out/beats";done
        python3 "$T6/safety/neighbor.py" "$A" "$B" "$A6" "$F" "$out"
        python3 "$T6/safety/motion.py" "$L" "$M" "$out/motion" "$F"
        for i in mix pairs;do python3 "$T6/safety/$i.py" "$L" "$M" "$out";done
        python3 "$T6/safety/field.py" "$Q" "$X" "$out"
        for name in fresh previous earlier;do
            for phase in baseline confirm;do
                d="$V/hold/$name-$phase"
                python3 "$T6/compare_holdout.py" pair "$d/dev5" "$d/dev6" "$R6/holdout/$name-$phase"
            done
        done
        python3 "$T6/compare_holdout.py" historical "$V/hold/history/dev5" "$V/hold/history/dev6" "$R6/holdout/historical"
        d="$R6/holdout/plateau"
        m="$R/holdout/plateau/plan.csv"
        python3 "$H/holdout/plateau.py" --audio "$AUDIO" --out "$d" --reuse-plan "$m" --plan-sha "$(sha256sum "$m" | cut -d' ' -f1)" --dev3-app "$A" --dev3-core "$B" --first-app "$A" --first-core "$B" --dev4-app "$A6" --dev4-core "$F"
        python3 "$H/holdout/plateau_score.py" "$d"
        python3 "$T6/safety/plateau_label.py" "$d"
        python3 "$T6/branches.py" --audio "$AUDIO" --app "$A6" --core "$F" --work "$V/branches" --out "$R6"
        python3 "$T6/curves/focus.py" "$c" "$Q/native/continuity" "$X/native/continuity" "$V/branches"
        python3 "$T6/summary.py" "$R6"
        ;;
    viewer)
        python3 "$T6/viewer.py" "$R6" "$L" "$M"
        node "$T6/check_viewer.cjs" "$R6/index.html" | tee "$R6/build/viewer.log"
        ;;
    host) APP="$A6" SCRATCH="$X" bash "$G/replay.sh" host 2>&1 |tee "$R6/build/host.log";;
    sanitize) APP="$A6" SCRATCH="$V/sanitize" bash "$G/sanitize.sh" 2>&1 |tee "$R6/build/sanitize.log";;
    sidecar) APP="$A6" CORE="$F" SCRATCH="$V/budget" bash "$G/sidecar.sh" 2>&1 |tee "$R6/build/sidecar.log";;
    timing) python3 "$T6/benchmark.py" "$R6/build";;
    *) echo "Unknown stage $stage" >&2;exit 2;;
    esac
done
