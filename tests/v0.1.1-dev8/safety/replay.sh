#!/usr/bin/env bash
# Reuse the original panel generators. Keep output outside both source trees.
set -euo pipefail
: "${APP6:?dev6 source}" "${APP7:?dev7 source}" "${APP8:?dev8 source}"
: "${AUDIO:?Expanded audio bank}" "${SCRATCH:?Scratch directory}"
here="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$here/../../.." && pwd)"
old="$d/tests/v0.1.1-dev7/safety"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$d/tests/release18/prestudy/utils:$d/tests/release16"
export JOBS="${JOBS:-2}"
w="$SCRATCH"
out="${OUT:-$w/report}"
mkdir -p "$w" "$out"
export BASE_RUN="$w/dev7" BASE_APP="$APP7"
if [[ $# -eq 0 ]]; then set -- baseline candidate score; fi
primary=(beats expanded reversals limit short)
other=(continuity valley drift cancel stress blind confirm neighbor step extended sweep slow)
for stage; do
  case "$stage" in
    baseline|candidate)
      if [[ "$stage" == baseline ]]; then setnames='6 7'; else setnames=8; fi
      for i in $setnames; do
        source_var="APP$i"
        core_var="NATIVE$i"
        export APP="${!source_var}"
        export NATIVE="${!core_var:-}"
        run="$w/dev$i"
        SCRATCH="$run" bash "$old/arm.sh" build
        python3 "$here/probe.py" "$APP" "$run/native/core.a" "dev$i" "$AUDIO" "$w/focus" "$out/focus"
        if [[ "$i" != 6 ]]; then
          python3 "$here/gaps.py" "$APP" "$run/native/core.a" "dev$i" "$AUDIO" "$w/gaps" "$out/gaps"
          SCRATCH="$run" bash "$old/arm.sh" "${primary[@]}"
        fi
      done
      ;;
    extra7|extra8)
      # Optional checks. Existing cancellation and mixture controls need only dev7 as comparator.
      i="${stage:5:1}"
      source_var="APP$i"
      APP="${!source_var}" SCRATCH="$w/dev$i" bash "$old/arm.sh" "${other[@]}"
      ;;
    score)
      python3 "$here/pairs.py" "$w" "$out" beats expanded reversals limit short
      ;;
    extras)
      python3 "$here/pairs.py" "$w" "$out" "${other[@]}"
      ;;
    *) echo "Unknown stage $stage"; exit 1;;
  esac
done
