# Reproduce v0.0.14

[Validation report](../../validation/v014/README.md) · [Decisions](../../docs/v014/RELEASE.md) · [Pre-release plan](../../docs/v014/PLAN.md) · [Android checks](../../validation/v014/android.md)

Use the development kit as the working directory. Keep older validation directories in place. Some records are compact deltas against exact preceding versions. The companion Android ZIP contains only the application project and its local SDK setting.

## Verify without source audio

Open the [offline comparison](../../validation/v014/field/index.html) locally. The kalimba view separates uncertain notes and repeats. In the chromaharp view choose a turn and compare its timing with the acoustic guide. Each start offset uses the same performance.

For the numerical check use Linux, Bash, Python 3.11 or newer, NumPy, SciPy and SoundFile. Leave assertions enabled. The reference environment used Python 3.12, NumPy 2.3.5 and GCC 14.2. Keep the original ZIP unchanged when checking its digest.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
R=tests/release14
python3 "$R/check_release.py" --zip ../InstrumentTuner110_Android_v0.0.14_AppOnly.zip --rescore
~~~

Omit `--zip` to check the Dev files on their own. Omit `--rescore` for inventory and recorded build checks only. The longer check reproduces paired tables from archived results, compares the instrumented and uninstrumented streams, runs the alignment checker self-tests and verifies regression storage. Successful verification means that the supplied calculations reproduce. Several performance objectives remain open. The validation folder includes the current [hash list](../../validation/v014/checksums.sha256). Older manifests describe their own versions of the kit and its root README.

## Rebuild host executables

Use fresh directories and the two exact app trees. Run the portable C++ build with a C++17 toolchain and GNU ar. The Java source checks need JDK tools. Node runs the JS and history checks. Optionally add `--qt` to the history command when Slicer with Qt WebEngine is available through `SLICER_BIN`.

~~~sh
export APP="$(realpath ../InstrumentTuner110_Android)"
export OLD_APP="$(realpath ../InstrumentTuner110_Android_013)"
export LAB="$(mktemp -d)"
export BIN="$LAB/bin14" OLD_BIN="$LAB/bin13"
export CORE="$APP/app/src/main/cpp"
python3 tests/range/native.py --app-root "$OLD_APP" --out "$OLD_BIN"
python3 tests/range/native.py --app-root "$APP" --out "$BIN"
python3 tests/history14/check.py --app "$APP" --out "$LAB/history.json" --java --portable
python3 tests/release13/device/check.py "$APP"
DETECT_LEAKS=0 bash tests/release10/output/sanitize.sh
python3 tests/release14/android/test_alignment.py -v
python3 tests/release14/ambient/run.py --old "$OLD_APP" --new "$APP" --left "$OLD_BIN" --right "$BIN" --out "$LAB/ambient"
~~~

Use matching compilers and waveform decoders for digest checks. Differences in locally compiled binaries may require a fresh v0.0.13 baseline. The historical `reference_sources_match` flag in host metadata refers to the old corpus driver reference. Release identity uses current source inventories, core and player hashes.

## Replay individual panels

| Study | Instructions and input |
|---|---|
| [2607 and 2608](field/README.md) | Use both private videos or their verified 48 kHz mono float32 soundtracks. Includes full-prefix captures, stress cases and the viewer. |
| [Gate experiments](gates/README.md) | Use the verified kalimba PCM. The scripts instrument temporary source copies or change one condition in the v0.0.13 host executable. |
| [Historical field and controls](legacy/README.md) | Six decoded soundtracks and the external sample library. Includes previously reviewed attacks, upper notes, bass and register errors. |
| [Motion and beat tests](motion/README.md) | Includes generated intervals, recorded warps and earlier tuning performances. Each subsection lists its inputs. |
| [General regression](regression/README.md) | Requires the external instrument corpus for new audio captures. The runner also checks analysis limits and historical suites. |
| [Ambient and pickup](ambient/README.md) | Regenerate deterministic synthetic signals without private inputs. |
| [Android hardware](../../validation/v014/android.md) | Use an installed Android toolchain, release binaries and devices. The [debug trace procedure](../release13/device/README.md) separates engine and display timing. |

Run each panel in its own temporary directory. Where existing scripts refer to earlier archive paths, preserve their directory structure. No raw video, microphone PCM, downloaded sample library or signing materials are stored here.

## Processing cost

Set PCM99 to the verified 48 kHz mono float32 kalimba input for take 2599 from the [earlier test](../release12/kalimba/inputs.csv). The harness compiles the two host drivers, applies the same pre-gain once and reports per-hop CPU costs, elapsed time and allocation counters.

~~~sh
python3 tests/release14/cost/run.py --old "$OLD_APP" --new "$APP" --left "$OLD_BIN" --right "$BIN" --pcm "$PCM99" --out "$LAB/cost"
python3 tests/release14/cost/run.py --rescore validation/v014/cost --out "$LAB/summary"
~~~

The optional `--reverse` switch reverses run order. The quiet subdirectory holds an additional standard-order run while fewer host jobs were active. Timing reflects this CPU, load, compiler and audio. One 1,144-sample hop at 48 kHz spans about 23.83 ms. A late host wall-clock measurement may reflect scheduling. No Android callback deadline or device power claim follows from the host timings.

## Count distinct events

Run `python3 tests/release14/consistency.py validation/v014` to verify [consistency.csv](../../validation/v014/consistency.csv) and [changed-events.csv](../../validation/v014/changed-events.csv). For each physical strike or turn, count successful alignments from zero to nine. The columns none, some and all are counts of events with zero, one to eight, and nine successes. The worst, median and best columns instead count successful events within a single start position. Events with both gained and lost starts can have the same total before and after the change. Counts across profiles share the same audio.

The [release metric export](../../validation/v014/metrics.csv) provides a long-format subset of these panels. Run `python3 tests/release14/metrics.py validation/v014` to check it. Its denominator is the number of contributing trials for a percentile, the event count for a distinct-event measure or the total available hops for readings and run counts. A run can span multiple hops. Different panels use different labels and windows, so do not pool them into an overall success rate.
