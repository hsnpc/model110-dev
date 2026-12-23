#!/usr/bin/env bash
# Run with a fresh scratch folder or resume individual panels from that folder.
set -euo pipefail
: "${APP6:?dev6 Android}" "${APP9:?dev9 Android}" "${APP10:?dev10 Android}" "${APP11:?dev11 Android}"
: "${AUDIO:?expanded recording bank}" "${SCRATCH:?absolute work folder}"
here="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$here/../../.." && pwd)"
prior="$d/tests/v0.1.1-dev11/safety"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 JOBS="${JOBS:-2}"
export PYTHONPATH="$d/tests/release18/prestudy/utils:$d/tests/release16"
export PREV11="${PREV11:-$SCRATCH/reference}" OUT="${OUT:-$SCRATCH/report}" NATIVE12="${NATIVE12:-$SCRATCH/native}"
w="$SCRATCH"
old="$PREV11"
out="$OUT"
mkdir -p "$w/logs" "$out"
p10="$old/base/dev10/native/core.a"
p11="$old/final/dev10/native/core.a"
final="$w/final/dev10/native"
p12="$final/core.a"
arms=(dev10 dev11 dev12)
function native_panel() {
    # Reuse the former dev11 slot, checking the exact library copied into it.
    APP11="${APP12:?dev12 Android}" NATIVE11="$NATIVE12" bash "$prior/replay.sh" final "$1"
    cmp "$p12" "$NATIVE12/core.a"
}
function baseline() {
    if [[ ! -e "$p11" ]]; then
        SCRATCH="$old" OUT="$old/report" bash "$prior/all.sh"
    fi
    ln -snf "$old/base" "$w/base"
    python3 "$here/legacy.py" "$old" "$w" "$out/baseline" base
    for section in recorded late; do
        mkdir -p "$w/$section"
        cp "$old/$section"/dev1[01].{csv,npz} "$w/$section/"
        if [[ "$section" == recorded ]]; then cp "$old/recorded/plan.csv" "$w/recorded/"; fi
        python3 "$prior/${section}_score.py" "$w/$section" "$w/check/$section" dev10 dev11
        for tag in dev10 dev11; do
            cmp "$w/check/$section/$tag.csv" "$d/validation/v0.1.1-dev11/safety/$section/$tag.csv"
        done
    done
    for i in 10 11; do
        app="APP$i"
        lib="p$i"
        python3 "$here/unisons.py" "$out/unisons/dev$i.csv" "${!app}" "${!lib}"
        python3 "$here/turns.py" "$out/turns" "dev$i" "${!app}" "${!lib}"
    done
    python3 "$here/unison_summary.py" "$out/unisons" dev10 dev11
    python3 "$here/turn_summary.py" "$out/turns" dev10 dev11
    python3 "$here/containment.py" "$out/turns" dev10 dev11
}
function run_panel() {
    local stage="$1"
    case "$stage" in
        baseline) baseline;;
        build)
            if [[ ! -f "$NATIVE12/core.a" ]]; then
                python3 "$d/tests/range/native.py" --app-root "$APP12" --out "$NATIVE12"
            fi
            native_panel build
            ;;
        late)
            python3 "$prior/late.py" "$AUDIO" "$w/late" dev12 "$APP12" "$p12"
            python3 "$prior/late_score.py" "$w/late" "$out/late" "${arms[@]}"
            ;;
        recorded)
            python3 "$prior/recorded.py" "$AUDIO" "$final/continuity" "$w/recorded/dev12"
            python3 "$prior/recorded_score.py" "$w/recorded" "$out/recorded" "${arms[@]}"
            ;;
        stationary)
            python3 "$here/stationary.py" "$out/stationary" "$APP10" "$p10" "$APP11" "$p11" "$APP12" "$p12"
            python3 "$here/micro.py" "$out/stationary" "${arms[@]}"
            ;;
        unisons)
            python3 "$here/unisons.py" "$out/unisons/dev12.csv" "$APP12" "$p12"
            python3 "$here/unison_summary.py" "$out/unisons" "${arms[@]}"
            ;;
        turns)
            python3 "$here/turns.py" "$out/turns" dev12 "$APP12" "$p12"
            python3 "$here/turn_summary.py" "$out/turns" "${arms[@]}"
            python3 "$here/containment.py" "$out/turns" "${arms[@]}"
            ;;
        panels)
            printf '%s\n' reversals turns stationary late expanded beats limit trough sweep stress blind unisons recorded \
                step continuity cancel confirm short boundary deep focus gaps extended valley neighbor drift slow | \
                JOBS=1 xargs -n1 -P "$JOBS" bash "$here/replay.sh" logged
            ;;
        score)
            cmp "$p12" "$NATIVE12/core.a"
            python3 "$d/tests/v0.1.1-dev1/beats/verify.py" "$w/final/dev10/results/beats"
            python3 "$here/legacy.py" "$old" "$w" "$out" final
            python3 "$here/verify.py" "$out"
            ;;
        *) native_panel "$stage";;
    esac
}
if [[ ${1:-} == logged ]]; then
    echo "$(date +%T) start $2"
    run_panel "$2" > "$w/logs/$2.txt" 2>&1
    echo "$(date +%T) end $2"
else
    if [[ $# -eq 0 ]]; then set -- baseline build panels score; fi
    for stage; do run_panel "$stage"; done
fi
