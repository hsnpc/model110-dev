#!/usr/bin/env bash
# Run on unpacked Android projects in a new scratch directory.
set -euo pipefail
: "${APP11:?dev11 project}" "${APP12:?dev12 project}" "${APP13:?dev13 project}" "${AUDIO:?Expanded recording bank}" "${SCRATCH:?Work folder}"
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
export DEV="$D" APP="$APP13" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 JOBS="${JOBS:-2}"
export PYTHONPATH="$D/tests/release18/prestudy/utils:$D/tests/release16:$N:$D/tests/v0.1.1-dev11:$S:$D/tests/v0.1.1-dev9:$D/tests/v0.1.1-dev6"
for i in 9 10 11 12 13;do
    export "CORE$i=$W/dev$i/native/core.a" "PRIMARY$i=$W/dev$i/panel"
done
export CORE="$CORE13" BASE_APP="$APP12" BASE_CORE="$CORE12" FINAL_APP="$APP13" FINAL_CORE="$CORE13"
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
        python3 "$T/check_app.py" "$APP" "$O/build/dev13.sha256"
        cmp "$O/build/dev13.sha256" validation/v0.1.1-dev13/build/dev13.sha256
        python3 "$S/audio.py" "$AUDIO" "$O/build"
        for i in 9 10 11 12 13;do
            var="APP$i"
            if [[ -n ${!var:-} ]];then python3 tests/range/native.py --app-root "${!var}" --out "$W/dev$i/native";fi
        done
        ;;
    baseline)
        capture_panel 11
        capture_panel 12
        python3 "$T/score.py" "$O/baseline" "$AUDIO" "$PRIMARY11" "$PRIMARY12"
        cmp "$O/baseline/summary.csv" validation/v0.1.1-dev13/baseline/summary.csv
        ;;
    candidate)
        capture_panel 13
        python3 "$T/score.py" "$O/real" "$AUDIO" "$PRIMARY11" "$PRIMARY12" "$PRIMARY13"
        python3 "$T/polarity.py" "$AUDIO" "$APP" "$CORE" "$W/sign" "$O/real"
        cmp "$O/real/summary.csv" validation/v0.1.1-dev13/real/summary.csv
        ;;
    offsets)
        capture_panel 9
        for v in 9 13;do
            a=APP$v; lib=CORE$v
            mkdir -p "$W/offsets$v"
            (cd "$W/offsets$v"; PANEL="$W/dev$v/panel" PROJ="${!a}" LIB="${!lib}" ANCHOR="$W/offsets9" python3 "$S/offsets.py")
        done
        cp "$W/offsets13/offsets.csv" "$O/real/"
        python3 "$T/persistence.py" "$O/real" "$PRIMARY11" "$PRIMARY12" "$PRIMARY13"
        ;;
    controls)
        python3 "$T/timbre.py" "$W/timbre" "$O/timbre" 11 12 13
        PYTHONPATH="$T/controls:$PYTHONPATH" python3 "$T/weak.py" "$O/controls"
        mkdir -p "$W/controls"
        for s in bass swells;do
            flags=()
            if [[ "$s" == bass ]];then flags+=(--blind);fi
            for v in 12 13;do
                a=APP$v;lib=CORE$v
                python3 "$T/controls/$s.py" --app "${!a}" --core "${!lib}" "${flags[@]}" --out "$W/controls/$s$v.csv" --jobs "$JOBS"
            done
            python3 "$T/controls/$s.py" --base "$W/controls/${s}12.csv" --candidate "$W/controls/${s}13.csv" --out "$O/controls/$s.csv"
        done
        ;;
    isolation)
        python3 "$T/state.py" "$AUDIO" "$PRIMARY12" "$PRIMARY13" "$O"
        python3 "$T/ablation.py" "$AUDIO" "$PRIMARY12" "$PRIMARY13" "$O"
        ;;
    field)
        (cd "${FIELD_PCM:?Private field directory}"; sha256sum -c "$T/../../validation/v0.1.1-dev13/build/field.sha256")
        APP="$APP12" CORE="$CORE12" SCRATCH="$W/field12" bash "$Z/motion/replay.sh" field
        SCRATCH="$W/field" bash "$Z/motion/replay.sh" field
        python3 "$T/field.py" "$W/field" "$O/controls"
        python3 "$T/field_delta.py" "$W/field12" "$W/field" "$O/controls"
        python3 "$T/field_scores.py" "$W/field12" "$W/field" "$O/controls"
        cp "$W/field/observed/field/native/protections.csv" "$O/controls/field-protections.csv"
        ;;
    older) python3 "$T/other_field.py" "${OLD_PCM:?Directory with 12 archived PCM files}" "$W/older" "$O/controls";;
    offgrid)
        APP="$APP12" CORE="$CORE12" SCRATCH="$W/travel12" bash "$Z/motion/replay.sh" travel
        SCRATCH="$W/travel" bash "$Z/motion/replay.sh" travel
        python3 "$T/offgrid.py" "$W/travel/observed/travel" "$O/offgrid"
        python3 "$T/offgrid_delta.py" "$W/travel12" "$W/travel" "$O/offgrid"
        cp "$W/travel/observed/travel/"*summary.csv "$O/offgrid/"
        ;;
    transfer) WORK="$W/transfer" OUT="$O/transfer" bash "$T/transfer/replay.sh";;
    safety) SCRATCH="$W/safety" OUT="$O/safety" bash "$T/safety/replay.sh";;
    bank)
        SCRATCH="$W/bank" bash "$T/bank/run.sh"
        cp -r "$W/bank/next/compact" "$O/bank"
        ;;
    viewer)
        python3 "$T/viewer.py" "$O" "$PRIMARY11" "$PRIMARY12" "$PRIMARY13"
        node "$T/check_viewer.cjs" "$O/index.html"
        ;;
    sanitize)
        SCRATCH="$W/sanitize" bash "$Z/sanitize.sh"
        python3 "$T/sanitized_paths.py" "$AUDIO" "$PRIMARY12" "$O" "$W/sanitize/sanitize"
        ;;
    host) SCRATCH="$W/dev13" bash "$Z/replay.sh" host;;
    timing)
        SCRATCH="$W/budget" bash "$Z/sidecar.sh"
        python3 "$T/benchmark.py" "$O/build"
        ;;
    *) echo "Unknown stage $stage" >&2;exit 2;;
    esac
done
