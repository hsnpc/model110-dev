#!/usr/bin/env bash
# Run the archived bank, new diagnostics and historical controls on a fresh core.
set -euo pipefail
: "${APP:?Extracted Android project}" "${AUDIO:?Expanded audio directory}" "${SCRATCH:?Fresh directory outside Dev and Android}"
export DEV="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$DEV"
export A="$(realpath "$APP")" R="$(realpath "$AUDIO")"
export APP="$A" AUDIO="$R" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$DEV/tests/release18/prestudy/utils:$DEV/tests/release16"
mkdir -p "$SCRATCH"
s="$(realpath "$SCRATCH")"
export LAB="$s/lab" OUT="$s/pilot" BIN="$s/native" JOBS="${JOBS:-4}"
t="$DEV/tests/v0.1.1-dev1"
o="$s/results"
test ! -e "$o" || { echo 'Choose a fresh output directory.' >&2; exit 1; }
mkdir -p "$o/bank" "$LAB" "$s/tailbin"
python3 tests/range/native.py --app-root "$APP" --out "$BIN"
python3 tests/release17/decay/bank.py prep
python3 tests/release18/bank18.py --work "$LAB" --out "$s/large" --build "$BIN" --app "$APP" --jobs "$JOBS"
python3 "$t/bank/score.py" --work "$LAB" --out "$o/bank" --build "$BIN" --app "$APP" --audio "$R"
python3 "$t/bank/misses.py" "$o/bank" "$LAB/pcm"
python3 "$t/bank/bass.py" --work "$LAB" --out "$o/bank" --build "$BIN"
python3 "$t/bank/pairs.py" "$o/bank"
python3 "$t/bank/pairs.py" "$o/bank" --baseline "$DEV/validation/v0.1.1-dev1/bank"
python3 "$t/bank/extra.py" --pcm "$LAB/pcm" --core "$BIN/core.a" --app "$APP" --out "$o/bank" --jobs "$JOBS"
cp "$BIN/core.a" "$s/tailbin/"
(
  export B="$s/tailbin" W="$s/tailwork" O="$o/tails" LABEL=v0100
  mkdir -p "$W"
  for f in check overlap duet; do python3 "tests/release18/tails/$f.py"; done
)
python3 "$t/bank/levels.py" --pcm "$LAB/pcm" --bin "$s/tailbin" --out "$o/bank" --jobs "$JOBS"
python3 "$t/bank/level_audit.py" "$o/bank"
python3 "$t/travel/sweep.py" --audio "$R" --app "$A" --core "$BIN/core.a" --out "$o/travel" --work "$s/travel" --jobs "$JOBS"
python3 "$t/travel/compare.py" "$o/travel" "$o/travel/routes.csv"
python3 "$t/travel/compare.py" "$o/travel" "$o/travel/paired-change.csv" --paired-build
python3 tests/range/run.py --audio "$R" --build "$BIN" --out "$o/controls/probes" --plan "$DEV/validation/v016/range/range/probes.csv" --jobs "$JOBS"
WORK="$s/work" OUT="$o/controls" bash tests/release18/controls/regression.sh synthetic beat-holdout sweep field fourth acoustic
WORKERS="$JOBS" SCRATCH="$s/motion" bash tests/release19/motion/replay.sh
python3 tests/verify.py --app-root "$APP" --out "$s/host" --core-lib "$BIN/core.a" --jobs 1
