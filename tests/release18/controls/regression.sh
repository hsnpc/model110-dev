#!/usr/bin/env bash
# Reuse the historical portable drivers and output columns for paired v017-v018 checks.
set -euo pipefail
: "${APP:?}" "${AUDIO:?}" "${BIN:?}" "${WORK:?}" "${OUT:?}"
HERE="$(cd "$(dirname "$0")" && pwd)"
export PYTHONPATH="$HERE/../../release16" PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p "$WORK/logs" "$OUT"
run_stage(){
    local stage="$1"
    local args=("$HERE/panels.py" "$stage" --app "$APP" --build "$BIN" --audio "$AUDIO" --work "$WORK" --out "$OUT")
    printf 'Starting %s at %s\n' "$stage" "$(date -u +%T)"
    if python3 "${args[@]}" > "$WORK/logs/$stage.log" 2>&1; then
        printf 'Finished %s at %s\n' "$stage" "$(date -u +%T)"
    else
        tail -18 "$WORK/logs/$stage.log"
        return 1
    fi
}
if [[ $# -gt 0 ]];then
    for stage in "$@";do run_stage "$stage";done
    exit
fi
if [[ ! -e "$WORK/cache/manifest.json" ]];then run_stage render_probes;fi
for stage in daily live beat-holdout shapes sweep duets synthetic overlap dynamics recorded rates field fourth retention bounds acoustic fades probes neighborhood ambient timing gemini; do
    run_stage "$stage"
done
python3 "$HERE/compare.py" --root "$OUT" --write
python3 "$HERE/compare.py" --root "$OUT"
