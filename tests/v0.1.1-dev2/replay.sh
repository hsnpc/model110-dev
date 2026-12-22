#!/usr/bin/env bash
# Fresh builds and independent panels. Use absolute paths outside the archives.
set -euo pipefail
: "${APP:?Path to the Android sources}" "${SCRATCH:?Path to a clean work directory}"
here="$(cd "$(dirname "$0")" && pwd)"
export DEV="$(cd "$here/../.." && pwd)"
mkdir -p "$SCRATCH"
export APP="$(realpath "$APP")" SCRATCH="$(realpath "$SCRATCH")"
export CORE="$SCRATCH/native/core.a" JOBS="${JOBS:-3}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$DEV/tests/release18/prestudy/utils:$DEV/tests/release16"
cd "$DEV"
o="$SCRATCH/results"
t="$DEV/tests/v0.1.1-dev1"
v="$DEV/validation/v0.1.1-dev1"
kit="$DEV/validation/v0.1.1-dev2"
mkdir -p "$o"
if [[ $# -eq 0 ]]; then set -- build host short beats continuity reversals motion bank; fi
for name; do
    case "$name" in
        build)
            python3 "$here/check_app.py" "$APP" "$o/dev2.sha256"
            cmp "$kit/build/dev2.sha256" "$o/dev2.sha256"
            python3 tests/range/native.py --app-root "$APP" --out "$SCRATCH/native"
            ;;
        host)
            SCRATCH="$SCRATCH/debug" bash "$here/debug.sh"
            python3 tests/verify.py --app-root "$APP" --out "$SCRATCH/host" --core-lib "$CORE" --jobs 1
            cmp "$SCRATCH/debug/debug.csv" "$SCRATCH/host/transitions.csv"
            ;;
        short)
            python3 tests/motion9/recorded/run.py --corpus "${AUDIO:?Expanded audio bank}" \
                --play "$SCRATCH/native/play" --out "$o/short"
            python3 tests/motion9/recorded/response.py "$o/short"
            python3 "$here/short.py" "$o/short" "$o/short"
            python3 "$here/explorer.py" "$o"
            node "$here/check_explorer.cjs" "$o/index.html"
            ;;
        beats)
            python3 "$t/beats/render.py" --out "$o/beats" --app "$APP" --core "$CORE" --jobs "$JOBS"
            python3 "$t/beats/score.py" "$o/beats"
            python3 "$t/beats/compare.py" "$v/beats" "$o/beats" "$o/beats/compare.csv"
            python3 "$t/beats/verify.py" "$o/beats"
            python3 "$here/beats.py" "$o/beats"
            python3 "$here/beats.py" "$o/beats" --restore
            python3 "$here/strobe.py" "$APP" "$o/beats"
            ;;
        continuity)
            python3 "$here/continuity/probe.py" --app "$APP" --core "$CORE" --jobs "$JOBS" --out "$o/continuity"
            python3 "$here/continuity/score.py" "$o/continuity"
            python3 "$here/continuity/interrupt.py" --app "$APP" --core "$CORE" --out "$o/continuity"
            ;;
        reversals)
            SCRATCH="$SCRATCH/reversals" bash "$here/reversals/replay.sh"
            ;;
        motion)
            : "${FIELD_PCM:?Three decoded field recordings. See motion/README.md.}"
            SCRATCH="$SCRATCH/motion" bash "$here/motion/replay.sh"
            ;;
        bank)
            SCRATCH="$SCRATCH/bank" bash "$here/bank/run.sh"
            ;;
        *) echo "Unrecognized panel $name" >&2; exit 2 ;;
    esac
done
