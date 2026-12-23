#!/usr/bin/env bash
# Paired replays for the 0.1.1-dev8 portable engine.
set -euo pipefail
: "${APP5:?dev5 Android root}" "${APP6:?dev6 Android root}" "${APP7:?dev7 Android root}" "${APP8:?dev8 Android root}"
: "${SCRATCH:?absolute path to a clean directory}"
N=$(cd "$(dirname "$0")" && pwd)
D=$(cd "$N/../.." && pwd)
cd "$D"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 DEV="$D"
export PYTHONPATH="$D/tests/release18/prestudy/utils:$D/tests/release16"
export JOBS="${JOBS:-3}"
mkdir -p "$SCRATCH"
W=$(realpath "$SCRATCH")
O="$W/report"
G="$D/tests/v0.1.1-dev2"
mkdir -p "$O"/{baseline,real,build,controls,offgrid,response}
export CORE5="$W/dev5/native/core.a" CORE6="$W/dev6/native/core.a" CORE7="$W/dev7/native/core.a" CORE8="$W/dev8/native/core.a"
export BASE_APP="$APP7" BASE_CORE="$CORE7" FINAL_APP="$APP8" FINAL_CORE="$CORE8"
export APP="$APP8" CORE="$CORE8"
L="$W/dev7/panel"
R="$W/dev8/panel"
capture(){
    python3 tests/release18/motion/panel.py --app "$1" --audio "$AUDIO" --core "$2" \
        --out "$3/long" --scratch "$3/traces" --workers "$JOBS"
}
if (( $# == 0 )); then
    set -- build baseline primary controls offgrid transfer bank safety response viewer field sanitize host timing
fi
for stage; do
    echo "Starting $stage"
    case "$stage" in
        build)
            python3 "$N/check_app.py" "$APP8" "$O/build/dev8.sha256" |tee "$O/build/app.log"
            cmp "$O/build/dev8.sha256" "$D/validation/v0.1.1-dev8/build/dev8.sha256"
            for i in 5 6 7 8; do
                var=APP$i
                python3 tests/range/native.py --app-root "${!var}" --out "$W/dev$i/native"
                (cd "$W/dev$i/native" && grep '  core.a$' "$D/validation/v0.1.1-dev$i/build/native.sha256" |sha256sum -c -)
            done
            (cd "$W/dev8/native" && sha256sum core.a play jobs) >"$O/build/native.sha256"
            ;;
        baseline)
            capture "$APP7" "$CORE7" "$L"
            cp "$L/long/identity.json" "$O/build/primary-dev7.json"
            python3 "$N/audit.py" --base "$L" --audio "$AUDIO" --out "$O/baseline"
            python3 "$N/persistence.py" "$O/baseline"
            python3 "$N/trace.py" --base "$L" --app "$APP7" --core "$CORE7" --audio "$AUDIO" --out "$O/baseline" --jobs "$JOBS"
            ;;
        primary)
            capture "$APP8" "$CORE8" "$R"
            cp "$R/long/identity.json" "$O/build/primary.json"
            python3 "$N/audit.py" --base "$L" --candidate "$R" --audio "$AUDIO" --out "$O/real"
            python3 "$N/persistence.py" "$O/real"
            python3 "$N/acoustic.py" "$AUDIO" "$L" "$O/real"
            python3 "$N/state.py" "$AUDIO" "$APP8" "$CORE8" "$L" "$R" "$O/real" |tee "$O/build/state.log"
            python3 "$N/recordings.py" "$O/real"
            python3 "$N/ledger.py" "$O"
            python3 "$N/sensitivity.py" "$L" "$R" "$O/real"
            python3 "$N/endpoints.py" "$L" "$R" "$O/real"
            args=(--audio "$AUDIO" --app "$APP8" --core "$CORE8" --app0 "$APP7" --core0 "$CORE7" --out "$O/real")
            python3 "$N/extension.py" "${args[@]}" --work "$W/ext" --left "$L" --right "$R"
            python3 "$N/continuation.py" "${args[@]}" --work "$W/model"
            ;;
        response)
            args=(--out "$O/response" --audio "$AUDIO")
            opts=(--app7 "$APP7" --core7 "$CORE7" --app8 "$APP8" --core8 "$CORE8")
            python3 "$N/response.py" --app6 "$APP6" --core6 "$CORE6" --left "$L" --right "$R" --work "$W/response" "${args[@]}"
            python3 "$N/offsets.py" --app5 "$APP5" --core5 "$CORE5" --app6 "$APP6" --core6 "$CORE6" --work "$W/rescore" "${opts[@]}" "${args[@]}"
            python3 "$N/alignment.py" --work "$W/align" "${opts[@]}" "${args[@]}"
            for k in harp ocarina; do
                python3 "$N/examples.py" "$k" --app6 "$APP6" --core6 "$CORE6" "${opts[@]}" "${args[@]}"
            done
            ;;
        viewer)
            python3 "$N/viewer.py" "$O" "$L" "$R"
            node "$N/check_viewer.cjs" "$O/index.html" |tee "$O/build/viewer.log"
            ;;
        controls)
            WORK="$W/controls" OUT="$O/controls" bash "$N/controls/run.sh"
            ;;
        offgrid)
            SCRATCH="$W/travel" bash "$G/motion/replay.sh" travel
            python3 "$N/offgrid.py" "$W/travel/observed/travel" "$O/offgrid"
            cp "$W/travel/observed/travel/identity.json" "$O/build/offgrid.json"
            cp "$W/travel/observed/travel/"*summary.csv "$O/offgrid/"
            ;;
        field)
            SCRATCH="$W/field" bash "$G/motion/replay.sh" field
            python3 "$N/field.py" "$W/field" "$O/controls"
            cp "$W/field/observed/field/native/streams.csv" "$O/build/field-driver.csv"
            cp "$W/field/observed/field/native/protections.csv" "$O/controls/field-protections.csv"
            ;;
        transfer)
            PRIMARY="$L" WORK="$W/transfer" OUT="$O/transfer" bash "$N/transfer/replay.sh"
            ;;
        safety)
            NATIVE6="$W/dev6/native" NATIVE7="$W/dev7/native" NATIVE8="$W/dev8/native" \
                SCRATCH="$W/safety" OUT="$O/safety" bash "$N/safety/replay.sh" baseline candidate score extra7 extra8 extras
            SCRATCH="$W/safety" OUT="$O/safety" python3 "$N/safety/plateau.py"
            python3 "$N/reeds.py" "$O/response" "$W/safety/focus/dev7/player" "$W/safety/focus/dev8/player"
            python3 "$N/reed_phases.py" "$O/response" "$W/safety/focus/dev7/player" "$W/safety/focus/dev8/player"
            ;;
        bank)
            SCRATCH="$W/bank" bash "$N/bank/run.sh"
            mkdir -p "$O/bank"
            cp -R "$W/bank/next/compact/." "$O/bank/"
            ;;
        sanitize)
            SCRATCH="$W/sanitize" bash "$G/sanitize.sh" 2>&1 |tee "$O/build/sanitize.log"
            ;;
        host)
            SCRATCH="$W/dev8" bash "$G/replay.sh" host 2>&1 |tee "$O/build/host.log"
            cp "$W/dev8/host/"{limits.csv,trials.csv,frames.csv,transitions.csv,suites/results.json} "$O/build/"
            ;;
        timing)
            SCRATCH="$W/budget" bash "$G/sidecar.sh" |tee "$O/build/sidecar.log"
            python3 "$N/benchmark.py" "$O/build" |tee "$O/build/benchmark.log"
            ;;
        *) echo "Unknown stage $stage" >&2;exit 2;;
    esac
done
