#!/usr/bin/env bash
# Use separate scratch and output folders to keep all reference scores immutable.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
old="$root/tests/v0.1.1-dev14/safety"
prev="$root/tests/v0.1.1-dev12/safety"
last="$root/tests/v0.1.1-dev13/safety"
real="$root/tests/v0.1.1-dev11/safety"
probes="$root/tests/v0.1.1-dev10/safety"
beats="$root/tests/v0.1.1-dev1/beats"
export PYTHONPATH="$old:$last:$prev:$root/tests/release18/prestudy/utils:$root/tests/release16"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 JOBS="${JOBS:-2}"
w="${SCRATCH:?absolute scratch directory}"
out="${OUT:-$w/report}"
mkdir -p "$out" "$w"
python3 "$here/checksum.py" "$out"
arms=(dev13 dev14 dev15)
function replay_version() {
    local app_var="APP$1" core_var="CORE$1" arm="dev$1"
    local app="${!app_var}" core="${!core_var}" dst="$w/dev$1"
    shift
    mkdir -p "$dst"
    for panel; do
        echo "$(date +%T) $arm $panel"
        case "$panel" in
            build)
                cp "$core" "$dst/core.a"
                g++ -std=c++17 -O3 -I"$app/app/src/main/cpp" "$root/tests/v0.1.1-dev2/continuity/driver.cpp" "$dst/core.a" -pthread -o "$dst/continuity"
                ;;
            reversal) python3 "$here/reversal.py" "$out/$panel" "$arm" "$app" "$core";;
            modulation) python3 "$old/modulation.py" "$out/$panel" "$arm" "$app" "$core";;
            fixed|mirror|held) python3 "$last/$panel.py" "$out/$panel" "$arm" "$app" "$core";;
            beats)
                python3 "$beats/render.py" --app "$app" --core "$core" --jobs "$JOBS" --out "$dst/beats"
                python3 "$beats/score.py" "$dst/beats"
                python3 "$beats/verify.py" "$dst/beats"
                ;;
            unisons) python3 "$prev/unisons.py" "$out/unisons/$arm.csv" "$app" "$core";;
            recorded)
                if [[ ! -s "$w/recorded/plan.csv" ]]; then
                    python3 "$real/recorded.py" "$AUDIO" "$dst/continuity" "$w/recorded/plan" --plan
                fi
                python3 "$real/recorded.py" "$AUDIO" "$dst/continuity" "$w/recorded/$arm"
                ;;
            late) python3 "$real/late.py" "$AUDIO" "$w/late" "$arm" "$app" "$core";;
            trough|deep) python3 "$probes/$panel.py" "$dst/continuity" "$w/$panel/$arm";;
            vibrato) python3 "$here/vibrato.py" "$out/vibrato" "$w" "$arm" "$app" "$core";;
            expanded) python3 "$root/tests/v0.1.1-dev6/scenes.py" --app "$app" --core "$core" --jobs "$JOBS" --out "$dst/expanded.csv";;
            *) echo "Unknown panel $panel" >&2; exit 1;;
        esac
        cmp "$core" "$dst/core.a"
    done
}
function compare() {
    local panel
    for panel;do
        echo "$(date +%T) scoring $panel"
        case "$panel" in
            vibrato) python3 "$here/vibrato.py" score "$out/vibrato" "${arms[@]}";;
            held|mirror)
                python3 "$here/mirror_score.py" "$out/$panel" "${arms[@]}"
                python3 "$last/displacement.py" "$out/$panel" "${arms[@]}"
                python3 "$last/direction.py" "$out/$panel" "${arms[@]}"
                python3 "$old/movement.py" "$out/$panel" "${arms[@]}";;
            fixed|reversal) python3 "$here/${panel}_score.py" "$out/$panel" "${arms[@]}";;
            modulation) python3 "$old/modulation_score.py" "$out/$panel" "${arms[@]}";;
            beats)
                python3 "$here/history.py" "$w" "$out/beats" "${arms[@]}"
                python3 "$old/compare.py" "$w" "$out/beats" "${arms[@]}"
                python3 "$old/direction_audit.py" "$w" "$out/beats" "${arms[@]}";;
            unisons)
                python3 "$here/unisons_score.py" "$out/unisons" "${arms[@]}"
                if [[ ${#arms[@]} -eq 3 ]]; then
                    python3 "$here/unison_deltas.py" --app14 "$APP14" --core14 "$CORE14" --app15 "$APP15" --core15 "$CORE15" --report "$out"
                fi
                python3 "$here/extra.py" "$w" "$out" "$panel" "${arms[@]}";;
            recorded|late)
                python3 "$real/${panel}_score.py" "$w/$panel" "$out/$panel" "${arms[@]}"
                python3 "$here/extra.py" "$w" "$out" "$panel" "${arms[@]}";;
            *) python3 "$here/extra.py" "$w" "$out" "$panel" "${arms[@]}";;
        esac
        if [[ "$panel" =~ ^(deep|trough|recorded)$ ]]; then
            python3 "$old/microsteps.py" "$panel" "$w/$panel" "$out/$panel" "${arms[@]}"
        fi
    done
}
panels=(reversal unisons mirror fixed held modulation expanded vibrato beats deep trough recorded late)
if [[ $# -eq 0 ]];then set -- baseline candidate;fi
# Stage order is intentional. All baseline captures precede the candidate.
for item;do
    case "$item" in
        refresh) for v in 13 14;do replay_version "$v" reversal vibrato;done;;
        cached) arms=(dev13 dev14); compare "${panels[@]}"; python3 "$here/inventory.py" "$w" "$out" "${arms[@]}"; arms=(dev13 dev14 dev15);;
        baseline)
            for v in 13 14;do replay_version "$v" build "${panels[@]}";done
            arms=(dev13 dev14)
            compare "${panels[@]}"
            python3 "$here/inventory.py" "$w" "$out" "${arms[@]}"
            arms=(dev13 dev14 dev15)
            ;;
        candidate) for p in build "${panels[@]}"; do
            replay_version 15 "$p"
            if [[ "$p" != build ]];then compare "$p";fi
            done
            python3 "$here/inventory.py" "$w" "$out" "${arms[@]}"
            python3 "$here/check.py" "$out";;
        build) replay_version 15 "$item";;
        score) compare "${panels[@]}"; python3 "$here/inventory.py" "$w" "$out" "${arms[@]}";;
        *) replay_version 15 "$item"; compare "$item";;
    esac
done
