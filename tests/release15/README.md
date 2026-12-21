# MONO v0.0.15 reproduction guide

Run from the development kit root on little-endian Linux. Use Python 3.12 with NumPy, SciPy and SoundFile, a C++17 compiler, GNU ar and Bash. Keep Python assertions enabled. The recorded run used GCC 14.2 and libsndfile through a minimal read-only ctypes adapter. Decoder and resampler differences can affect hashes. The old app, instrument bank, original videos and any optional legacy fixtures are separate inputs. The numerical evidence below can be checked without private audio.

## Verify archived results

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
T=tests/release15
O=validation/v015
sha256sum -c "$O/checksums.sha256" --quiet
python3 "$T/piano.py" --out "$O/piano" --verify
python3 "$T/tracks.py" --out "$O/piano" --verify
python3 "$T/diagnostics.py" "$O/piano" --verify
python3 "$T/repeats/score_repeats.py" --verify
python3 "$T/gates/check.py" "$O/gates" --raw "$O/piano/raw"
python3 "$T/gates/status.py" --verify
python3 "$T/host/limits.py" --out "$O/host/low-rates.csv" --verify
python3 "$T/host/verify.py"
python3 "$T/ambient/run.py" --out "$O/ambient" --verify
python3 "$T/motion/replay.py" --check "$O/motion"
python3 "$T/motion/changes.py" "$O/motion" --check
python3 "$T/octave/replay.py" --out "$O/octave" --verify
python3 "$T/range/verify.py"
~~~

Use the [field checks](field/README.md) for the five non-piano recordings, [motion checks](motion/README.md) for tuning, strobe and beat controls, [octave procedure](octave/README.md), [gate procedure](gates/README.md), [instrument replay](range/README.md) and [ambient protocol](ambient/README.md) for detailed commands. Some historical reports use the previous build as a compressed reference. Keep all prior folders in place.

## Build the native players

Keep T set to tests/release15. Set APP to the companion Android project, OLD_APP to the original v0.0.14 project and AUDIO to the expanded instrument bank. The original owner SDK properties are only needed by the local SDK text check. The diagnostic unguarded driver removes one high-frequency boundary check in a temporary copy. Rebuild in fresh directories whenever source changes.

~~~sh
export APP="$(realpath ../InstrumentTuner110_Android)"
export OLD_APP="$(realpath ../base/InstrumentTuner110_Android)"
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
export LAB="$(mktemp -d)"
export OLD_BIN="$LAB/old" BIN="$LAB/release"
for version in old release; do
    case "$version" in
      old) src="$OLD_APP" ;;
      release) src="$APP" ;;
    esac
    python3 tests/range/native.py --app-root "$src" --out "$LAB/$version"
    python3 tests/release14/field/build.py --app "$src" --archive "$LAB/$version/core.a" --output "$LAB/$version/field"
done
python3 "$T/host/unguarded.py" --app "$APP" --archive "$BIN/core.a" --output "$LAB/unguarded"
python3 "$T/host/limits.py" --old "$OLD_BIN/field" --unguarded "$LAB/unguarded" --new "$BIN/field" --out "$LAB/low-rates.csv"
~~~

## Full piano comparison

PCM94 must point to the mono 48 kHz little-endian float32 audio from 1000032594.mp4. The [input manifest](../release11/field/inputs.csv) fixes its digest and timestamp relation to the video. Use the same complete input in both builds. Start with empty caches. Resume a cache only for the same executable and input. A cache stores the uncompressed CSV for each mode and starting pad.

~~~sh
for v in old release; do
    mkdir -p "$LAB/$v/raw"
    python3 "$T/piano.py" --player "$LAB/$v/field" --pcm "$PCM94" --out "$LAB/$v/scored" --cache "$LAB/$v/raw" --jobs 2
done
cmp "$LAB/old/scored/streams.csv" "$T/gates/reference_streams.csv"
python3 "$T/tracks.py" --out "$BIN/scored" --old "$OLD_BIN/raw" --new "$BIN/raw"
python3 "$T/diagnostics.py" "$BIN/scored"
python3 "$T/viewer.py" "$BIN/scored"
python3 "$T/repeats/score_repeats.py" --reference "$OLD_BIN/raw" --candidate "$BIN/raw" --pcm "$PCM94" --out "$LAB/repeats"
~~~

The comparison uses the frozen pre-development trials in piano014.csv.gz. The tracks checker reconstructs all 7,884 rows per build directly from the saved 10-column traces. The paired file also preserves first and last correct timestamps, frame labels, consecutive runs, and a compact per-hop frequency string. See the [piano report](../../validation/v015/piano/README.md) for interpretation. The calibration control is a separate Standard MIC run at −68 dBFS.

## Host suites and Android source

~~~sh
for stage in daily live dynamics gemini; do
    python3 tests/release9/guard.py --app "$APP" --audio "$AUDIO" --build "$BIN" --out "$LAB/host" --jobs 1 "$stage"
done
DETECT_LEAKS=0 bash tests/release10/output/sanitize.sh
python3 "$T/ambient/run.py" --old "$OLD_APP" --new "$APP" --left "$OLD_BIN" --right "$BIN" --out "$LAB/ambient"
python3 "$T/cost/run.py" --old "$OLD_APP" --new "$APP" --left "$OLD_BIN" --right "$BIN" --pcm "$PCM99" --out "$LAB/cost"
python3 "$T/cost/run.py" --old "$OLD_APP" --new "$APP" --left "$OLD_BIN" --right "$BIN" --pcm "$PCM99" --out "$LAB/reverse" --reverse
bash "$T/cost/sidecar.sh" "$LAB/paired-budget"
python3 "$T/host/source.py" "$OLD_APP" "$APP"
python3 tests/history15/check.py --app "$APP" --out "$LAB/history.json" --portable --qt
~~~

PCM99 uses the 2599 soundtrack and [corresponding hash](../release12/kalimba/inputs.csv). The history and source checkers need Node.js and Git. The optional Qt pass uses the offscreen Qt WebEngine in Slicer 5.12.4. This portable build excludes the Android JNI bridge and debug device tracing. Use the Android project and a phone to measure platform behavior.
