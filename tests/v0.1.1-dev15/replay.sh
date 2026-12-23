#!/usr/bin/env bash
# Run on unpacked Android projects in a new scratch directory.
set -euo pipefail
: "${APP13:?dev13 project}" "${APP14:?dev14 project}" "${APP15:?dev15 project}" "${AUDIO:?Expanded recording bank}" "${SCRATCH:?Work folder}"
T=$(cd "$(dirname "$0")" && pwd)
D=$(cd "$T/../.." && pwd)
cd "$D"
mkdir -p "$SCRATCH"
W=$(realpath "$SCRATCH")
O="$W/report"
mkdir -p "$O"/{baseline,build,controls,real}
N="$D/tests/v0.1.1-dev12"
S="$D/tests/v0.1.1-dev10"
Z="$D/tests/v0.1.1-dev2"
export DEV="$D" APP="$APP15" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 JOBS="${JOBS:-2}"
export PYTHONPATH="$D/tests/v0.1.1-dev14:$D/tests/release18/prestudy/utils:$D/tests/release16:$N:$D/tests/v0.1.1-dev11:$S:$D/tests/v0.1.1-dev9:$D/tests/v0.1.1-dev6"
for i in 9 13 14 15;do
    export "MIRROR$i=$W/transfer/mirror/dev$i"
    export "CORE$i=$W/dev$i/native/core.a" "PRIMARY$i=$W/dev$i/panel"
