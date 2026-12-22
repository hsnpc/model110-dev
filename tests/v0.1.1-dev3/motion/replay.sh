#!/usr/bin/env bash
# Complete host captures, separate baseline and candidate workspaces.
set -euo pipefail
: "${AUDIO:?Expanded RealAudio folder}" "${SCRATCH:?New work directory}"
here="$(cd "$(dirname "$0")" && pwd)"
dev="$(cd "$here/../../.." && pwd)"
old="$dev/tests/v0.1.1-dev2/motion"
export DEV="$dev" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$dev/tests/release18/prestudy/utils:$dev/tests/release16"
export JOBS="${JOBS:-2}"
mkdir -p "$SCRATCH"
work="$(realpath "$SCRATCH")"
out="$work/paired"
mkdir -p "$out"
if [[ $# == 0 ]]; then
    set -- dev2 dev2-observer dev3 dev3-observer compare
fi
for stage; do
  tag="${stage%%-*}"
  case "$tag" in
    dev2) export APP="${BASE_APP:?}" CORE="${BASE_CORE:?}" ;;
    dev3) export APP="${FINAL_APP:?}" CORE="${FINAL_CORE:?}" ;;
  esac
  case "$stage" in
    dev2|dev3)
      SCRATCH="$work/$tag" bash "$old/replay.sh"
      python3 "$old/handoffs.py" --work "$work/$tag" --audio "$AUDIO" \
        --dev1-app "${DEV1_APP:?}" --dev1-core "${DEV1_CORE:?}" --out "$work/$tag/reports"
      ;;
    dev2-observer|dev3-observer)
      python3 "$here/observer.py" --app "$APP" --core "$CORE" --work "$work/$tag" \
        --audio "$AUDIO" --tag "$tag"
      ;;
    compare)
      python3 "$here/compare.py" --base "$work/dev2" --work "$work/dev3" --core "${FINAL_CORE:?}" --out "$out"
      python3 "$here/stops.py" --root "$work" --audio "$AUDIO" --out "$out"
      python3 "$here/piano.py" --root "$work" --out "$out"
      python3 "$here/chromaharp.py" --root "$work" --pcm "${FIELD_PCM:?}" --out "$out"
      ;;
    *) echo "Unknown stage $stage" >&2; exit 2 ;;
  esac
done
