#!/usr/bin/env bash
# Run 'base' before 'candidate', then 'score'. The primary panel supplies PRIMARY/long/inputs.csv.
set -euo pipefail
: "${APP9:?dev9 app root}" "${APP10:?dev10 app root}" "${CORE9:?dev9 core}" "${CORE10:?dev10 core}" "${AUDIO:?expanded bank}" "${WORK:?transfer scratch}" "${OUT:?transfer report}" "${PRIMARY:?primary dev9 scratch}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
N=$(cd "$(dirname "$0")" && pwd)
T=$(cd "$N/../.." && pwd)
D=$(dirname "$T")
export PYTHONPATH="$T/release18/prestudy/utils:$T/release16"
JOBS=${JOBS:-2}
H="$T/v0.1.1-dev6"
V="$T/v0.1.1-dev7/transfer"
P="$T/v0.1.1-dev4/holdout"
mkdir -p "$OUT" "$WORK"
capture(){
    local tag=$1 app="$2" lib="$3" panel set script
    local slot=dev6
    if [[ "$tag" == dev10 ]]; then slot=dev7; fi
    python3 "$V/reflect.py" --mode "$slot" --app "$app" --core "$lib" --audio "$AUDIO" --work "$WORK/reflect" --jobs "$JOBS"
    local pids=() pid
    for set in extra fresh previous earlier;do
        case "$set" in
            extra) script="$V/extra.py";;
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
    python3 "$N/recorders.py" --tag "$tag" --work "$WORK/recorders" --audio "$AUDIO" --out "$OUT/recorders" --app "$app" --core "$lib" --jobs "$JOBS"
    python3 "$N/sources.py" --tag "$tag" --work "$WORK/sources" --audio "$AUDIO" --out "$OUT/sources" --app "$app" --core "$lib" --jobs "$JOBS"
    python3 "$T/v0.1.1-dev3/holdout/capture.py" --app "$app" --core "$lib" --audio "$AUDIO" --work "$WORK/history/$tag" --jobs "$JOBS"
}
if (( $# == 0 ));then set -- baseline-crests directions-base relative-base base directions crests candidate score levels relative verify posthoc;fi
for stage;do
    case "$stage" in
        relative-base)
            python3 "$N/relative.py" --audio "$AUDIO" --work "$WORK/relative/dev9" --core "$CORE9" --app "$APP9" --tag dev9 --out "$OUT/relative" --jobs "$JOBS"
            python3 "$N/relative_score.py" "$WORK/relative" "$OUT/relative" dev9
            python3 "$N/sensitivity.py" "$WORK/relative" "$OUT/relative" dev9
            ;;
        relative)
            python3 "$N/relative.py" --audio "$AUDIO" --work "$WORK/relative/dev10" --core "$CORE10" --app "$APP10" --tag dev10 --out "$OUT/relative" --jobs "$JOBS"
            python3 "$N/relative_score.py" "$WORK/relative" "$OUT/relative" dev10
            python3 "$N/sensitivity.py" "$WORK/relative" "$OUT/relative" dev10
            ;;
        posthoc)
            python3 "$N/reflected_offsets.py" --app9 "$APP9" --app10 "$APP10" --core9 "$CORE9" --core10 "$CORE10" --work "$WORK/reflected-offsets" --out "$OUT/reflected-offsets" --audio "$AUDIO" --base "$WORK/reflect" --jobs "$JOBS"
            python3 "$N/own_offsets.py" "$WORK/reflected-offsets" "$OUT/reflected-offsets" "$AUDIO"
            python3 "$N/verify_offsets.py" "$OUT/reflected-offsets" "$CORE9" "$CORE10"
            ;;
        directions-base)
            python3 "$N/directions.py" --audio "$AUDIO" --work "$WORK/directions/dev9" --core "$CORE9" --app "$APP9" --tag dev9 --out "$OUT/directions" --jobs "$JOBS"
            python3 "$N/direction_score.py" "$WORK/directions" "$OUT/directions" dev9
            python3 "$N/directions.py" --audio "$AUDIO" --work "$WORK/long-pause/dev9" --core "$CORE9" --app "$APP9" --tag dev9 --out "$OUT/long-pause" --jobs "$JOBS" --extended
            python3 "$N/direction_score.py" "$WORK/long-pause" "$OUT/long-pause" dev9
            ;;
        directions)
            python3 "$N/directions.py" --audio "$AUDIO" --work "$WORK/directions/dev10" --core "$CORE10" --app "$APP10" --tag dev10 --out "$OUT/directions" --jobs "$JOBS"
            python3 "$N/direction_score.py" "$WORK/directions" "$OUT/directions" dev10
            python3 "$N/directions.py" --audio "$AUDIO" --work "$WORK/long-pause/dev10" --core "$CORE10" --app "$APP10" --tag dev10 --out "$OUT/long-pause" --jobs "$JOBS" --extended
            python3 "$N/direction_score.py" "$WORK/long-pause" "$OUT/long-pause" dev10
            python3 "$N/thresholds.py" "$WORK" "$OUT"
            python3 "$N/equal_time.py" "$WORK" "$OUT"
            ;;
        verify)
            python3 "$N/verify.py" "$OUT" "$CORE6" "$CORE9" "$CORE10"
            python3 "$N/effects.py" "$OUT"
            ;;
        base) capture dev9 "$APP9" "$CORE9";;
        candidate) capture dev10 "$APP10" "$CORE10";;
        score)
            python3 "$V/reflect.py" --mode score --base "$PRIMARY" --work "$WORK/reflect" --out "$WORK/mirrored"
            python3 "$N/panels.py" "$WORK"
            plan="$D/validation/v0.1.1-dev9/transfer/plateau/plan.csv"
            python3 "$P/plateau.py" --audio "$AUDIO" --out "$WORK/plateau" --reuse-plan "$plan" --plan-sha "$(sha256sum "$plan" | cut -d' ' -f1)" --dev3-app "$APP9" --dev3-core "$CORE9" --first-app "$APP9" --first-core "$CORE9" --dev4-app "$APP10" --dev4-core "$CORE10"
            python3 "$P/plateau_score.py" "$WORK/plateau"
            python3 "$N/compact.py" "$WORK" "$OUT"
            python3 "$N/clock.py" "$WORK" "$OUT"
            python3 "$N/outliers.py" "$WORK" "$OUT"
            if [[ -e "$OUT/crest-builds.csv" ]];then python3 "$N/verify.py" "$OUT" "$CORE6" "$CORE9" "$CORE10"; fi
            ;;
        baseline-crests)
            python3 "$N/crest.py" --dev6 "${CORE6:?dev6 core for the fixed reference}" --dev9 "$CORE9" --app "$APP9" --work "$WORK/crest" --out "$WORK/baseline-crests" --audio "$AUDIO" --jobs "$JOBS"
            ;;
        crests)
            python3 "$N/crest.py" --dev6 "${CORE6:?dev6 core for the fixed reference}" --dev9 "$CORE9" --dev10 "$CORE10" --app "$APP10" --work "$WORK/crest" --out "$OUT" --audio "$AUDIO" --jobs "$JOBS"
            ;;
        levels)
            python3 "$N/levels.py" --app9 "$APP9" --app10 "$APP10" --core9 "$CORE9" --core10 "$CORE10" --audio "$AUDIO" --main "$WORK/sources" --out "$OUT/levels" --work "$WORK/levels"
            ;;
        *) exit 2;;
    esac
done
