#!/usr/bin/env bash
# Run on Linux with GCC 14.2.0 and the archived reference catalogs.
set -euo pipefail
: "${APP6:?dev6 Android path}" "${APP9:?dev9 Android path}" "${APP10:?dev10 Android path}"
: "${SCRATCH:?absolute scratch path}" "${AUDIO:?expanded recording bank}"
here="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$here/../../.." && pwd)"
prev="$d/tests/v0.1.1-dev7/safety"
v="$d/validation/v0.1.1-dev9/safety"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$d/tests/release18/prestudy/utils:$d/tests/release16"
export JOBS="${JOBS:-2}"
w="$SCRATCH"
out="${OUT:-$w/report}"
export BASE_APP="$APP9" BASE_RUN="$w/dev9"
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
      trough|deep)
        python3 "$here/$panel.py" "$w/dev$i/native/continuity" "$w/$panel/dev$i"
        ;;
      focus)
        python3 "$here/probe.py" "$APP" "$w/dev$i/native/core.a" "dev$i" "$AUDIO" "$w/focus" "$out/focus"
        ;;
      gaps)
        python3 "$here/gaps.py" "$APP" "$w/dev$i/native/core.a" "dev$i" "$AUDIO" "$w/gaps" "$out/gaps"
        ;;
      boundary)
        python3 "$here/boundary.py" --audio "$AUDIO" --player "$w/dev$i/native/continuity" \
          --baseline "$w/dev9/native/continuity" --work "$w/boundary" --build "dev$i"
        ;;
      *)
        SCRATCH="$w/dev$i" bash "$prev/arm.sh" "$panel"
        ;;
    esac
  done
}
if [[ $# -eq 0 ]]; then set -- baseline extra9 check9 candidate score extra10 extras; fi
for step; do
  case "$step" in
    baseline)
      arm 6 build focus
      arm 9 build focus gaps boundary trough deep "${primary[@]}"
      ;;
    extra9) arm 9 "${supplement[@]}";;
    extra10) arm 10 "${supplement[@]}";;
    restore)
      # A copy of the dev9 scratch capture can be reused. Validate it before comparison.
      cp "$v/focus"/dev[69]-{dry,turns,groups}.csv "$out/focus/"
      cp "$v/gaps"/dev9-*.csv "$v/gaps"/plans.csv "$out/gaps/"
      ;;
    check9)
      python3 "$here/trough_scores.py" "$w/trough" "$out/trough" dev9
      python3 "$here/trough_scores.py" "$w/deep" "$out/deep" dev9
      python3 "$here/original.py" "$w" "$out" dev9
      python3 "$here/evaluate.py" "$w/boundary" "$w/score9/boundary" dev9
      python3 "$here/offsets.py" "$APP9" "$AUDIO" "$w" "$out/boundary"
      python3 "$d/tests/v0.1.1-dev1/beats/verify.py" "$w/dev9/results/beats"
      python3 "$here/pairs.py" "$w" "$w/score9" baseline "${primary[@]}"
      if [[ -e "$w/dev9/slow/panel.csv" ]]; then
        python3 "$here/pairs.py" "$w" "$w/score9" baseline "${supplement[@]}"
      fi
      ;;
    candidate) arm 10 build trough deep boundary focus gaps "${primary[@]}";;
    score)
      python3 "$here/trough_scores.py" "$w/trough" "$out/trough" dev9 dev10
      python3 "$here/trough_scores.py" "$w/deep" "$out/deep" dev9 dev10
      python3 "$here/ring_changes.py" "$w" "$out"
      python3 "$here/original.py" "$w" "$out" dev10
      python3 "$d/tests/v0.1.1-dev1/beats/verify.py" "$w/dev10/results/beats"
      python3 "$here/evaluate.py" "$w/boundary" "$out/boundary" dev9 dev10
      python3 "$here/sensitivity.py" "$out/boundary" "$w/boundary"
      python3 "$here/response.py" "$w" "$out/short"
      python3 "$here/changed_observations.py" "$w" "$out"
      python3 "$here/pairs.py" "$w" "$out" "${primary[@]}"
      ;;
    extras) python3 "$here/pairs.py" "$w" "$out" "${supplement[@]}";;
    *) arm 10 "$step";;
  esac
done
