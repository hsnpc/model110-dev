# Reproduce MONO v0.0.13

The [release report](../../validation/v013/README.md) compares the paired host builds. The [engineering record](../../docs/v013/RELEASE.md) describes the changes. The original [development plan](../../docs/v013/PLAN.md) predates the implementation. The Android project and test kit are separate downloads. Keep previous reference archives in the Dev tree when rerunning calculations. All commands below start from the Dev root.

## Read and verify without private audio

Open [the field viewer](../../validation/v013/field/index.html) in a browser. No server, installation or network access is required. It displays the two profiles, 188 attacks, 34 peg movements and suspicious pitch ranges at nine starting offsets. The stress panel is tabular. No sound is embedded.

Use Linux, Python 3.11 or newer, NumPy and SciPy for numerical checks. The reference environment used Python 3.12, NumPy 2.3.5 and GCC 14.2.0. Keep assertions enabled. Check the archive directly before extracting if the SDK setting in your copy has changed.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
R=tests/release13
python3 "$R/check_release.py" --zip ../InstrumentTuner110_Android_v0.0.13_AppOnly.zip --rescore
~~~

The default check reads release hashes, project metadata, recorded binary digests and source inventory. Omit the optional ZIP argument for a Dev-only check. With `--rescore`, the script regenerates the field tables and viewer, verifies motion and control records, re-scores the older kalimba, chromaharp, piano and independent attack panels, verifies the octave and timing tables and restores the compact regression archive in a temporary directory. It checks numerical reproducibility. It does not require that every improvement goal passed. The checksums cover the files shipped for this version. An older release's top-level README hash describes that release's original README.

## Build host drivers and run project checks

Keep two separate Android source trees. The C++ host binaries have no Android microphone or playback dependencies. The reference comparison checks historical binary digests to prevent mixing builds. Other compiler versions or platforms may need a freshly generated matching reference. Choose a new writable directory for each replay. Install the Python packages SoundFile and SciPy when preparing the real instrument panels. Use the reference FFmpeg version or verified PCM for recording replays.

~~~sh
export APP="$(realpath ../InstrumentTuner110_Android)"
export OLD_APP="$(realpath ../InstrumentTuner110_Android_012)"
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
export LAB="$(mktemp -d)"
export BIN="$LAB/bin13" OLD_BIN="$LAB/bin12"
export CORE="$APP/app/src/main/cpp"
R=tests/release13
python3 tests/range/native.py --app-root "$OLD_APP" --out "$OLD_BIN"
python3 tests/range/native.py --app-root "$APP" --out "$BIN"
python3 tests/history13/check.py --app "$APP" --out "$LAB/history.json" --java --portable
python3 "$R/device/check.py" "$APP"
DETECT_LEAKS=0 bash tests/release10/output/sanitize.sh
~~~

The project checks use Node and a JDK. Add `--qt` with a Slicer installation for the [four About layouts](../history13/README.md). The sanitizer run uses AddressSanitizer and UndefinedBehaviorSanitizer with leak detection disabled. For device testing see [Debug capture](device/README.md). Android compilation, packaging, native audio timing, rendered strobe direction and phone temperature must be checked separately.

## Main panels

- [2602 and 2603](field/README.md) describes the recording hashes, gain trims, two extra offsets, full and cropped replay protocols, acoustic guide verification and offline viewer.
- [Bass, ringing tails and genuine upper attacks](controls/README.md) documents 332 controls per build. These need no private audio.
- [Output-only experiment](../../validation/v013/isolation/README.md) describes the temporary observer, original audio requirements, phase and band checks and full-stream comparison. All modified compilation units remain in a scratch directory.
- [Real recordings and legacy tests](regression/README.md) covers the source catalog, transformed recordings, limits, daily, Gemini and POLY panels. Use the same driver versions and a clean output directory. Do not run other CPU-intensive tests alongside the elapsed-time check.

## Earlier recordings

