# Replaying the v0.0.18 comparisons

[Report](../../validation/v018/README.md) · [Pre-study](prestudy/PLAN.md) · [App changes](../../docs/v018/RELEASE.md)

Run the commands in a Linux shell from the root of InstrumentTuner110_Dev. Use Python 3.12 with assertions enabled, NumPy, SciPy, libsndfile, FFmpeg with Rubber Band support, GNU g++ 14.2, ar, patch and Node.js. The small soundfile adapter uses libsndfile. Binary digests, converted samples and last-bit numerical decisions may depend on the toolchain. The archived results do not include compiled binaries or audio.

## Inspect the saved comparisons without audio

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
T="$PWD/tests/release18"
O="$PWD/validation/v018"
sha256sum --quiet -c "$O/checksums.sha256"
(cd "$T/prestudy" && sha256sum --quiet -c checksums.sha256 && python3 verify.py)
python3 "$T/historical.py"
python3 "$T/verify.py"
python3 "$T/tails/verify.py"
python3 "$T/motion/audit.py" --candidate "$O/motion/v018"
python3 "$T/controls/compare.py" --root "$O/controls"
node "$T/check_viewer.cjs" "$O/index.html"
~~~

Open [the viewer](../../validation/v018/index.html) directly in a browser. It works offline. The source is viewer.template and viewer.py assembles the data from the distributed tables. Rebuilding it overwrites index.html. The Node test exercises the controls in a mock DOM.

## Rebuild both engines

Supply the two unpacked Android source folders and the external expanded bank. The [pre-study guide](prestudy/REPLAY.md) lists the original archive digests. Keep the audio in its existing directory structure. All paths below are absolute. The commands write results to fresh scratch space. Save the value of WORK before leaving the shell.

~~~bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export D="$PWD" T="$PWD/tests/release18"
export PYTHONPATH="$T/prestudy/utils:$D/tests/release16"
export APP17=/data/InstrumentTuner110_Android17
export APP18=/data/InstrumentTuner110_Android
export AUDIO=/data/InstrumentTuner110_RealAudio
export WORK="$(mktemp -d)" JOBS=4
export LAB="$WORK/bank" APP="$APP18" OUT="$WORK/result/bank"
mkdir -p "$OUT" "$LAB"
(cd "$APP18" && sha256sum --quiet -c "$D/validation/v018/app-files.sha256")
node "$T/history.cjs" "$APP18"
python3 "$T/check_app.py" "$APP18" --debug
for i in 17 18; do
    tree="$APP17"
    if [ "$i" = 18 ]; then tree="$APP18"; fi
    python3 tests/range/native.py --app-root "$tree" --out "$WORK/v0$i"
done
sha256sum "$WORK"/v0*/core.a
~~~

The native driver uses the CMake core list. The debug check compiles the trace observer separately. The host archive excludes Android JNI. The historical reference flag in build.json is relative to the archived v0.0.6 source snapshot. Use core_sha256 for release identity.

## All-family bank

The following commands first score the archived v017 output, then reproduce v018. Every bank excerpt is checked against its known SHA-256. The supplemental 24-source matrix regenerates both versions, including the 648 overlaps. The full source alignment takes substantial CPU time. A stopped bank18.py can resume from its completed batches in LAB. Start a fresh LAB after any change to the PCM preparation, test driver, plans or manifests.

~~~bash
python3 "$T/bank18.py" --baseline --out "$OUT"
python3 tests/release17/decay/bank.py prep
python3 "$T/bank18.py" --app "$APP18" --build "$WORK/v018" --work "$LAB" --out "$OUT" --jobs "$JOBS"
python3 "$T/rescreen.py" --app "$APP18" --audio "$AUDIO" --build "$WORK/v018" --work "$LAB" --out "$OUT"
python3 "$T/summary.py" --out "$OUT"
python3 "$T/local.py" --previous "$APP17" --audio "$AUDIO" --old-bin "$WORK/v017" --build "$WORK/v018" --work "$LAB" --out "$OUT"
python3 "$T/precision_review.py" --out "$OUT"
python3 "$T/sanitize.py" --app "$APP18" --pcm "$LAB/pcm"
python3 "$T/dense.py" --app "$APP18" --previous "$APP17" --build "$WORK/v018" --old-bin "$WORK/v017" --pcm "$LAB/pcm" --work "$WORK/dense" --out "$OUT" --jobs "$JOBS"
~~~

See [the protocol and denominators](../../validation/v018/bank/README.md). The historical marks retain the original nominal ±50-cent definition. The local checks, shifted bank and calibrated movements serve different purposes. For the preselected v017 windows use [tail replay](tails/README.md). For the 4,212 motion streams per build use [motion replay](motion/README.md). The [regression wrapper](controls/README.md) has separate setup and output directories. Run those recipes in separate shells to avoid variable collisions.

## Three recorded performances

The original recordings are private. Set RECORDINGS to the directory containing the three originals listed by tests/release16/field/performances.py and its source manifests. The decoder verifies video and PCM digests. Use the historical FFmpeg conversions if the local decoder differs. No private inputs are needed to rerun the statistics in verify.py.

~~~bash
export RECORDINGS=/data/performances
python3 "$T/field.py" --baseline --out "$WORK/original-field"
python3 tests/release17/field/decode.py "$RECORDINGS" "$WORK/pcm"
python3 "$T/field.py" --pcm "$WORK/pcm" --core "$WORK/v018/core.a" --app "$APP18" --work "$WORK/field" --out "$WORK/result/field" --jobs "$JOBS"
python3 "$T/field_lines.py" --pcm "$WORK/pcm" --results "$WORK/result/field" --out "$WORK/result/field/lines.csv"
~~~

The reference streams are rebuilt from the earlier Dev records. With --verify, field.py restores the new streams from the saved differences. The extra local spectrum in lines.csv requires the original recordings to regenerate.

## Development variants and cost

The variant generator builds on v017. It replaces only the strobe object. The production application never loads a test table or experimental core. For the selection run, supply the complete saved motion panel or use its replayed counterpart. The quick AM panels are separate from the development comparison.

~~~bash
V="$WORK/variants"
M="$D/validation/v018/motion"
R="$WORK/result/experiments"
mkdir -p "$V" "$R"
names="a1 a2 a3 a4 a5 a6 a7 a8 a10 published plateau postdip"
python3 "$T/variants/generate.py" --previous "$APP17" --app "$APP18" --work "$V" --old-bin "$WORK/v017" $names a12 a13 strobe
for name in $names; do
    dst="$V/$name"
    python3 "$T/motion/panel.py" --app "$APP18" --audio "$AUDIO" --core "$dst/core.a" --scratch "$dst/cache" --out "$dst/panel" --workers "$JOBS" --development-only
    python3 "$T/motion/settle.py" --out "$dst/panel" --scratch "$dst/cache" --baseline "$M/v017"
done
python3 "$T/variants/selection.py" --motion "$M" --experiments "$V" --out "$R/selection.csv"
for name in a12 a13; do
    python3 "$T/motion/legacy.py" --app "$APP18" --audio "$AUDIO" --core "$V/$name/core.a" --out "$R/$name" --quick --standard --workers 1
done
python3 "$T/variants/cost.py" --app "$APP18" --build "$WORK/v018" --old-bin "$WORK/v017" --work "$WORK/cost" --out "$R" --pcm "$LAB/pcm"
~~~

[Experiment interpretation](../../validation/v018/experiments/README.md) reports development-only decisions, time units and limitations. CPU numbers vary. Compare distributions. Keep the release tests and engineering files outside the Android tree.
