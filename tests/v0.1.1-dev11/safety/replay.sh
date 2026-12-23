#!/usr/bin/env bash
# Replay the original panels using either dev10 with a proposal logger, or the final dev11 library.
set -euo pipefail
: "${APP9:?app9}" "${APP10:?app10}" "${AUDIO:?bank}" "${SCRATCH:?working area}"
here="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$here/../../.." && pwd)"
b="$d/tests/v0.1.1-dev10/safety"
w="$SCRATCH"
a="$1"
shift
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$d/tests/release18/prestudy/utils:$d/tests/release16"
export APP6="${APP6:-$APP9}"
if [[ "$a" == observer ]]; then
    key="$w/observer"
    export NATIVE10="$w/logging"
elif [[ "$a" == final ]]; then
    key="$w/final"
    export NATIVE10="${NATIVE11:?native11}" APP10="${APP11:?app11}"
else
    echo 'Expected observer or final' >&2
    exit 1
fi
for stage; do
  rm -f "$key/$stage.done"
  if [[ "$stage" == build ]]; then
    mkdir -p "$key"/{report,counts,focus,gaps}
    if [[ "$a" == observer ]]; then
        python3 "$here/instrument.py" "$APP10" "${BASE10:?native10}" "$w/logging"
    fi
    # The historical runner uses dev10 as the right-hand slot.
    ln -snf "$w/base/dev9" "$key/dev9"
    ln -snf "$w/base/focus/dev6" "$key/focus/dev6"
    ln -snf "$w/base/focus/dev9" "$key/focus/dev9"
    ln -snf "$w/base/gaps/dev9" "$key/gaps/dev9"
    SCRATCH="$key" OUT="$key/report" bash "$b/replay.sh" restore
  fi
  if [[ "$a" == observer ]]; then
    export PITCH_OBSERVER="$key/counts/$stage.csv"
    : > "$PITCH_OBSERVER"
  else
    unset PITCH_OBSERVER
  fi
  SCRATCH="$key" OUT="$key/report" bash "$b/replay.sh" "$stage"
  touch "$key/$stage.done"
done
