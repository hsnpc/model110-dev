#!/usr/bin/env bash
# Standalone host replay. Inputs and generated audio stay outside both deliverables.
set -euo pipefail
: "${APP:?Android source}" "${CORE:?Compiled core.a}" "${AUDIO:?RealAudio directory}" "${SCRATCH:?Work folder}"
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$root/tests/release18/prestudy/utils:$root/tests/release16"
export APP="$(realpath "$APP")" AUDIO="$(realpath "$AUDIO")" DEV="$root"
core="$(realpath "$CORE")"
mkdir -p "$SCRATCH"
work="$(realpath "$SCRATCH")"
ref="$root/validation/v0.1.1-dev2/motion"
out="$work/observed"
prev="$root/tests/v0.1.1-dev1/field"
old="$root/tests/release18"
jobs="${JOBS:-2}"
mkdir -p "$out"
if [[ $# -eq 0 ]]; then set -- long travel field controls score; fi
for step; do
    case "$step" in
        long)
            python3 "$old/motion/panel.py" --app "$APP" --audio "$AUDIO" --core "$core" \
                --out "$work/long" --scratch "$work/traces" --workers "$jobs"
            APP="$APP" AUDIO="$AUDIO" SCRATCH="$work" CORE="$core" bash "$here/replay.sh" long-score
            ;;
        long-score)
            python3 "$old/motion/settle.py" --out "$work/long" --scratch "$work/traces" \
                --baseline "$root/validation/v018/motion/v017"
            python3 "$here/long.py" --out "$out" --replay "$work" --controls "$ref/long-reference.npz"
            python3 "$prev/stability.py" --out "$out" --replay "$work"
            ;;
        travel)
            python3 "$here/travel.py" --app "$APP" --audio "$AUDIO" --core "$core" \
                --out "$out/travel" --work "$work/travel" --jobs "$jobs" --controls "$ref/travel-reference.npz"
            ;;
        field)
            : "${FIELD_PCM:?Directory with the three verified field PCM extracts}"
            python3 "$old/field.py" --app "$APP" --core "$core" --pcm "$FIELD_PCM" \
                --work "$work/field" --out "$out/field/native" --jobs "$jobs"
            python3 "$prev/measure.py" --candidate --native "$out/field/native" --out "$out/field" --pcm "$FIELD_PCM"
            ;;
        controls)
            test "$(basename "$core")" = core.a
            BIN="$(dirname "$core")" WORK="$work/aux" OUT="$out/controls" \
                bash "$old/controls/regression.sh" synthetic beat-holdout sweep shapes
            ;;
        score)
            python3 "$here/score.py" --core "$core" --work "$work" --out "$work/reports"
            ;;
        *) echo "Unknown replay step $step" >&2; exit 2 ;;
    esac
done
