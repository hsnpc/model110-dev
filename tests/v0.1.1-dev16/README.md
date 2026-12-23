# Replay guide for 0.1.1-dev16

[Results](../../validation/v0.1.1-dev16/README.md) · [Viewer](../../validation/v0.1.1-dev16/index.html) · [Scope](../../docs/v0.1.1-dev16/DEVELOPMENT.md)

## Check an extracted copy

Use Python 3.11 or later, with assertions enabled, from the kit root. The optional arguments check the delivered app archive, each of its 97 entries, the debug APK and the offline HTML viewer. Rebuilding a debug APK with a different signing key changes its digest.

~~~bash
python3 tests/v0.1.1-dev16/verify.py
python3 tests/v0.1.1-dev16/verify.py ../InstrumentTuner110_Android_v0.1.1-dev16_AppOnly.zip ../InstrumentTuner110_Android_v0.1.1-dev16_Debug.apk ../InstrumentTuner110_v0.1.1-dev16_Viewer.html
~~~

The browser check uses Python Playwright with Chromium. Optionally set CHROMIUM to the executable path. This tests the local comparison viewer separately from the Android app.

~~~bash
python3 tests/v0.1.1-dev16/verify_viewer.py validation/v0.1.1-dev16/index.html
~~~

## Signal replay

Use a fresh working copy because the script writes tables under validation/v0.1.1-dev16. Do not reuse a scratch directory across source changes. Scripts use the audio catalog, libsndfile adapter, Linux C++17 compiler, Bash, Python, NumPy, SciPy, Pandas and Node.js. The baseline native core must match the bundled build record for exact hash checks. Each APP directory contains app/build.gradle. The app repository revisions are 49d7e38, 0adb106, edb2977 and the supplied dev16 AppOnly project. AUDIO contains catalog.csv, sources.csv and the expanded original recording bank.

~~~bash
export APP13=/absolute/project13 APP14=/absolute/project14
export APP15=/absolute/project15 APP16=/absolute/project16
export AUDIO=/absolute/InstrumentTuner110_RealAudio
export SCRATCH=$(mktemp -d) JOBS=4
run=tests/v0.1.1-dev16/replay.sh
bash "$run" build baseline trace
bash "$run" candidate scoring stages viewer
bash "$run" controls untreated harmonica recheck confirmation offsets sanitize
bash "$run" host timing
~~~

Use an otherwise idle machine for timing. The host suite uses one worker. The baseline, candidate and controls perform substantial offline work. The replay script renders every candidate stream directly from the final source. The archived run additionally retained matching traces when retiring the wider candidate, as detailed in the report. The legacy scorer and guide are shared with dev15. The report hashes identify archived files. Regenerated gzip headers, performance timings and executable paths can vary.

- render.py stores one cache per source, input panel and build. Driver hashes cover the full callback text. Separate hashes cover all columns except the displayed MONO frequency. The start panel contains the 2,880 original inputs and 23,040 other starts. The size panel adds 14,400 movements to the same original inputs. The union is 40,320 unique motion trials per build.
- paired16.py computes native callback counts, strict outcomes and paired changes. The historical reference, dev15 controls, dev13 controls and the independent harmonic peak check are kept separate. summarize.py computes recording-cluster bootstrap intervals and changes after omitting each recording.
- alignment.py uses 19 common times, 125 to 575 ms after each turn, for start dispersion and aligns opposite signs by source sample for the differential check. It requires simultaneous support. Missing observations stay missing. The raw callback score is unchanged.
- instrument.py and observe.py reproduce dev15 inputs using a separate observer build. stages.py reports the first departure triple and changed history readings. partials.py independently estimates individual orders in a 120 ms Hann window at five offsets. It is a post-selection diagnostic.
- expanded.py repeats changed size and path cells at the other eight starts, with both directions and all three settings. offsets.py checks four at-risk recordings at displaced tuning and three gains. controls.sh uses the archived bass and companion-tone controls. [Confirmation](confirmation/README.md) uses a separately frozen source roster. routes.py checks all changed historical movements on six routes under address and undefined behavior sanitizers.
- [Android verification](../../validation/v0.1.1-dev16/build/android/README.md) documents the Gradle tasks and package checks. No device measurements are implied.
- recheck.py rebuilds 4,284 full stream digests from the production probe. It covers every nonhistorical start, additional size and stationary control for the six motion sources with earlier differences, plus six deterministic draws in each of those panels for each remaining file. review.py reconciles hashes and counts among overlapping inputs and extracts all trial transitions. The expanded size follow-up is conditional on a changed stream.
- harmonica.py recreates all 216 dev15 interruption stimuli and verifies the PCM and dev15 driver digest before comparing the probes. untreated.py checks actual output motion on the 5,184 unshifted source controls. It counts opposite steps by the lesser magnitude of the two neighbors on common valid triples from 585 through 1,085 ms. Its fundamental comparison uses only supported, changed readings across the recording, at zero lag.
- excursions.py renders both native streams again on all adverse rows of the size panel and its selective repeats. It checks the input digest, full traces and outcomes before saving each peak and post-arrival duration. The [regression tests](regression/README.md) cover acquisition, interference, response, off-grid and field checks.
