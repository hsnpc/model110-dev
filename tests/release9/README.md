# v0.0.9 regression checks

This runner keeps the v0.0.8 reference recordings, screening and test definitions fixed. The expanded tuning-motion experiments are separate. Use the prior v0.0.8 development kit and the matching expanded audio corpus. Keep the original user recordings and derived PCM caches private, outside the archive. All replays operate on the native C++ core, before Android capture and WebView display processing.

## Reproduction

Extract the Android project, development kit and expanded RealAudio folder as siblings. Extract the v0.0.8 Android source into a separate directory to rebuild the reference if desired. Run from the development kit root using a C++17 compiler, GNU ar, Python, NumPy, SciPy and SoundFile. Use fresh output folders for candidate builds and validation runs, retaining the frozen v0.0.8 CSV and gzip files.

~~~sh
export APP="$(realpath ../InstrumentTuner110_Android)"
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
export BIN="$PWD/build/production9"
export OUT="$PWD/build/checks9"
export OLD_APP="$(realpath ../InstrumentTuner110_Android_008)"
export OLD_BIN="$PWD/build/production8"
export JOBS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1

python3 tests/range/native.py --app-root "$APP" --out "$BIN"
python3 tests/range/native.py --app-root "$OLD_APP" --out "$OLD_BIN"

python3 tests/release9/baseline_check.py --build "$OLD_BIN" --audio "$AUDIO" --out "$OUT/baseline-crosscheck.json"
python3 tests/release9/quick.py --build "$BIN" --audio "$AUDIO" --out "$OUT/quick" --jobs "$JOBS"

for stage in daily live poly edges dynamics gemini native probes controlled range-report legacy guard-report
do
    bash tests/release9/replay.sh "$stage" || echo "Stage failed: $stage"
done
~~~

The baseline crosscheck expects the original v0.0.8 host archive and batch driver digests and exact numeric strings in the frozen CSVs. Differences in system library, compiler or hardware can change digests and last-bit rounding. For a different toolchain, build and replay both versions with matching flags and report the discrepancy. The direct comparison tables use pitch status to assess MONO outcomes.

The optional range PCM cache in the previous kit is compatible. Set CACHE to a private scratch directory containing the catalog/renderer/plan-verified native and probes caches from tests/range8/replay.sh cache. This requires approximately 1.6 GB. Cache only audio inputs. Never include the cache or private recordings in the app repository or the test archive.

Each script is independent. Keep diagnostic results even if a test returns nonzero. Do not claim completion of a panel until its replay and comparison finish. If only the native or probes panel is complete, the report can be generated for that subset by passing its name after range-report.

## What the regression panels establish

- Native covers 3,247 unique input recordings per mode at 48 kHz, A4 = 440 Hz. The frozen screened subset contains 3,191 labels per mode, after 56 exclusions. Probe cases apply the unchanged level, pitch, reference, gate, timing, overlap and rate transformations. Controlled cases contain 1,020 harmonic inputs including matched locked targets.
- The range comparison pairs complete case/mode keys. A success requires three consecutive correct outputs within 50 cents, within the first 500 ms. Missing frames, wrong frames, wrong-only output, octave errors, sustained wrong targets, correct acquisition time and late correctness are separate. Metrics can overlap. Changes, additions and removals are counted in both directions. An increase in correct acquisition accompanied by more wrong notes requires review.
- The quick subset is selected from earlier gains/losses, held wrong targets, octave-run changes and a reproducible cross-section of clean and failing input families. It assists iteration and does not estimate population error rates.
- Daily host and transition tests retain their 259 assertions plus 56 observation slots. Inspect the OBS cases, particularly sparse A2 modulation and slow turns, even when the pass count is perfect. The poly parity check runs the same public frame driver against both archives, excluding intentional MONO changes from the exact compatibility condition. It also tests one-block/chunked input consistency and retains only POLY traces.
- Edge tests pair complete trial identities and check the guarded C0–C8 grid at the original rates, reference settings and detuning. The live test checks all eight reference changes. The comparator excludes wall-clock latency from frame identity.
- The 288 previously characterized dynamic inputs, 108 native phase summaries, 22 post-turn gap cases and 56 paired recording shifts remain independent from the expanded motion tests. Stationary modulation and two-source examples are retained as separate groups. Compare maximum beat errors, direction consistency, tracking gaps, settling and incorrect publications.
- The 657 earlier real recordings, original alignments and G-sharp handoff conditions produce an independent compatibility check. The legacy late window is 500–1,000 ms and uses the fixed 627-recording subset. Silence during a natural decay may be correct. The two real-audio collections overlap.

The Gemini suites have 19 unavailable optional private fixtures and include a wall-clock CPU test in addition to 249 functional checks. Shared CPU contention can inflate the wall-clock result. Wait until other replays finish for a fair serial benchmark in ABBA order, pinned to one allowed CPU.

~~~sh
python3 tests/release9/timing.py --app "$APP" --lib "$BIN/core.a" --old-app "$OLD_APP" --old-lib "$OLD_BIN/core.a" --out "$OUT/timing"
~~~

These measurements do not establish Android microphone processing, scheduling, end-to-end latency, CPU use or heat. Source version, host archive digest, driver digest, input timing and case identity should accompany every performance claim.
