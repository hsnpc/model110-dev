# Replaying 0.1.0

Use Linux, GCC 14 with C++17, Python 3.12 with NumPy and SciPy, libsndfile, FFmpeg, Node.js and ImageMagick. Run from the development kit root. Set APP, AUDIO and STORE to the absolute paths of the extracted Android project, expanded RealAudio folder and store folder. The external recordings are not part of the software.

~~~bash
set -eu
export DEV="$PWD" A="$APP" R="$AUDIO" D="$PWD"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$DEV/tests/release18/prestudy/utils:$DEV/tests/release16"
export T="$DEV/tests/release19" TMP="$(mktemp -d)"
export BIN="$TMP/native" OUT="$TMP/controls" WORK="$TMP/ctrl-work" LAB="$TMP/bank" JOBS=4
mkdir -p "$LAB"
(cd "$APP" && sha256sum --quiet -c "$DEV/validation/v0.1.0/app-files.sha256")
node "$T/history.cjs" "$APP"
python3 "$T/check_app.py" "$APP"
node "$T/launcher/check-icon.mjs" "$APP/app/src/main/res"
python3 "$T/store.py" "$STORE"
python3 tests/range/native.py --app-root "$APP" --out "$BIN"
python3 tests/verify.py --app-root "$APP" --out "$TMP/host" --core-lib "$BIN/core.a" --jobs 1
python3 tests/release17/decay/bank.py prep
python3 "$T/bank.py" --build "$BIN" --pcm "$LAB/pcm" --out "$TMP/result" --jobs "$JOBS"
bash tests/release18/controls/regression.sh synthetic beat-holdout sweep
W="$TMP/tail-work" O="$TMP/tails" B="$BIN" LABEL=v0100 python3 tests/release18/tails/check.py
SCRATCH="$TMP/motion" bash "$T/motion/replay.sh"
~~~

For the optional private video comparison set RECORDINGS to the folder containing the three original MP4 files.

~~~bash
python3 tests/release17/field/decode.py "$RECORDINGS" "$TMP/pcm"
python3 tests/release18/field.py --pcm "$TMP/pcm" --core "$BIN/core.a" --app "$APP" --work "$TMP/field-work" --out "$TMP/field" --jobs 2
~~~

The v018 drivers retain their original column names. In this release folder the candidate occupies the historical v018 slot. Compare its traces with the v018 slot in validation/v018. See [motion](motion/README.md), [launcher](launcher/README.md) and [phone preview](recapture/README.md) instructions for details. To audit the included comparisons without external recordings run python3 tests/release19/audit.py.
