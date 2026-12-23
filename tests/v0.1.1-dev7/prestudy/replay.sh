#!/usr/bin/env bash
# Run from a fresh comparison directory. The input trees are read-only.
set -euo pipefail
D="$PWD/InstrumentTuner110_Dev"
export PYTHONPATH="$D/tests/release18/prestudy/utils:$D/tests/release16"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
test -f "$D/validation/v0.1.1-dev6/real/cases.csv"
test -f InstrumentTuner110_RealAudio/catalog.csv
mkdir -p diagnostics
for i in 5 6; do
    python3 "$D/tests/range/native.py" --app-root "$PWD/dev$i/InstrumentTuner110_Android" --out "$PWD/spot7/core$i"
    (cd "spot7/core$i" && grep '  core.a$' "$D/validation/v0.1.1-dev$i/build/native.sha256" | sha256sum -c -)
done
python3 spot7/instrument.py
python3 spot7/check.py
python3 spot7/drop.py >diagnostics/isolation.txt
python3 spot7/offset.py
python3 spot7/diagnostic.py
python3 spot7/summarize.py
cp spot7/{dep,hot,sensitivity,orders,offsets}.csv diagnostics/
rm -f spot7/sample
