#!/usr/bin/env bash
# Reproduce paired guard panels from two complete portable builds.
set -euo pipefail
: "${BASE_APP:?dev4 Android folder}" "${FINAL_APP:?dev5 Android folder}"
: "${BASE_RUN:?dev4 work directory}" "${WORK_RUN:?dev5 work directory}" "${REPORT:?destination}"
here="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$here/../../.." && pwd)"
g="$d/tests/v0.1.1-dev2"
h="$d/tests/v0.1.1-dev4"
b="$d/tests/v0.1.1-dev1/beats"
export DEV="$d" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$d/tests/release18/prestudy/utils:$d/tests/release16"
export BASE_CORE="$BASE_RUN/native/core.a" FINAL_CORE="$WORK_RUN/native/core.a"
export JOBS="${JOBS:-2}"
mkdir -p "$REPORT"
if [[ "${ENGINE:-dev5}" == dev4 ]]; then
    export APP="$BASE_APP" CORE="$BASE_CORE" SCRATCH="$BASE_RUN" tag=dev4
else
    export APP="$FINAL_APP" CORE="$FINAL_CORE" SCRATCH="$WORK_RUN" tag=dev5
fi
r="$SCRATCH/results"
m="$SCRATCH/motion/$tag"
mkdir -p "$r" "$m"
for stage; do
    echo "$(date +%T) $tag started $stage"
    case "$stage" in
        beats)
            python3 "$b/render.py" --out "$r/beats" --app "$APP" --core "$CORE" --jobs "$JOBS"
            python3 "$b/score.py" "$r/beats"
            ;;
        continuity|reversals)
            bash "$g/replay.sh" "$stage"
            ;;
        short)
            python3 "$d/tests/motion9/recorded/run.py" --corpus "$AUDIO" --play "$SCRATCH/native/play" --out "$r/short"
            python3 "$d/tests/motion9/recorded/response.py" "$r/short"
            python3 "$h/short_fixed.py" "$r/short" "$r/fixed-short"
            ;;
        valley|drift)
            python3 "$here/$stage.py" "$APP" "$CORE" "$REPORT/$stage-$tag.csv"
            ;;
        field|travel|controls|score|long|long-score)
            SCRATCH="$m" bash "$g/motion/replay.sh" "$stage"
            ;;
        earlier)
            mkdir -p "$r/earlier"
            python3 "$h/earlier.py" "$r/earlier"
            python3 "$here/earlier.py" "$r/earlier/earlier.csv" "$REPORT/earlier.csv"
            ;;
        preflight)
            python3 "$here/reference.py" "$BASE_RUN" "$REPORT"
            ;;
        native)
            python3 "$here/identities.py" "$BASE_RUN" "$WORK_RUN" "$REPORT"
            python3 "$here/guards.py" "$BASE_RUN" "$WORK_RUN" "$REPORT" valley drift beats continuity short reversals
            ;;
        neighbor)
            python3 "$here/neighbor.py" "$BASE_APP" "$BASE_CORE" "$FINAL_APP" "$FINAL_CORE" "$REPORT"
            ;;
        verify-beats)
            python3 "$b/verify.py" "$r/beats"
            ;;
        beat-pair)
            python3 "$here/guards.py" "$BASE_RUN" "$WORK_RUN" "$REPORT" beats
            ;;
        adjacent)
            mkdir -p "$REPORT/beats"
            python3 "$here/beat_steps.py" "$BASE_RUN/results/beats" "$WORK_RUN/results/beats" "$REPORT/beats"
            ;;
        minima)
            python3 "$here/minima.py" "$BASE_RUN/results/beats" "$WORK_RUN/results/beats" "$REPORT/beats"
            ;;
        additional)
            python3 "$here/additional.py" "$BASE_APP" "$BASE_CORE" "$FINAL_APP" "$FINAL_CORE" "$REPORT"
            ;;
        sensitivity)
            python3 "$here/limit.py" "$REPORT/beats"
            ;;
        ablation)
            for sub in AD B; do
                python3 "$here/../real/stages.py" "$sub" --app4 "$BASE_APP" --app5 "$FINAL_APP" \
                    --core4 "$BASE_CORE" --out "$WORK_RUN/intermediate/$sub"
            done
            python3 "$here/ablate.py" "$FINAL_APP" "$BASE_RUN/results/beats" "$WORK_RUN/results/beats" \
                "$WORK_RUN/intermediate/AD/core.a" "$WORK_RUN/intermediate/B/core.a" "$REPORT/beats"
            {
                echo 'stage,sha256'
                sha256sum "$FINAL_CORE" "$WORK_RUN/intermediate/"{AD,B}/core.a | \
                    awk '{print (NR==1?"pilot":NR==2?"AD":"B") "," $1}'
            } > "$REPORT/cores.csv"
            ;;
        selected)
            : "${BASE_TRACES:?dev4 historical holdout traces.npz}"
            python3 "$h/affected_rings.py" "$d/validation/v0.1.1-dev3" "$REPORT"
            ;;
        rings)
            python3 "$here/rings.py" "$BASE_APP" "$BASE_RUN" "$FINAL_APP" "$WORK_RUN" "$REPORT"
            ;;
        transitions)
            python3 "$here/rings.py" "$BASE_APP" "$BASE_RUN" "$FINAL_APP" "$WORK_RUN" "$REPORT" --confirm "$CONFIRM"
            ;;
        motion)
            python3 "$here/motion.py" "$BASE_RUN/motion/dev4" "$WORK_RUN/motion/dev5" "$REPORT/motion" "$FINAL_CORE"
            ;;
        *) echo "Unknown stage $stage" >&2; exit 2 ;;
    esac
    echo "$(date +%T) $tag completed $stage"
done
