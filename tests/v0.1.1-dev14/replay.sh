#!/usr/bin/env bash
# Run on unpacked Android projects in a new scratch directory.
set -euo pipefail
: "${APP12:?dev12 project}" "${APP13:?dev13 project}" "${APP14:?dev14 project}" "${AUDIO:?Expanded recording bank}" "${SCRATCH:?Work folder}"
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
export DEV="$D" APP="$APP14" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 JOBS="${JOBS:-2}"
export PYTHONPATH="$D/tests/release18/prestudy/utils:$D/tests/release16:$N:$D/tests/v0.1.1-dev11:$S:$D/tests/v0.1.1-dev9:$D/tests/v0.1.1-dev6"
for i in 9 12 13 14;do
    export "MIRROR$i=$W/transfer/mirror/dev$i"
    export "CORE$i=$W/dev$i/native/core.a" "PRIMARY$i=$W/dev$i/panel"
done
export CORE="$CORE14" BASE_APP="$APP13" BASE_CORE="$CORE13" FINAL_APP="$APP14" FINAL_CORE="$CORE14"
capture_panel(){
    local a="APP$1" lib="CORE$1" panel="PRIMARY$1"
    python3 tests/release18/motion/panel.py --app "${!a}" --audio "$AUDIO" --core "${!lib}" \
        --out "${!panel}/long" --scratch "${!panel}/traces" --workers "$JOBS"
}
align(){
    local a=APP$1 lib=CORE$1 panel=PRIMARY$1
    mkdir -p "$W/align$1"
    (cd "$W/align$1"; PANEL="${!panel}" PROJ="${!a}" LIB="${!lib}" ANCHOR="$W/align13" python3 "$T/offsets.py")
    cp "$W/align$1/offsets.csv" "$O/real/align$1.csv"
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
        python3 "$T/check_app.py" "$APP" "$O/build/dev14.sha256"
        cmp "$O/build/dev14.sha256" validation/v0.1.1-dev14/build/dev14.sha256
        python3 "$S/audio.py" "$AUDIO" "$O/build"
        for i in 9 12 13 14;do
            var="APP$i"
            if [[ -n ${!var:-} ]];then python3 tests/range/native.py --app-root "${!var}" --out "$W/dev$i/native";fi
        done
        ;;
    baseline)
        capture_panel 12
        capture_panel 13
        WORK="$W/transfer" OUT="$O/transfer" bash "$T/transfer/replay.sh" render historical extension baseline
        python3 "$T/pair.py" "$O/baseline" 12 13
        cmp "$O/baseline/summary.csv" validation/v0.1.1-dev14/baseline/summary.csv
        python3 "$T/clamp_check.py" "$W/clamp" "$AUDIO" "$PRIMARY13" "$APP13" "$CORE13" >"$O/baseline/clamp.log"
        cp "$W/clamp/isolated.csv" "$O/baseline/"
        align 13
        align 12
        SCRATCH="$W/safety" OUT="$O/safety" bash "$T/safety/replay.sh" baseline
        ;;
    candidate)
        capture_panel 14
        WORK="$W/transfer" OUT="$O/transfer" bash "$T/transfer/replay.sh" mirror
        python3 "$T/pair.py" "$O/real" 12 13 14
        python3 "$T/persistence.py" "$O/real"
        python3 "$T/outcomes.py" "$O/real"
        python3 "$T/references.py" "$O/real"
        python3 "$T/polarity.py" "$AUDIO" "$APP" "$CORE" "$W/sign" "$O/real"
        cmp "$O/real/summary.csv" validation/v0.1.1-dev14/real/summary.csv
        ;;
    offsets)
        capture_panel 9
        for v in 9 14;do
            a=APP$v; lib=CORE$v
            mkdir -p "$W/offsets$v"
            (cd "$W/offsets$v"; PANEL="$W/dev$v/panel" PROJ="${!a}" LIB="${!lib}" ANCHOR="$W/offsets9" python3 "$S/offsets.py")
        done
        cp "$W/offsets14/offsets.csv" "$O/real/"
        align 14
        python3 "$T/align_compare.py" "$O/real"
        python3 "$T/reflected_starts.py" "$O/real" "$O/baseline"
        ;;
    controls)
        python3 "$T/timbre.py" "$W/timbre" "$O/timbre" 12 13 14
        PYTHONPATH="$T/controls:$PYTHONPATH" python3 "$T/weak.py" "$O/controls"
        mkdir -p "$W/controls"
        for s in bass swells;do
            flags=()
            if [[ "$s" == bass ]];then flags+=(--blind);fi
            for v in 13 14;do
                a=APP$v;lib=CORE$v
                python3 "$T/controls/$s.py" --app "${!a}" --core "${!lib}" "${flags[@]}" --out "$W/controls/$s$v.csv" --jobs "$JOBS"
            done
            python3 "$T/controls/$s.py" --base "$W/controls/${s}13.csv" --candidate "$W/controls/${s}14.csv" --out "$O/controls/$s.csv"
        done
        ;;
    isolation)
        python3 "$T/state.py" "$AUDIO" "$PRIMARY13" "$PRIMARY14" "$O"
        python3 "$T/state.py" "$AUDIO" "$MIRROR13" "$MIRROR14" "$O" mirror
        python3 "$T/ablation.py" "$O/real"
        ;;
    field)
        (cd "${FIELD_PCM:?Private field directory}"; sha256sum -c "$T/../../validation/v0.1.1-dev14/build/field.sha256")
        APP="$APP13" CORE="$CORE13" SCRATCH="$W/field13" bash "$Z/motion/replay.sh" field
        SCRATCH="$W/field" bash "$Z/motion/replay.sh" field
        python3 "$T/field.py" "$W/field" "$O/controls"
        python3 "$T/field_delta.py" "$W/field13" "$W/field" "$O/controls"
        python3 "$T/field_scores.py" "$W/field13" "$W/field" "$O/controls"
        cp "$W/field/observed/field/native/protections.csv" "$O/controls/field-protections.csv"
        ;;
    older) python3 "$T/other_field.py" "${OLD_PCM:?Directory with 12 archived PCM files}" "$W/older" "$O/controls";;
    offgrid)
        APP="$APP13" CORE="$CORE13" SCRATCH="$W/travel13" bash "$Z/motion/replay.sh" travel
        SCRATCH="$W/travel" bash "$Z/motion/replay.sh" travel
        python3 "$T/offgrid.py" "$W/travel/observed/travel" "$O/offgrid"
        python3 "$T/offgrid_delta.py" "$W/travel13" "$W/travel" "$O/offgrid"
        python3 "$T/grid_starts.py" "$O/offgrid"
        cp "$W/travel/observed/travel/"*summary.csv "$O/offgrid/"
        ;;
    transfer) WORK="$W/transfer" OUT="$O/transfer" bash "$T/transfer/replay.sh" series unseen boundary timbre branch hold reserve final;;
    safety) SCRATCH="$W/safety" OUT="$O/safety" bash "$T/safety/replay.sh" candidate;;
    bank)
        SCRATCH="$W/bank" bash "$T/bank/run.sh"
        mkdir -p "$O/bank"
        cp -r "$W/bank/next/compact/." "$O/bank/"
        ;;
    viewer)
        python3 "$T/viewer.py" "$O" "$PRIMARY12" "$PRIMARY13" "$PRIMARY14"
        node "$T/check_viewer.cjs" "$O/index.html"
        ;;
    sanitize)
        SCRATCH="$W/sanitize" bash "$Z/sanitize.sh"
        python3 "$T/sanitized_paths.py" "$AUDIO" "$PRIMARY13" "$O" "$W/sanitize/sanitize"
        ;;
    host)
        SCRATCH="$W/dev14" bash "$Z/replay.sh" host | tee "$O/build/host.log"
        cp "$W/dev14/host/"{limits.csv,trials.csv,frames.csv,transitions.csv,suites/results.json} "$O/build/"
        ;;
    timing)
        SCRATCH="$W/budget" bash "$Z/sidecar.sh"
        python3 "$T/benchmark.py" "$O/build"
        ;;
    *) echo "Unknown stage $stage" >&2;exit 2;;
    esac
done
