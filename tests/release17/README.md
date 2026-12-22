# Reproducing v0.0.17

[Validation](../../validation/v017/README.md) · [Engineering record](../../docs/v017/RELEASE.md) · [Proposed tests](../../docs/v017/PLAN.md)

Use Linux with Python 3.12, NumPy, SciPy, libsndfile, Node.js, GNU ar and g++ 14.2. Keep assertions enabled. Use an empty scratch directory and absolute paths. The paired comparison uses the two unpacked Android **source** archives and the separate expanded listening bank. The field panel also requires the original private recordings. No source audio or derived PCM is in the development kit.

Run from the Dev root. Compare the output hashes in the native build records before interpreting any difference in detection. The historical parameter named `reference_sources_match` in the range builder compares the code against the original early source snapshot, not against the previous version.

~~~bash
export D="$PWD"
export APP=/data/Android17
export OLD_APP=/data/Android16
export AUDIO=/data/InstrumentTuner110_RealAudio
export LAB="$(mktemp -d)"
export OUT="$LAB/results/decay" BIN="$LAB/17" OLD_BIN="$LAB/16"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$D/tests/release16" JOBS=4
python3 tests/release17/check_app.py "$APP" --debug
node tests/release17/history.cjs "$APP"
python3 tests/range/native.py --app-root "$OLD_APP" --out "$OLD_BIN"
python3 tests/range/native.py --app-root "$APP" --out "$BIN"
cd tests/release17/decay
python3 bank.py build
python3 bank.py prep
python3 bank.py run 16
python3 bank.py run 17
python3 report17.py
python3 rescreen.py
python3 branches.py
python3 line_check.py
python3 precision.py
python3 viewer.py "$OUT"
node check_viewer.cjs "$OUT/index.html"
python3 bank.py offset panel
python3 bank.py offset balanced
python3 compare_offsets.py
python3 review.py
python3 details.py
python3 adverse.py
python3 thresholds.py
python3 quiet.py
python3 long_runs.py
cd "$D"
plan="$D/validation/v016/range/range/probes.csv"
python3 tests/range8/cache.py --plan "$plan" --audio "$AUDIO" --cache "$LAB/cache"
python3 tests/range8/cache.py --plan "$plan" --audio "$AUDIO" --cache "$LAB/cache" --build "$BIN" --out "$LAB/results/probes"
python3 tests/release17/decay/compare_probes.py
~~~

For a faster comparison one can skip the v016 zero-pad pass. The scoring script always reads the frozen v016 status strings from the [original pilot table](../../validation/v017/pilot/48000-direct-standard.csv) and its nine companion files. The v016 pass is a verification step asserting equality with that baseline. Eight additional start positions always execute both versions. Resume a job using the same scratch directory only when the audio, code and build identities are unchanged. The optional `bank.py offset exhaustive` runs all ten conditions on all eight extra positions. This larger crossing was not included in the release results.

## Reading the evidence

The native corpus uses 500 ms of pre-roll and up to 1.2 s after onset at A4 = 440 Hz. No trailing zeros are added. A status string is split at 500 and 1,000 ms. A plus sign means within 50 cents of the nominal note, a dash means unvoiced and x is a different measured pitch. Lowercase u/d indicate an octave up/down within a 100-cent tolerance, uppercase U/D indicate two octaves. Ties are handled by the strict comparisons in the pilot scorer. These label comparisons are much coarser than the tuning assessments. Only the full, non-review subset enters the main rate. Repeated configurations share source material.

Direct playback still uses the engine's MIC analysis profile. The simulated mic path adds −42 dB attenuation before 256-sample blocks of callback gain. Standard uses a −66 dBFS configuration, Basic Strong −68 dBFS, and Pro Strong −66 dBFS with strong suppression. The separate real pickup, overlap, low-rate and range controls are documented under controls.

* [Pilot](pilot/REPLAY.md) contains the original v015 to v016 study. Its standalone paths named results map to validation/v017/pilot in this kit. The pilot needs v015 only when rebuilding from scratch.
* [Decision traces](stages/README.md) cover five hops surrounding the start of each v016 screen-positive gap.
* [Fades](fades/README.md) covers independent dry and forced fades, damping, handoffs and the edges of the pitch range.
* [Motion](motion/README.md) covers synthetic and recorded controls, AM and blind source splits.
* [Two-component observer](duets/README.md) is offline research only.
* [Field](field/README.md) documents the required private captures and reproducible scoring.
* [Portable controls](controls/README.md) covers the historical regression panels and adversarial fourth-partial cases.
