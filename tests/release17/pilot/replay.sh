#!/usr/bin/env bash
set -euo pipefail
# A and B point to clean version 16 and version 15 Android project roots.
# D and R point to the Dev 16 tree and the expanded FLAC bank.
: "${A:?set A}" "${B:?set B}" "${D:?set D}" "${R:?set R}" "${W:?set W to a fresh scratch directory}"
export A B D R W
export C="$A/app/src/main/cpp" V="$D/validation/v016"
export PYTHONPATH="$D/tests/release16" PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export RESULTS="$W/results"
mkdir -p "$W" "$RESULTS"
cd "$(dirname "$0")"
python3 "$D/tests/range/native.py" --app-root "$B" --out "$W/15"
python3 "$D/tests/range/native.py" --app-root "$A" --out "$W/16"
python3 "$D/tests/release10/regression/storage.py" --archive "$D/validation/v015/range" --restore "$W/ref"
python3 scan.py
python3 score.py
python3 report.py
python3 subsets.py
python3 motion.py
python3 trace.py
python3 reject.py
python3 mechanism.py
python3 probes.py
python3 guardrails.py
python3 narrow.py
python3 followup.py
python3 stage.py
python3 audit.py
