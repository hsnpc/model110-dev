#!/usr/bin/env bash
# Run outside both repositories, with absolute DEV/BANK/APPxx/ CORExx paths.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
: "${DEV:?}" "${BANK:?}" "${SCRATCH:?}" "${APP15:?}" "${APP16:?}" "${APP17:?}" "${CORE15:?}" "${CORE16:?}" "${CORE17:?}"
export JOBS="${JOBS:-2}" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export LAB="$PWD/bank/lab" OUT="$PWD/bank/aux" AUDIO="$PWD/audio"
t="$DEV/tests"
old="$t/v0.1.1-dev16/regression"
export PYTHONPATH="$old:$t/release18/prestudy/utils:$t/release16:$t/v0.1.1-dev12/bank:$t/v0.1.1-dev15/bank:$t/release18"
mkdir -p results
# The dev16 runner's second arm is our candidate. Report only files under results.
candidate() {
    APP16="$APP17" CORE16="$CORE17" REPLAY16="${REPLAY17:-dev17}" bash "$old/run.sh" "$@"
}
for task; do
    echo "$(date -u +%T) $task"
    if [[ "${FULL:-0}" != 1 ]]; then
        case "$task" in
            prep|restore|series15|grid15|inputs|audio|screen-tails) ;;
            *)
                for n in 15 16 17;do
                    var="CORE$n"
                    arm=$n
                    if [[ "$arm" == 17 && "${A8:-0}" == 1 ]];then arm=a8; fi
                    expected=$(awk -v v="$arm" '$1==v{print $2}' "$here/cores.txt")
                    actual=$(sha256sum "${!var}" | cut -d' ' -f1)
                    if [[ "$actual" != "$expected" ]];then
                        echo "Unexpected dev$n archive. Use FULL=1 to test a different candidate." >&2
                        exit 1
                    fi
                done
                ;;
        esac
    fi
    case "$task" in
        prep|restore|series15|grid15|audio) bash "$old/run.sh" "$task";;
        bank) python3 -u "$here/reach_bank.py";;
        unisons|reversal|mirror|fixed|held|modulation|expanded|beats|deep|trough|recorded|late)
            APP16="$APP17" CORE16="$CORE17" bash "$old/safety.sh" candidate build "$task";;
        reverse)
            export SCRATCH="$PWD/local"
            PYTHONPATH="$t/v0.1.1-dev16:$t/v0.1.1-dev15:$t/v0.1.1-dev14:$t/release18/prestudy/utils:$t/release16:$t/v0.1.1-dev12:$t/v0.1.1-dev11:$t/v0.1.1-dev10:$t/v0.1.1-dev9:$t/v0.1.1-dev6" python3 -u "$here/hold_cache.py"
            REPLAY16=dev17 PYTHONPATH="$old:$t/release18/prestudy/utils:$t/release16:$t/v0.1.1-dev6" python3 -u "$here/hold_screen.py"
            candidate hold-changes
            ;;
        inputs) python3 "$here/inputs.py" labels extra;;
        series)
            if [[ "${FULL:-0}" == 1 ]];then candidate series16
            else
                APP16="$APP17" CORE16="$CORE17" PYTHONPATH="$old:$t/release18/prestudy/utils:$t/release16:$t/v0.1.1-dev6" python3 -u "$here/refresh.py" series
            fi
            candidate continuous;;
        grid)
            if [[ "${FULL:-0}" == 1 ]];then candidate grid16
            else PYTHONPATH="$t/release18/prestudy/utils:$t/release16" python3 -u "$here/refresh.py" grid
            fi
            candidate offgrid;;
        reuse) python3 -u "$here/reuse.py";;
        pair)
            python3 -u "$here/pair.py" reverse series grid
            if [[ ! -d results/screen ]];then python3 -u "$here/pair.py" safety;fi;;
        field) python3 -u "$here/field_checks.py";;
        levels) candidate levels;;
        screen-tails) python3 -u "$here/screen_aux.py";;
        tail-results) python3 -u "$here/select_tails.py";;
        finish) python3 -u "$here/finish.py";;
        extra) python3 -u "$here/extra.py";;
        tails)
            if [[ "${FULL:-0}" == 1 ]];then candidate tails
            else
                export W="$PWD/bank/tailwork" B="$PWD/bank/tailbin" O="$PWD/bank/results/tails" A="$APP17" R="$AUDIO" LABEL=dev2 TAIL_WORKERS="$JOBS"
                mkdir -p "$W" "$B" "$O"
                cp "$CORE17" "$B/core.a"
                for panel in check overlap duet;do
                    PYTHONPATH="$t/release18/prestudy/utils:$t/release16" python3 -u "$t/release18/tails/$panel.py"
                done
            fi;;
        range)
            if [[ "${FULL:-0}" == 1 ]];then candidate range
            else python3 -u "$here/reach_aux.py" range reuse
            fi;;
        controls)
            if [[ "${FULL:-0}" == 1 ]];then candidate controls
            else
                PYTHONPATH="$t/release18/prestudy/utils:$t/release16" python3 -u "$t/release18/controls/panels.py" field --app "$APP17" --audio "$AUDIO" --work "$PWD/bank/work" --build "$(dirname "$CORE17")" --out "$PWD/bank/results" --jobs "$JOBS"
            fi;;
        auxiliary) candidate auxiliary; python3 -u "$here/aux_report.py";;
        *) echo "Unknown stage $task" >&2; exit 1;;
    esac
done
