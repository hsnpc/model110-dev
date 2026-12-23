#!/usr/bin/env bash
# Each run gets a private directory. Reuse the historical panel generators.
set -euo pipefail
: "${APP:?Android source}" "${AUDIO:?Expanded audio bank}" "${SCRATCH:?work directory}"
s="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$s/../../.." && pwd)"
export DEV="$d" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$d/tests/release18/prestudy/utils:$d/tests/release16"
cd "$d"
export JOBS="${JOBS:-2}"
g="$d/tests/v0.1.1-dev2"
f="$d/tests/v0.1.1-dev5"
t="$d/tests/v0.1.1-dev6"
h="$d/tests/v0.1.1-dev4"
o="$SCRATCH"
export CORE="$o/native/core.a"
mkdir -p "$o"/{results,curves}
if ! (( $# )); then set -- build beats expanded reversals continuity short confirm stress blind limit; fi
for stage; do
  echo "$(date +%T) $stage"
  case "$stage" in
    build)
      if [[ -n "${NATIVE:-}" ]]; then
          mkdir -p "$o/native"
          cp "$NATIVE/core.a" "$o/native/"
          g++ -std=c++17 -O3 -Wall -Wextra -Werror -I"$APP/app/src/main/cpp" "$d/tests/real/play.cpp" "$CORE" -pthread -o "$o/native/play"
      else
          python3 tests/range/native.py --app-root "$APP" --out "$o/native"
      fi
      g++ -std=c++17 -O3 -I"$APP/app/src/main/cpp" "$g/continuity/driver.cpp" "$CORE" -pthread -o "$o/native/continuity"
      (cd "$o/native" && sha256sum core.a play continuity) > "$o/native.sha256"
      ;;
    beats|short)
      BASE_APP="$APP" FINAL_APP="$APP" BASE_RUN="$o" WORK_RUN="$o" REPORT="$o/legacy" bash "$f/safety/replay.sh" "$stage"
      ;;
    expanded) python3 "$t/scenes.py" --app "$APP" --core "$CORE" --jobs "$JOBS" --out "$o/expanded.csv";;
    reversals|continuity) bash "$g/replay.sh" "$stage";;
    confirm) python3 "$t/curves/confirm.py" "$o/curves" "$o/native/continuity" "$o/confirm.npz";;
    stress|blind) python3 "$h/stress.py" "$APP" "$CORE" "$o/curves/$stage.csv" "$stage";;
    limit) python3 "$f/curves/limit.py" "$o/native/continuity" "$o/curves/limit.csv";;
    valley|drift) python3 "$f/safety/$stage.py" "$APP" "$CORE" "$o/$stage.csv";;
    sweep) python3 "$d/tests/v0.1.1-dev3/curves/sweep.py" --app "$APP" --core "$CORE" --out "$o/curves" --label dev7 --jobs "$JOBS";;
    slow) python3 "$d/tests/v0.1.1-dev3/curves/slow.py" "$o/slow" dev7 "$o/native/continuity";;
    cancel) python3 "$s/cancel.py" "$BASE_RUN/native/continuity" "$o/native/continuity" "$o/cancel.csv";;
    neighbor) python3 "$t/safety/neighbor.py" "$BASE_APP" "$BASE_RUN/native/core.a" "$APP" "$CORE" "$o";;
    extended)
      FINAL_CORE="$CORE" FINAL_APP="$APP" python3 "$t/curves/long_note.py" "$o" "$BASE_RUN/native/continuity" "$o/native/continuity"
      ;;
    step)
      BASE_CORE="$BASE_RUN/native/core.a" FINAL_CORE="$CORE" FINAL_APP="$APP" python3 "$t/step.py" "$o"
      ;;
    *) exit 1;;
  esac
done
echo "$(date +%T) done"
