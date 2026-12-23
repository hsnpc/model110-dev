#!/usr/bin/env bash
# Run on Linux with GCC 14.2.0 and the archived reference catalogs.
set -euo pipefail
: "${APP6:?dev6 Android path}" "${APP8:?dev8 Android path}" "${APP9:?dev9 Android path}"
: "${SCRATCH:?absolute scratch path}" "${AUDIO:?expanded recording bank}"
here="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$here/../../.." && pwd)"
prev="$d/tests/v0.1.1-dev7/safety"
v="$d/validation/v0.1.1-dev8/safety"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$d/tests/release18/prestudy/utils:$d/tests/release16"
export JOBS="${JOBS:-2}"
w="$SCRATCH"
out="${OUT:-$w/report}"
export BASE_APP="$APP8" BASE_RUN="$w/dev8"
mkdir -p "$w" "$out"/{focus,gaps}
primary=(beats expanded reversals limit short)
supplement=(continuity valley drift cancel stress blind confirm neighbor step extended sweep slow)
function arm() {
  local i="$1" build_app="APP$1" lib="NATIVE$1"
  shift
  export APP="${!build_app}" NATIVE="${!lib:-}"
  for panel; do
    echo "$(date +%T) dev$i $panel"
    case "$panel" in
      focus)
        python3 "$here/probe.py" "$APP" "$w/dev$i/native/core.a" "dev$i" "$AUDIO" "$w/focus" "$out/focus"
        ;;
      gaps)
        python3 "$here/gaps.py" "$APP" "$w/dev$i/native/core.a" "dev$i" "$AUDIO" "$w/gaps" "$out/gaps"
        ;;
      boundary)
        python3 "$here/boundary.py" --audio "$AUDIO" --player "$w/dev$i/native/continuity" \
          --baseline "$w/dev8/native/continuity" --work "$w/boundary" --build "dev$i"
        ;;
      *)
        SCRATCH="$w/dev$i" bash "$prev/arm.sh" "$panel"
        ;;
    esac
  done
}
if [[ $# -eq 0 ]]; then set -- baseline extra8 check8 candidate score extra9 extras; fi
for step; do
  case "$step" in
    baseline)
      arm 6 build focus
      arm 8 build focus gaps boundary "${primary[@]}"
      ;;
    extra8) arm 8 "${supplement[@]}";;
    extra9) arm 9 "${supplement[@]}";;
    restore)
      # A copy of the dev8 scratch capture can be reused. Validate it before comparison.
      cp "$v/focus"/dev[68]-{dry,turns,groups}.csv "$out/focus/"
      cp "$v/gaps"/dev8-*.csv "$v/gaps"/plans.csv "$out/gaps/"
      ;;
    check8)
      python3 "$here/original.py" "$w" "$out" dev8
      python3 "$here/evaluate.py" "$w/boundary" "$w/score8/boundary" dev8
      python3 "$here/offsets.py" "$APP8" "$AUDIO" "$w" "$out/boundary"
      python3 "$d/tests/v0.1.1-dev1/beats/verify.py" "$w/dev8/results/beats"
      python3 "$here/pairs.py" "$w" "$w/score8" baseline "${primary[@]}"
      if [[ -e "$w/dev8/slow/panel.csv" ]]; then
        python3 "$here/pairs.py" "$w" "$w/score8" baseline "${supplement[@]}"
      fi
      ;;
    candidate) arm 9 build boundary focus gaps "${primary[@]}";;
    score)
      python3 "$here/original.py" "$w" "$out" dev9
      python3 "$d/tests/v0.1.1-dev1/beats/verify.py" "$w/dev9/results/beats"
      python3 "$here/evaluate.py" "$w/boundary" "$out/boundary" dev8 dev9
      python3 "$here/sensitivity.py" "$out/boundary" "$w/boundary"
      python3 "$here/response.py" "$w" "$out/short"
      python3 "$here/pairs.py" "$w" "$out" "${primary[@]}"
      ;;
    extras) python3 "$here/pairs.py" "$w" "$out" "${supplement[@]}";;
    *) arm 9 "$step";;
  esac
done
