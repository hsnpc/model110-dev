#!/usr/bin/env bash
# Run 'base' before 'candidate', then 'score'. The primary panel supplies PRIMARY/long/inputs.csv.
set -euo pipefail
: "${APP6:?dev6 app root}" "${APP7:?dev7 app root}" "${CORE6:?dev6 core}" "${CORE7:?dev7 core}" "${AUDIO:?expanded bank}" "${WORK:?transfer scratch}" "${OUT:?transfer report}" "${PRIMARY:?primary dev6 scratch}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
N=$(cd "$(dirname "$0")" && pwd)
T=$(cd "$N/../.." && pwd)
D=$(dirname "$T")
export PYTHONPATH="$T/release18/prestudy/utils:$T/release16"
JOBS=${JOBS:-2}
H="$T/v0.1.1-dev6"
P="$T/v0.1.1-dev4/holdout"
mkdir -p "$OUT" "$WORK"
capture(){
    local tag=$1 app="$2" lib="$3" panel set script
    python3 "$N/reflect.py" --mode "$tag" --app "$app" --core "$lib" --audio "$AUDIO" --work "$WORK/reflect" --jobs "$JOBS"
    local pids=() pid
    for set in extra fresh previous earlier;do
        case "$set" in
            extra) script="$N/extra.py";;
            fresh) script="$H/holdout.py";;
            previous) script="$T/v0.1.1-dev5/holdout/new.py";;
            earlier) script="$P/trials.py";;
        esac
        for panel in baseline confirm;do
            python3 "$script" --app "$app" --core "$lib" --audio "$AUDIO" --panel "$panel" --work "$WORK/$set-$panel/$tag" &
            pids+=("$!")
            if (( ${#pids[@]} >= JOBS ));then
                wait "${pids[0]}"
                pids=("${pids[@]:1}")
            fi
        done
    done
    for pid in "${pids[@]}";do wait "$pid";done
    python3 "$T/v0.1.1-dev3/holdout/capture.py" --app "$app" --core "$lib" --audio "$AUDIO" --work "$WORK/history/$tag" --jobs "$JOBS"
}
if (( $# == 0 ));then set -- base candidate score;fi
for stage;do
    case "$stage" in
        base) capture dev6 "$APP6" "$CORE6";;
        candidate) capture dev7 "$APP7" "$CORE7";;
        score)
            python3 "$N/reflect.py" --mode score --base "$PRIMARY" --work "$WORK/reflect" --out "$WORK/mirrored"
            python3 "$N/panels.py" "$WORK"
            plan="$D/validation/v0.1.1-dev6/holdout/plateau/plan.csv"
            python3 "$P/plateau.py" --audio "$AUDIO" --out "$WORK/plateau" --reuse-plan "$plan" --plan-sha "$(sha256sum "$plan" | cut -d' ' -f1)" --dev3-app "$APP6" --dev3-core "$CORE6" --first-app "$APP6" --first-core "$CORE6" --dev4-app "$APP7" --dev4-core "$CORE7"
            python3 "$P/plateau_score.py" "$WORK/plateau"
            python3 "$N/compact.py" "$WORK" "$OUT"
            python3 "$N/clock.py" "$WORK" "$OUT"
            python3 "$N/outliers.py" "$WORK" "$OUT"
            ;;
        *) exit 2;;
    esac
done
