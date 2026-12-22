#!/bin/bash
# One build at a time. Keep generated PCM and full-resolution captures outside the Dev archive.
set -euo pipefail
: "${APP:?Unpacked Android source}" "${CORE:?Native core.a}" "${AUDIO:?Expanded real-audio bank}"
: "${SCRATCH:?Empty scratch folder}" "${OUT:?Results for this build}"
HERE="$(cd "$(dirname "$0")" && pwd)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$HERE/../prestudy/utils${PYTHONPATH:+:$PYTHONPATH}"
workers="${WORKERS:-2}"
mkdir -p "$SCRATCH" "$OUT"
common=(--app "$APP" --core "$CORE" --out "$OUT" --workers "$workers")
score=(--scratch "$SCRATCH" --out "$OUT")
verify=()
if [ -z "${BASELINE:-}" ];then
    verify+=(--verify)
else
    score+=(--baseline "$BASELINE")
fi
python3 "$HERE/legacy.py" "${common[@]}" --audio "$AUDIO" "${verify[@]}"
python3 "$HERE/boundary.py" "${common[@]}"
python3 "$HERE/panel.py" "${common[@]}" --audio "$AUDIO" --scratch "$SCRATCH"
python3 "$HERE/settle.py" "${score[@]}"
python3 "$HERE/paired.py" --scratch "$SCRATCH" --out "$OUT"
if [ -n "${BASELINE:-}" ]; then
    python3 "$HERE/audit.py" --baseline "$BASELINE" --candidate "$OUT"
    python3 "$HERE/changes.py" --baseline "$BASELINE" --candidate "$OUT"
elif [ -n "${TRACE_PROBE:-}" ]; then
    python3 "$HERE/observe.py" --probe "$TRACE_PROBE" --out "$OUT" --audio "$AUDIO" --scratch "$SCRATCH"
    python3 "$HERE/audit.py" --baseline "$OUT"
fi
