#!/usr/bin/env bash
# Paired replays for the 0.1.1-dev7 portable engine.
set -euo pipefail
: "${APP5:?dev5 Android root}" "${APP6:?dev6 Android root}" "${APP7:?dev7 Android root}"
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
export CORE5="$W/dev5/native/core.a" CORE6="$W/dev6/native/core.a" CORE7="$W/dev7/native/core.a"
export BASE_APP="$APP6" BASE_CORE="$CORE6" FINAL_APP="$APP7" FINAL_CORE="$CORE7"
export APP="$APP7" CORE="$CORE7"
L="$W/dev6/panel"
R="$W/dev7/panel"
capture(){
    python3 tests/release18/motion/panel.py --app "$1" --audio "$AUDIO" --core "$2" \
        --out "$3/long" --scratch "$3/traces" --workers "$JOBS"
}
if (( $# == 0 )); then
    set -- build baseline primary response viewer controls offgrid transfer bank safety field sanitize host timing
fi
for stage; do
    echo "Starting $stage"
    case "$stage" in
        build)
            python3 "$N/check_app.py" "$APP7" "$O/build/dev7.sha256" |tee "$O/build/app.log"
            cmp "$O/build/dev7.sha256" "$D/validation/v0.1.1-dev7/build/dev7.sha256"
            for i in 5 6 7; do
                var=APP$i
                python3 tests/range/native.py --app-root "${!var}" --out "$W/dev$i/native"
                (cd "$W/dev$i/native" && grep '  core.a$' "$D/validation/v0.1.1-dev$i/build/native.sha256" |sha256sum -c -)
            done
            (cd "$W/dev7/native" && sha256sum core.a play jobs) >"$O/build/native.sha256"
            ;;
        baseline)
            capture "$APP6" "$CORE6" "$L"
            python3 "$N/audit.py" --base "$L" --audio "$AUDIO" --out "$O/baseline"
            python3 "$N/trace.py" --base "$L" --app "$APP6" --core "$CORE6" --audio "$AUDIO" --out "$O/baseline" --jobs "$JOBS"
            ;;
        primary)
            capture "$APP7" "$CORE7" "$R"
            python3 "$N/audit.py" --base "$L" --candidate "$R" --audio "$AUDIO" --out "$O/real"
            python3 "$N/recordings.py" "$O/real"
            python3 "$N/ledger.py" "$O"
            python3 "$N/sensitivity.py" "$L" "$R" "$O/real"
            args=(--audio "$AUDIO" --app "$APP7" --core "$CORE7" --app0 "$APP6" --core0 "$CORE6" --out "$O/real")
            python3 "$N/extension.py" "${args[@]}" --work "$W/ext" --left "$L" --right "$R"
            python3 "$N/continuation.py" "${args[@]}" --work "$W/model"
            ;;
        response)
            args=(--out "$O/response" --audio "$AUDIO")
            opts=(--app6 "$APP6" --core6 "$CORE6" --app7 "$APP7" --core7 "$CORE7")
            python3 "$N/response.py" --app5 "$APP5" --core5 "$CORE5" --left "$L" --right "$R" --work "$W/response" "${args[@]}"
            python3 "$N/offsets.py" --app5 "$APP5" --core5 "$CORE5" --work "$W/rescore" "${opts[@]}" "${args[@]}"
            python3 "$N/alignment.py" --work "$W/align" "${opts[@]}" "${args[@]}"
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
            cp "$W/travel/observed/travel/"*summary.csv "$O/offgrid/"
            ;;
        field)
            SCRATCH="$W/field" bash "$G/motion/replay.sh" field
            python3 "$N/field.py" "$W/field" "$O/controls"
            cp "$W/field/observed/field/native/protections.csv" "$O/controls/field-protections.csv"
            ;;
        transfer)
            PRIMARY="$L" WORK="$W/transfer" OUT="$O/transfer" bash "$N/transfer/replay.sh"
            ;;
        safety)
            SCRATCH="$W/safety" bash "$N/safety/replay.sh"
            ;;
        bank)
            SCRATCH="$W/bank" bash "$N/bank/run.sh"
            ;;
        sanitize)
            SCRATCH="$W/sanitize" bash "$G/sanitize.sh" 2>&1 |tee "$O/build/sanitize.log"
            ;;
        host)
            SCRATCH="$W/dev7" bash "$G/replay.sh" host 2>&1 |tee "$O/build/host.log"
            cp "$W/dev7/host/"{limits.csv,trials.csv,frames.csv,transitions.csv,suites/results.json} "$O/build/"
            ;;
        timing)
            SCRATCH="$W/budget" bash "$G/sidecar.sh" |tee "$O/build/sidecar.log"
            python3 "$N/benchmark.py" "$O/build" |tee "$O/build/benchmark.log"
            ;;
        *) echo "Unknown stage $stage" >&2;exit 2;;
    esac
done
