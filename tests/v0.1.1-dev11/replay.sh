#!/usr/bin/env bash
# Run the comparison outside the source projects. Use fixed absolute input paths.
set -euo pipefail
: "${APP9:?dev9 app}" "${APP10:?dev10 app}" "${APP11:?dev11 app}" "${AUDIO:?RealAudio directory}" "${SCRATCH:?empty work directory}"
N=$(cd "$(dirname "$0")" && pwd)
D=$(cd "$N/../.." && pwd)
cd "$D"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 JOBS="${JOBS:-2}" DEV="$D"
S="$D/tests/v0.1.1-dev10"
G="$D/tests/v0.1.1-dev2"
V="$D/validation/v0.1.1-dev10"
export PYTHONPATH="$D/tests/release18/prestudy/utils:$D/tests/release16:$N:$S:$D/tests/v0.1.1-dev9"
mkdir -p "$SCRATCH"
R=$(realpath "$SCRATCH")
O="$R/report"
mkdir -p "$O"/{build,real,baseline,controls,response}
L="$R/dev9/panel"
Y="$R/dev11/panel"
for i in 6 9 10 11;do export "CORE$i=$R/dev$i/native/core.a";done
export APP="$APP11" CORE="$CORE11" BASE_APP="$APP10" BASE_CORE="$CORE10" FINAL_APP="$APP11" FINAL_CORE="$CORE11"
capture_panel(){
    local arm="$1" proj="APP$1" lib="CORE$1" dest="$R/dev$1/panel"
    python3 tests/release18/motion/panel.py --app "${!proj}" --audio "$AUDIO" --core "${!lib}" \
        --out "$dest/long" --scratch "$dest/traces" --workers "$JOBS"
}
offset_panel(){
    local i="$1" proj="APP$1" lib="CORE$1"
    mkdir -p "$R/offsets$i"
    (cd "$R/offsets$i"; PANEL="$R/dev$i/panel" ANCHOR="$R/offsets9" PROJ="${!proj}" LIB="${!lib}" python3 "$S/offsets.py")
    cp "$R/offsets$i/offsets.csv" "$O/$2/"
}
if (( $# == 0 ));then
    set -- build baseline primary response state controls offgrid bank transfer safety neighbors viewer sanitize host timing
    if [[ -n ${FIELD_PCM:-} ]]; then set -- "$@" field;fi
    if [[ -n ${OLD_MEDIA:-} ]];then set -- "$@" older;fi
fi
for stage;do
    echo "Starting $stage"
    case "$stage" in
        build)
            (cd "$AUDIO";sha256sum -c "$V/build/audio.sha256")
            python3 "$S/audio.py" "$AUDIO" "$O/build"
            python3 "$N/check_app.py" "$APP" "$O/build/dev11.sha256" |tee "$O/build/app.log"
            cmp "$O/build/dev11.sha256" validation/v0.1.1-dev11/build/dev11.sha256
            for i in 6 9 10 11;do
                var=APP$i
                if [[ $i == 6 && -z ${APP6:-} ]];then continue;fi
                python3 tests/range/native.py --app-root "${!var}" --out "$R/dev$i/native"
            done
            ;;
        baseline)
            capture_panel 9
            capture_panel 10
            python3 "$S/audit.py" --base "$L" --candidate "$R/dev10/panel" --out "$R/baseline" --audio "$AUDIO"
            for f in cases.csv summary.csv streams.csv;do cmp "$R/baseline/$f" "$V/real/$f";done
            offset_panel 9 baseline
            cmp "$O/baseline/offsets.csv" "$V/baseline/offsets.csv"
            python3 "$N/turns.py" "$AUDIO" "$R/turns" "$O/response/baseline" prepare 9 10
            ;;
        primary)
            capture_panel 11
            cp "$Y/long/identity.json" "$O/build/primary.json"
            gzip -nc "$Y/long/inputs.csv" >"$O/build/panel-inputs.csv.gz"
            python3 "$N/settlement.py" --base "$L" --candidate "$Y" --out "$O/real" --audio "$AUDIO"
            python3 "$N/persistence.py" "$O/real"
            python3 "$N/recordings.py" "$O/real"
            python3 "$N/ledger.py" "$O"
            for f in endpoints sensitivity;do python3 "$N/$f.py" "$L" "$Y" "$O/real";done
            offset_panel 11 real
            mkdir -p "$R/probe11"
            (cd "$R/probe11";PANEL="$Y" PROJ="$APP" LIB="$CORE" python3 "$S/probe.py")
            cp "$R/probe11/summary.csv" "$O/real/traces.csv"
            gzip -nc "$R/probe11/frames.csv" >"$O/real/observer.csv.gz"
            python3 "$N/diagnostics.py" "$O"
            python3 "$N/leftovers.py" "$O" "$Y" "$AUDIO"
            python3 "$N/summarize.py" "$O"
            python3 "$N/acoustic.py" "$AUDIO" "$L" "$O/real"
            python3 "$N/comparison.py" "$O"
            python3 "$N/precorrection.py" "$V" "$O/real"
            ;;
        response)
            python3 "$N/turns.py" "$AUDIO" "$R/turns" "$O/response" 11
            for f in exits retirement extended;do python3 "$N/$f.py" "$R/turns" "$O/response";done
            ;;
        state) python3 "$N/state.py" "$AUDIO" "$L" "$Y" "$O";;
        controls)
            WORK="$R/controls" OUT="$O/controls" bash "$N/controls/run.sh"
            python3 "$N/controls/weak.py" "$O/controls";;
        field)
            (cd "${FIELD_PCM:?Private audio directory}" && sha256sum -c "$V/build/field.sha256")
            SCRATCH="$R/field" bash "$G/motion/replay.sh" field
            python3 "$N/field.py" "$R/field" "$O/controls";;
        offgrid)
            SCRATCH="$R/travel" bash "$G/motion/replay.sh" travel
            python3 "$N/offgrid.py" "$R/travel/observed/travel" "$O/offgrid";;
        bank) SCRATCH="$R/bank" bash "$N/bank/run.sh";;
        transfer) PRIMARY="$L" WORK="$R/transfer" OUT="$O/transfer" bash "$N/transfer/replay.sh";;
        safety) NATIVE11="$R/dev11/native" SCRATCH="$R/safety" OUT="$O/safety" bash "$N/safety/all.sh";;
        neighbors) python3 "$N/neighbors.py" "$R/neighbors" "$O/controls";;
        older) python3 "$N/older.py" "${OLD_MEDIA:?Directory containing 12 private videos}" "$R/older" "$O/controls";;
        viewer)
            python3 "$N/viewer.py" "$O"
            node "$N/check_viewer.cjs" "$O/index.html";;
        sanitize)
            SCRATCH="$R/sanitize" bash "$G/sanitize.sh"
            python3 "$N/sanitized_paths.py" "$AUDIO" "$L" "$O" "$R/sanitize/sanitize";;
        host) SCRATCH="$R/dev11" bash "$G/replay.sh" host;;
        timing)
            SCRATCH="$R/budget" bash "$G/sidecar.sh"
            python3 "$N/benchmark.py" "$O/build";;
        *) echo "Unknown stage $stage" >&2;exit 2;;
    esac
done