done
export CORE="$CORE15" BASE_APP="$APP14" BASE_CORE="$CORE14" FINAL_APP="$APP15" FINAL_CORE="$CORE15"
capture_panel(){
    local a="APP$1" lib="CORE$1" panel="PRIMARY$1"
    python3 tests/release18/motion/panel.py --app "${!a}" --audio "$AUDIO" --core "${!lib}" \
        --out "${!panel}/long" --scratch "${!panel}/traces" --workers "$JOBS"
}
if (( $#==0 ));then
    set -- build baseline candidate offsets controls isolation offgrid transfer safety bank viewer sanitize
    if [[ -n ${FIELD_PCM:-} ]];then set -- "$@" field;fi
    if [[ -n ${OLD_PCM:-} ]];then set -- "$@" older;fi
    set -- "$@" host timing
fi
for stage;do
    echo "Starting $stage"
    case "$stage" in
    build)
        python3 "$T/check_app.py" "$APP" "$O/build/dev15.sha256"
        cmp "$O/build/dev15.sha256" validation/v0.1.1-dev15/build/dev15.sha256
        python3 "$S/audio.py" "$AUDIO" "$O/build"
        for i in 9 13 14 15;do
            var="APP$i"
            if [[ -n ${!var:-} ]];then python3 tests/range/native.py --app-root "${!var}" --out "$W/dev$i/native";fi
        done
        ;;
    baseline)
        capture_panel 13
        capture_panel 14
        WORK="$W/transfer" OUT="$O/transfer" bash "$T/transfer/replay.sh" render historical extension baseline inspect14
        python3 "$T/origins.py" "$O/baseline"
        python3 "$T/pair.py" "$O/baseline" 13 14
        python3 "$T/horizon.py" "$O/baseline" 13 14
        cmp "$O/baseline/summary.csv" validation/v0.1.1-dev15/baseline/summary.csv
        SCRATCH="$W/safety" OUT="$O/safety" bash "$T/safety/replay.sh" baseline
        ;;
    candidate)
        capture_panel 15
        WORK="$W/transfer" OUT="$O/transfer" bash "$T/transfer/replay.sh" mirror
        for step in pair persistence outcomes references;do
            args=()
            if [[ $step == pair ]]; then args=(13 14 15);fi
            python3 "$T/$step.py" "$O/real" "${args[@]}"
        done
        python3 "$T/horizon.py" "$O/real" 15
        python3 "$T/polarity.py" "$AUDIO" "$APP" "$CORE" "$W/polarity" "$O/real"
        ;;
    offsets)
        python3 "$T/starts.py" "$O/baseline" "$W"
        python3 "$T/origins.py" "$O/real" "$W/start-replay.csv"
        python3 "$T/origin_effects.py" "$O/real"
        ;;
    controls)
        python3 "$T/sensitivity.py" "$O/real"
        python3 "$T/gain_controls.py" "$O/real"
        python3 "$T/robustness.py" "$O/real"
        python3 "$T/timbre.py" "$W/timbre" "$O/timbre" 13 14 15
        PYTHONPATH="$T/controls:$PYTHONPATH" python3 "$T/weak.py" "$O/controls"
        mkdir -p "$W/controls"
        for s in bass swells;do
            flags=()
            if [[ "$s" == bass ]];then flags+=(--blind);fi
            for v in 14 15;do
                a=APP$v;lib=CORE$v
                python3 "$T/controls/$s.py" --app "${!a}" --core "${!lib}" "${flags[@]}" --out "$W/controls/$s$v.csv" --jobs "$JOBS"
            done
            python3 "$T/controls/$s.py" --base "$W/controls/${s}14.csv" --candidate "$W/controls/${s}15.csv" --out "$O/controls/$s.csv"
        done
        ;;
    isolation)
        python3 "$T/state.py" "$AUDIO" "$PRIMARY14" "$PRIMARY15" "$O"
        python3 "$T/state.py" "$AUDIO" "$MIRROR14" "$MIRROR15" "$O" mirror
        python3 "$T/ablation.py" "$O/real"
        python3 "$T/readout.py" "$O"
        ;;
    field)
        (cd "${FIELD_PCM:?Private field directory}"; sha256sum -c "$T/../../validation/v0.1.1-dev15/build/field.sha256")
        APP="$APP14" CORE="$CORE14" SCRATCH="$W/field14" bash "$Z/motion/replay.sh" field
        SCRATCH="$W/field" bash "$Z/motion/replay.sh" field
        python3 "$T/field.py" "$W/field" "$O/controls"
        python3 "$T/field_delta.py" "$W/field14" "$W/field" "$O/controls"
        python3 "$T/field_scores.py" "$W/field14" "$W/field" "$O/controls"
        cp "$W/field/observed/field/native/protections.csv" "$O/controls/field-protections.csv"
        ;;
    older) python3 "$T/other_field.py" "${OLD_PCM:?Directory with 12 archived PCM files}" "$W/older" "$O/controls";;
    offgrid)
        APP="$APP14" CORE="$CORE14" SCRATCH="$W/travel14" bash "$Z/motion/replay.sh" travel
        SCRATCH="$W/travel" bash "$Z/motion/replay.sh" travel
        python3 "$T/offgrid.py" "$W/travel/observed/travel" "$O/offgrid"
        python3 "$T/offgrid_delta.py" "$W/travel14" "$W/travel" "$O/offgrid"
        python3 "$T/grid_starts.py" "$O/offgrid"
        cp "$W/travel/observed/travel/"*summary.csv "$O/offgrid/"
        ;;
    transfer) WORK="$W/transfer" OUT="$O/transfer" bash "$T/transfer/replay.sh" series unseen boundary timbre branch hold reserve new final inspect15;;
    safety) SCRATCH="$W/safety" OUT="$O/safety" bash "$T/safety/replay.sh" candidate;;
    bank)
        SCRATCH="$W/bank" bash "$T/bank/run.sh"
        mkdir -p "$O/bank"
        cp -r "$W/bank/next/compact/." "$O/bank/"
        ;;
    viewer)
        python3 "$T/viewer.py" "$O" "$PRIMARY13" "$PRIMARY14" "$PRIMARY15"
        node "$T/check_viewer.cjs" "$O/index.html"
        ;;
    sanitize)
        SCRATCH="$W/sanitize" bash "$Z/sanitize.sh"
        python3 "$T/sanitized_paths.py" "$AUDIO" "$PRIMARY14" "$O" "$W/sanitize/sanitize"
        python3 "$T/sanitized_paths.py" "$AUDIO" "$MIRROR14" "$O" "$W/sanitize/sanitize" mirror
        ;;
    host)
        SCRATCH="$W/dev15" bash "$Z/replay.sh" host | tee "$O/build/host.log"
        cp "$W/dev15/host/"{limits.csv,trials.csv,frames.csv,transitions.csv,suites/results.json} "$O/build/"
        ;;
    timing)
        SCRATCH="$W/budget" bash "$Z/sidecar.sh"
        python3 "$T/benchmark.py" "$O/build"
        ;;
    *) echo "Unknown stage $stage" >&2;exit 2;;
    esac
done
