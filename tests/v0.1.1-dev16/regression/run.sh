#!/usr/bin/env bash
# Host replay, run from a fresh scratch directory with DEV, BANK, APP15, APP16, CORE15, CORE16 set.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 JOBS="${JOBS:-4}"
: "${DEV:?absolute developer kit path}" "${BANK:?expanded audio}" "${APP15:?baseline project}"
t="$DEV/tests"
s="$t/v0.1.1-dev15"
w="$PWD"
export LAB="$w/bank/lab" OUT="$w/bank/aux" AUDIO="$w/audio"
export PYTHONPATH="$t/release18/prestudy/utils:$t/release16:$t/v0.1.1-dev12/bank:$s/bank"
mkdir -p "$LAB" "$OUT" "$w/report"
for step; do
    date -u; echo "Starting $step"
    case "$step" in
        prep)
            python3 "$t/v0.1.1-dev10/bank/expanded.py" "$BANK" "$AUDIO"
            APP="$APP15" python3 "$t/release17/decay/bank.py" prep
            python3 "$t/v0.1.1-dev2/bank/verify_inputs.py" "$AUDIO" "$LAB" - "$w/report/inputs.csv.gz"
            cmp <(gzip -cd "$w/report/inputs.csv.gz") <(gzip -cd "$DEV/validation/v0.1.1-dev15/bank/inputs.csv.gz")
            ;;
        audio) python3 -u "$HERE/field.py" prepare;;
        field) python3 -u "$HERE/field.py" replay;;
        restore) python3 -u "$HERE/auxiliary.py" prepare;;
        auxiliary) python3 -u "$HERE/auxiliary.py" compare; python3 -B "$HERE/aux_edits.py";;
        baseline)
            bash "$HERE/safety.sh" reference build beats deep trough expanded recorded late
            ;;
        safety)
            bash "$HERE/safety.sh" candidate build unisons reversal mirror fixed held modulation expanded vibrato beats deep trough recorded late
            ;;
        interference)
            python3 -u "$HERE/interference.py" all
            ;;
        series15|series16|reverse15|reverse16)
            PYTHONPATH="$t/release18/prestudy/utils:$t/release16:$t/v0.1.1-dev6" python3 -u "$HERE/response.py" "${step%??}" "${step: -2}"
            ;;
        grid15|grid16)
            app="APP${step: -2}";core="CORE${step: -2}"
            APP="${!app}" CORE="${!core}" SCRATCH="$w/$step" bash "$t/v0.1.1-dev2/motion/replay.sh" travel
            ;;
        hold-changes)
            PYTHONPATH="$t/release18/prestudy/utils:$t/release16:$t/v0.1.1-dev6" python3 -u "$HERE/hold_changes.py";;
        continuous) python3 -u "$HERE/continuous_changes.py";;
        offgrid) python3 -u "$HERE/offgrid.py";;
        bank) python3 -u "$HERE/bank.py"; python3 -u "$HERE/inspect_bank.py" save; python3 "$HERE/acquisition.py"; python3 "$HERE/direction_changes.py";;
        progress) python3 "$HERE/inspect_bank.py";;
        inspect) python3 "$HERE/inspect_bank.py" save; python3 "$HERE/acquisition.py"; python3 "$HERE/direction_changes.py";;
        tails|range|levels|controls)
            mkdir -p "$w/bank/native"
            cp -u "$CORE16" "$w/bank/native/core.a"
            cp -u "$(dirname "$CORE16")"/{jobs,play,build.json} "$w/bank/native/"
            if [[ "$step" == levels || "$step" == range ]]; then
                python3 -u "$HERE/resume_aux.py" "$step"
            else
                APP="$APP16" SCRATCH="$w/bank" bash "$t/v0.1.1-dev2/bank/run.sh" "$step"
            fi
            ;;
        *) echo "Unknown stage $step" >&2; exit 1;;
    esac
done
