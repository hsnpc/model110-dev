#!/usr/bin/env bash
# Called from the main validation script with inherited Python paths.
set -euo pipefail
: "${SCRATCH:?}" "${CORE15:?}" "${CORE16:?}" "${APP15:?}" "${APP16:?}" "${AUDIO:?}"
here=$(cd "$(dirname "$0")" && pwd)
out="${1:-$SCRATCH/confirmation}"
cache="$SCRATCH/control-cache"
for version in 15 16; do
    python3 "$here/replay.py" "$version" "$out" "$cache"
done
python3 "$here/compare.py" "$out"
python3 "$here/horizons.py" "$out"
python3 "$here/verify_changes.py" "$out"
