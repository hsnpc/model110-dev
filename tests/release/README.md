# Replay v0.0.7 against v0.0.6

Use Linux, GNU ar, a C++17 compiler and Python 3.12. The frozen run used g++ 14.2.0, NumPy 2.3.5, SciPy 1.17.0 and SoundFile 0.14.0. Extract the Android source, Dev and expanded audio ZIP files in one parent directory. The real recordings are the same ones used before v0.0.7. The app has no dependency on this folder.

Run from the Dev directory. The default binary folder is `build/production`. Results go to `build/replay`. Paths in environment overrides must be absolute. Use fresh folders for each build. The recorded results in validation/v007 are separate. The CPU timing test is sensitive to other activity. Run the host stage by itself.

~~~bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install numpy==2.3.5 scipy==1.17.0 soundfile==0.14.0
export APP="$(realpath ../InstrumentTuner110_Android)"
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
export OUT="$PWD/build/replay"
export BIN="$PWD/build/production"
export JOBS=3
bash tests/release/replay_v7.sh build
bash tests/release/replay_v7.sh host
bash tests/release/replay_v7.sh edges
bash tests/release/replay_v7.sh dynamics
bash tests/release/replay_v7.sh native
bash tests/release/replay_v7.sh probes
bash tests/release/replay_v7.sh controlled
bash tests/release/replay_v7.sh report
bash tests/release/replay_v7.sh legacy
python3 tests/release/compare.py --out "$OUT"
python3 tests/release/decay.py --out "$OUT"
~~~

The separate legacy cutoff replay is expected to return a nonzero exit code on v0.0.7. Read its log and confirm that only the retired global 4,800 Hz cutoff check failed.

~~~bash
python3 tests/gemini/run_suites.py "$APP/app/src/main/cpp" "$OUT/legacy-cutoff" --no-fixtures --only mono_crossval_and_octave --legacy-cutoff --jobs 1 --core-lib "$BIN/core.a"
~~~

## Interpreting the files

- The build manifest records SHA-256 digests for the native archive and replay executable. `reference_sources_match` compares the current C++ files to **v0.0.6** and is expected to be false. Use app-files.sha256 in the v007 directory for the current source ZIP.
- The host stage covers daily tests, diagnostics, transitions, configuration routes, guide output and the 20 adapted Gemini suites. Fixture-dependent checks require external recordings that are absent here.
- Edge tests use the original driver and compare by the entire trial key against the stock rows in tests/edges/results. The rows marked stock and v007 in the same file are paired. Tests with intentionally invalid output use the wrong count for any violation. The two-line test only flags a false common divisor.
- The dynamics stage runs 288 controlled turns, 22 aligned gap probes and 56 pairs from 14 recordings. The historical source instrumentation in tests/dynamics is separate. Use summary.csv for the 48 kHz, A4 = 440 panel and keep the small rate and reference checks separate.
- Native replays 3,247 recordings once per mode. Probes uses the saved pitch, gain, timing and overlap plan. Controlled uses known harmonic series. Report verifies plan hashes, the clip catalogue and frame streams. Its paired.csv compares test conditions within one release. Use native-changes.csv, probes-changes.csv and controlled-changes.csv one level above for between-release differences. Every added or removed count refers to the named event, including errors. A faster or slower count requires at least 40 ms change among shared successes.
- Legacy replays the earlier 657 recordings using direct and attenuated microphone simulations at 44.1 and 48 kHz. They overlap with the larger panel. Avoid pooling these numbers.
- Raw host CPU timings and file hashes from independent builds can differ with the compiler, platform and load. Pitch timings use audio input samples.

To rebuild the offline comparison page, first run the report stage, then use the command below. The default audio path is relative to the generated file. Place it at the same directory depth as validation/v007/index.html.

~~~bash
python3 tests/range/compare_browser.py --after "$OUT/range" --html "$OUT/index.html"
~~~

## Live reference and isolated diagnostics

The live reference test changes A4 while a continuous endpoint signal is playing. It requires prior tracking and zero out-of-range publications. The number of in-range publications during the change and the correct and incorrect frames after restoring A4 are separate diagnostics.

~~~bash
g++ -std=c++17 -O3 -Wall -Wextra -Werror -I"$APP/app/src/main/cpp" tests/edges/live_reference.cpp "$BIN/core.a" -pthread -o "$BIN/live"
"$BIN/live" > "$OUT/live-reference.csv"
~~~

With the exact v0.0.6 source extracted separately, set OLD_APP to the directory containing its app/ folder. The optional removal tests rebuild one module group from that release at a time, retaining the new range. The engine must be built with the same compiler and headers. Only screened rows where acquisition, an incorrect frame or an octave event changed are selected. Results are diagnostic and the effects can interact. The timing script runs the original synthetic sidecar test serially on a single CPU, alternating the order across two pairs. Allow both builds to finish and stop other replays first.

~~~bash
python3 tests/release/attribution.py --app "$APP" --old-app "$OLD_APP" --out "$OUT" --audio "$AUDIO" --build "$BIN" --jobs 2
python3 tests/range/native.py --app-root "$OLD_APP" --out "$BIN/v006"
python3 tests/release/timing.py --app "$APP" --lib "$BIN/core.a" --old-app "$OLD_APP" --old-lib "$BIN/v006/core.a" --out "$OUT/timing"
~~~

## Audit the delivered kit

From the Dev directory after extracting both ZIP files, run the following on the original v0.0.7 source. This checks the 71 app files, native build IDs, paired keys and row counts. Prior builds and local edits will change the source tree.

~~~bash
python3 tests/release/audit.py --out validation/v007 --app ../InstrumentTuner110_Android
~~~

The additional decay diagnostic compares 500–1,000 ms for the older screened clips with at least 1,000 ms of original audio after onset. It preserves exact frame alignment and counts incorrect and octave frames separately. Some short strikes cease sounding during this window. Silence here cannot be interpreted as a missed note without checking the audio.
