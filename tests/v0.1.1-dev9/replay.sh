#!/usr/bin/env bash
# Recreate the comparison outside the application and the archived validation tree.
set -euo pipefail
: "${APP6:?dev6 Android root}" "${APP7:?dev7 Android root}" "${APP8:?dev8 Android root}" "${APP9:?dev9 Android root}"
: "${AUDIO:?Expanded RealAudio catalog}" "${SCRATCH:?Absolute path to an empty directory}"
N=$(cd "$(dirname "$0")" && pwd)
D=$(cd "$N/../.." && pwd)
export N D DEV="$D" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$D/tests/release18/prestudy/utils:$D/tests/release16" JOBS="${JOBS:-3}"
mkdir -p "$SCRATCH"
R=$(realpath "$SCRATCH")
O="$R/report"
export R O W="$R" E="$APP9/app/src/main/cpp/mono"
cd "$D"
G="$D/tests/v0.1.1-dev2"
V="$D/validation/v0.1.1-dev9"
mkdir -p "$O"/{baseline,real,build,controls,focus,offgrid,response}
for i in 6 7 8 9; do export "CORE$i=$R/dev$i/native/core.a";done
export APP="$APP9" CORE="$CORE9" BASE_APP="$APP8" BASE_CORE="$CORE8" FINAL_APP="$APP9" FINAL_CORE="$CORE9"
L="$R/dev8/panel"
Y="$R/dev9/panel"
capture(){
    python3 tests/release18/motion/panel.py --app "$1" --audio "$AUDIO" --core "$2" \
        --out "$3/long" --scratch "$3/traces" --workers "$JOBS"
}
if (( $# == 0 ));then
    set -- build baseline primary response controls offgrid field bank transfer safety state viewer sanitize host timing
fi
for stage;do
    echo "Starting $stage"
    case "$stage" in
        build)
            (cd "$AUDIO" && sha256sum -c "$V/build/audio.sha256")
            python3 "$N/audio.py" "$AUDIO" "$O/build"
            python3 "$N/check_app.py" "$APP9" "$O/build/dev9.sha256" |tee "$O/build/app.log"
            cmp "$O/build/dev9.sha256" "$V/build/dev9.sha256"
            for i in 6 7 8 9; do
                var=APP$i
                python3 tests/range/native.py --app-root "${!var}" --out "$R/dev$i/native"
                (cd "$R/dev$i/native" && grep '  core.a$' "$D/validation/v0.1.1-dev$i/build/native.sha256" |sha256sum -c -)
                if ((i>=7));then bash "$N/reed-player.sh" "${!var}" "$R/dev$i/native/core.a" "$R/play$i";fi
            done
            (cd "$R/dev9/native" && sha256sum core.a play jobs) >"$O/build/native.sha256"
            ;;
        baseline)
            capture "$APP8" "$CORE8" "$L"
            cp "$L/long/identity.json" "$O/build/primary-dev8.json"
            bash "$N/baseline.sh"
            python3 "$N/reeds.py" "$O/baseline" "$R/reed" "$R/play7" "$R/play8"
            ;;
        primary)
            capture "$APP9" "$CORE9" "$Y"
            cp "$Y/long/identity.json" "$O/build/primary.json"
            python3 "$N/audit.py" --base "$L" --candidate "$Y" --audio "$AUDIO" --out "$O/real"
            python3 "$N/persistence.py" "$O/real"
            python3 "$N/recordings.py" "$O/real"
            python3 "$N/ledger.py" "$O"
            python3 "$N/leftovers.py" "$O"
            python3 "$N/sensitivity.py" "$L" "$Y" "$O/real"
            python3 "$N/endpoints.py" "$L" "$Y" "$O/real"
            python3 "$N/acoustic.py" "$AUDIO" "$L" "$O/real"
            ;;
        response)
            python3 "$N/response.py" --app7 "$APP7" --core7 "$CORE7" --left "$L" --right "$Y" \
                --work "$R/response" --out "$O/response" --audio "$AUDIO"
            python3 "$N/alignment.py" --work "$R/align" --app8 "$APP8" --core8 "$CORE8" --app9 "$APP9" \
                --core9 "$CORE9" --out "$O/response" --audio "$AUDIO"
            python3 "$N/reeds.py" "$O/focus" "$R/reed" "$R/play7" "$R/play8" "$R/play9"
            python3 "$N/other_reeds.py" "$O/response" "$R/play8" "$R/play9"
            ;;
        controls)
            WORK="$R/controls" OUT="$O/controls" bash "$N/controls/run.sh"
            python3 "$N/controls/weak.py" "$O/controls"
            ;;
        offgrid)
            SCRATCH="$R/travel" bash "$G/motion/replay.sh" travel
            python3 "$N/offgrid.py" "$R/travel/observed/travel" "$O/offgrid"
            cp "$R/travel/observed/travel/identity.json" "$O/build/offgrid.json"
            cp "$R/travel/observed/travel/"*summary.csv "$O/offgrid/"
            ;;
        field)
            (cd "${FIELD_PCM:?Private PCM location}" && sha256sum -c "$V/build/field.sha256")
            SCRATCH="$R/field" bash "$G/motion/replay.sh" field
            python3 "$N/field.py" "$R/field" "$O/controls"
            cp "$R/field/observed/field/native/streams.csv" "$O/build/field-driver.csv"
            cp "$R/field/observed/field/native/protections.csv" "$O/controls/field-protections.csv"
            ;;
        transfer)
            PRIMARY="$L" WORK="$R/transfer" OUT="$O/transfer" bash "$N/transfer/replay.sh"
            ;;
        safety)
            NATIVE6="$R/dev6/native" NATIVE8="$R/dev8/native" NATIVE9="$R/dev9/native" \
                SCRATCH="$R/safety" OUT="$O/safety" bash "$N/safety/replay.sh"
            ;;
        bank)
            SCRATCH="$R/bank" bash "$N/bank/run.sh"
            mkdir -p "$O/bank"
            cp -R "$R/bank/next/compact/." "$O/bank/"
            ;;
        state)
            python3 "$N/state.py" "$AUDIO" "$L" "$Y" "$O" "$R/reed" "$R/bank/next/lab/pcm" |tee "$O/build/state.log"
            ;;
        viewer)
            python3 "$N/viewer.py" "$O" "$L" "$Y"
            node "$N/check_viewer.cjs" "$O/index.html" |tee "$O/build/viewer.log"
            ;;
        sanitize)
            SCRATCH="$R/sanitize" bash "$G/sanitize.sh" 2>&1 |tee "$O/build/sanitize.log"
            ;;
        host)
            SCRATCH="$R/dev9" bash "$G/replay.sh" host 2>&1 |tee "$O/build/host.log"
            cp "$R/dev9/host/"{limits.csv,trials.csv,frames.csv,transitions.csv,suites/results.json} "$O/build/"
            ;;
        timing)
            SCRATCH="$R/budget" bash "$G/sidecar.sh" |tee "$O/build/sidecar.log"
            python3 "$N/benchmark.py" "$O/build" |tee "$O/build/benchmark.log"
            ;;
        *) echo "Unknown stage $stage" >&2;exit 2;;
    esac
done
