#!/usr/bin/env bash
# Screen a temporary native archive against the 136 old turns and the 270 fixed pairs.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
prior="$root/tests/v0.1.1-dev12/safety"
previous="$root/validation/v0.1.1-dev12/safety"
reference="$root/validation/v0.1.1-dev13/safety"
export PYTHONPATH="$prior:$root/tests/release18/prestudy/utils:$root/tests/release16"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 JOBS="${JOBS:-2}"
tmp="$1"
mkdir -p "$tmp/turns" "$tmp/fixed"
cp "$previous"/turns/dev1[012]*csv "$tmp/turns/"
cp "$reference"/fixed/dev1[12].csv "$tmp/fixed/"
python3 "$prior/turns.py" "$tmp/turns" dev13 "$2" "$3"
python3 "$prior/turn_summary.py" "$tmp/turns" dev11 dev12 dev13
python3 "$prior/containment.py" "$tmp/turns" dev11 dev12 dev13
python3 "$here/fixed.py" "$tmp/fixed" dev13 "$2" "$3"
python3 "$here/fixed_score.py" "$tmp/fixed" dev11 dev12 dev13