The examples assume that PCM99 points to the decoded 2599 file and PCM94 to the directory containing the 2592, 2593 and 2594 streams. The [previous kalimba guide](../release12/kalimba/README.md) and [earlier field guide](../release11/field/README.md) describe the recording formats. The new scripts use v0.0.12 traces for baseline values and keep the same scoring rules. Some common helper functions retain historical column names internally.

~~~sh
export PCM99="$(realpath ../recordings/99.f32)"
export PCM94="$(realpath ../recordings)"
python3 tests/release12/kalimba/replay.py --pcm "$PCM99" --play "$BIN/play" --offsets all --out "$LAB/raw99"
python3 "$R/legacy/score.py" --candidate "$LAB/raw99" --extra "$LAB/raw99" --play "$BIN/play" --out "$LAB/legacy"
python3 "$R/piano/field.py" --play "$BIN/play" --pcm "$PCM94" --jobs 2 --out "$LAB/piano"
~~~

## Register audit

Run `python3 tests/release13/register.py --out "$LAB/register"` to reproduce [paired register outcomes](../../validation/v013/register/README.md) without recordings. This takes the two kalimba and the digital piano traces directly from the archives. It excludes preceding pitches before assigning octave or divisor labels. Keep the strict event deadline for all three recordings. The local suspect bands in the field report are separate frequency windows.

## Independent changes and octave controls

The previous release's [attack definitions](../release12/attacks/README.md) are frozen. The supplementary 28 cases per mode are reported separately. The bank and synthetic data were inspected in earlier releases. These panels test regressions on familiar signals.

~~~sh
for name in main extra; do
    args=()
    dst=attacks
    if [ "$name" = extra ]; then
        args+=(--supplement)
        dst=attacks/supplement
    fi
    python3 tests/release12/attacks/run.py --audio "$AUDIO" --work "$LAB/$name" "${args[@]}" --build "$BIN" --cpp "$CORE" --out "$LAB/$dst/candidate"
    python3 tests/release12/attacks/score.py "validation/v012/$dst/candidate" "$LAB/$dst/candidate" --out "$LAB/$dst"
done
mkdir -p "$LAB/octave"
cp validation/v012/octave/v012.{csv,json} "$LAB/octave/"
python3 "$R/octave/check.py" --play "$BIN/play" --out "$LAB/octave" --tag v013
python3 "$R/octave/check.py" --out "$LAB/octave"
~~~

## Motion, beat minima, bass, treble and reset checks

Supply the [six earlier recording inputs](../motion9/field/README.md) and the [additional chromaharp](../release10/field/README.md). PCM and PCM89 are directories. The motion runner checks the original v0.0.9 compressed baselines against v0.0.12 identities before reuse. It reconstructs the earlier field deltas through v0.0.12, including every band record. A changed frame stream gets its own archive. Use the `--panels` option for individual panels. For a matched build, `--cache89` can point to a previous four-stream v0.0.12 export with the required SHA-256 digests.

~~~sh
export PCM="$(realpath ../recordings/motion)"
export PCM89="$(realpath ../recordings/chromaharp89)"
python3 "$R/protection/run.py" --old-app "$OLD_APP" --old-build "$OLD_BIN" --app "$APP" --build "$BIN" --audio "$AUDIO" --pcm "$PCM" --pcm89 "$PCM89" --pcm94 "$PCM94/94.f32" --jobs 3 --work "$LAB/probe-work" --out "$LAB/protection"
python3 "$R/protection/report.py" "$LAB/protection"
~~~

## Cost measurements

The timing probe compares the same 2599 recording and callback gain in both orders. It measures thread CPU and wall time per analysis hop on the host. It cannot measure Android audio scheduling, battery life or sustained temperature. Absolute timings vary.

~~~sh
for name in forward reversed; do
    args=()
    if [ "$name" = reversed ]; then args+=(--reverse); fi
    python3 "$R/cost/run.py" --old "$OLD_APP" --new "$APP" --left "$OLD_BIN" --right "$BIN" --pcm "$PCM99" --out "$LAB/cost/$name" "${args[@]}"
done
~~~
