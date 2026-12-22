#!/usr/bin/env bash
# Use a fresh external scratch folder. Generated audio never enters either package.
set -euo pipefail
: "${SCRATCH:?Fresh absolute work path}" "${FINAL_APP:?Directory of the dev4 project}"
here="$(cd "$(dirname "$0")" && pwd)"
dev="$(cd "$here/../.." && pwd)"
g="$dev/tests/v0.1.1-dev2"
j="$dev/tests/v0.1.1-dev3"
archive="$dev/validation/v0.1.1-dev3"
mkdir -p "$SCRATCH"
w="$(realpath "$SCRATCH")"
export FINAL_APP="$(realpath "$FINAL_APP")" FINAL_CORE="$w/native/core.a"
export APP="$FINAL_APP" CORE="$FINAL_CORE" JOBS="${JOBS:-2}"
export BASE_RUN="${BASE_RUN:-$w/prior}" BASE_CORE="${BASE_CORE:-$w/prior/native/core.a}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$dev/tests/release18/prestudy/utils:$dev/tests/release16"
out="$w/verified"
mkdir -p "$out"/{build,curves,guards,motion,settle}
c="$out/curves"
function build_host() {
    local project="$1" destination="$2" expected="$3"
    python3 "$dev/tests/range/native.py" --app-root "$project" --out "$destination"
    (cd "$destination" && sha256sum --check "$expected")
}
function build_probe(){
    g++ -std=c++17 -Wall -Wextra -Werror -O3 -I"$FINAL_APP/app/src/main/cpp" \
        "$g/continuity/driver.cpp" "$FINAL_CORE" -pthread -o "$w/continuity"
}
if [ "$#" -eq 0 ]; then set -- build host; fi
for stage in "$@"; do
    case "$stage" in
        build)
            python3 "$here/check_app.py" "$FINAL_APP" "$out/build/dev4.sha256"
            cmp "$out/build/dev4.sha256" "$dev/validation/v0.1.1-dev4/build/dev4.sha256"
            build_host "$FINAL_APP" "$w/native" "$dev/validation/v0.1.1-dev4/build/native.sha256"
            ;;
        prior)
            (cd "${BASE_APP:?Unchanged dev3 Android project}" && sha256sum -c --quiet "$archive/build/dev3.sha256")
            build_host "$BASE_APP" "$BASE_RUN/native" "$archive/build/native.sha256"
            ;;
        host)
            bash "$g/replay.sh" host
            SCRATCH="$w/san" bash "$g/sanitize.sh"
            ;;
        sweep)
            build_probe
            python3 "$j/curves/slow.py" "$c/slow" dev4 "$w/continuity"
            python3 "$here/confirm.py" "$c" "$w/continuity"
            python3 "$here/early.py" "$c"
            python3 "$here/exit_compare.py" "$c"
            python3 "$j/curves/sweep.py" --app "$FINAL_APP" --core "$FINAL_CORE" --out "$c" --label dev4 --jobs "$JOBS"
            python3 "$here/sweep_score.py" "$c"
            python3 "$here/boundaries.py" "$c"
            ;;
        additional)
            python3 "$here/step.py" "$c"
            python3 "$here/next_turn.py" "$c"
            python3 "$here/cut.py" --base_app "$BASE_APP" --base_core "$BASE_CORE" --app "$APP" --core "$CORE" --jobs "$JOBS" --out "$c"
            for label in stress blind; do
                python3 "$here/stress.py" "$BASE_APP" "$BASE_CORE" "$c/${label}3.csv" "$label"
                python3 "$here/stress.py" "$FINAL_APP" "$FINAL_CORE" "$c/${label}4.csv" "$label"
            done
            python3 "$here/stress_score.py" "$c"
            ;;
        guards)
            APP="$BASE_APP" CORE="$BASE_CORE" SCRATCH="$BASE_RUN" bash "$g/replay.sh" beats continuity reversals short
            bash "$g/replay.sh" beats continuity reversals
            python3 "$dev/tests/motion9/recorded/run.py" --corpus "$AUDIO" --play "$w/native/play" --out "$w/results/short"
            python3 "$dev/tests/motion9/recorded/response.py" "$w/results/short"
            python3 "$here/guards.py" "$w" "$out/guards" beats short continuity reversals
            python3 "$here/reversal_delta.py" "$w" "$out/guards/reversals"
            cmp "$BASE_RUN/results/beats/manifest.csv" "$dev/validation/v0.1.1-dev2/beats/manifest.csv"
            python3 "$j/rings.py" "$APP" "$w/results/beats" "$out/guards"
            python3 "$here/earlier.py" "$out/guards"
            ;;
        observe)
            python3 "$here/observe.py" "$c" "$w/results/continuity"
            ;;
        motion)
            APP="$BASE_APP" CORE="$BASE_CORE" SCRATCH="$BASE_RUN/motion" bash "$g/motion/replay.sh" long travel field controls score
            SCRATCH="$w/motion" bash "$g/motion/replay.sh" long travel field controls score
            python3 "$here/motion.py" --base "$BASE_RUN/motion" --work "$w/motion" --out "$out/motion" --core "$CORE"
            python3 "$here/settle/stability.py" --base "$BASE_RUN/motion" --candidate "$w/motion" --audio "$AUDIO" --out "$out/settle"
            python3 "$here/settle/filter.py" --base "$BASE_RUN/motion" --app "$BASE_APP" --core "$BASE_CORE" --audio "$AUDIO" --out "$out/settle"
            python3 "$here/viewer.py" "$out" "$BASE_RUN/motion" "$w/motion"
            node "$here/check_viewer.cjs" "$out/index.html"
            ;;
        bass)
            python3 "$here/settle/bass.py" --app "$BASE_APP" --core "$BASE_CORE" --blind --out "$w/low3.csv"
            python3 "$here/settle/bass.py" --app "$APP" --core "$CORE" --blind --out "$w/low4.csv"
            python3 "$here/settle/bass.py" --base "$w/low3.csv" --candidate "$w/low4.csv" --out "$out/settle/bass.csv"
            ;;
        rings)
            python3 "$here/affected_rings.py" "$archive" "$out/guards"
            ;;
        timing)
            python3 "$here/benchmark.py" "$out/build"
            ;;
        *) echo "Unknown stage $stage" >&2; exit 2 ;;
    esac
done
