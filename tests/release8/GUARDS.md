# MONO native checks for v0.0.8

Use the v0.0.7 Dev kit plus these scripts. Extract the Android project and the expanded v0.0.6 audio corpus alongside the Dev directory. The recording checks read local audio. The daily, Gemini and boundary checks run without it. Run from the Dev directory using a C++17 compiler, GNU ar, Python 3, NumPy, SciPy and SoundFile. Use a fresh output folder for each build.

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
BIN="$PWD/build/native008"
OUT="$PWD/build/checks008"
python3 tests/range/native.py --app-root ../InstrumentTuner110_Android --out "$BIN"
python3 tests/release8/guards.py daily --build "$BIN" --out "$OUT"
python3 tests/release8/guards.py live --build "$BIN" --out "$OUT"
python3 tests/release8/guards.py edges --build "$BIN" --jobs 2 --out "$OUT"
python3 tests/release8/guards.py dynamics --build "$BIN" --out "$OUT"
python3 tests/release8/guards.py gemini --build "$BIN" --jobs 2 --out "$OUT"
python3 tests/release8/check_guards.py --out "$OUT"
~~~

Use --app and --audio to select other extracted directories when running guards.py. Build the archive from that same project. The runner checks the archive digest in build.json. Only run the final comparison after all stages have emitted their results. A test failure returns a nonzero status. Read its log and run the independent stages to retain diagnostic coverage. Keep the measurement machine idle while comparing elapsed times.

## Reading the results

- The original daily driver checks 259 assertions and records 56 additional observations. A case with status OBS has no pass criterion. The host directory also includes the 36 abrupt treble transitions and 24 configuration, POLY and guide checks. A transition can fail after an initial correct estimate if it returns to the old pitch. The executable tests that condition directly.
- All 20 Gemini suites use the v0.0.7 guarded C8 rule. The 250 checks include 249 functional checks and one CPU timing threshold. The 19 skipped checks require private field recordings absent here. The timing line appears verbatim in guard-summary.json. The original suite, JNI slice check and source hygiene checks are run unmodified. Test logs omit machine-specific paths.
- The edge driver is unchanged. The paired reference now uses the 1,432 v007 rows from validation/v007/edges/trials.csv. Summary rows report how many cases have each event. Detail rows also contain frame counts and a per-trial wall-clock figure excluded from change detection. The live reference check requires prior acquisition and no output outside the shifted grid. Check tracked and incorrect frames after restoration separately.
- Dynamics comprises 288 trials, including 120 per mode at 48 kHz and A4 = 440 Hz used for the tuning summary. The 22 aligned fast turns and 56 paired recording warps have separate tables. Read the definitions in tests/dynamics/README.md. A beat can move the perceived centre even without tuning input.
- guard-summary.json compares v0.0.7 and v0.0.8. guard-changes.csv reports every changed field within each keyed daily, transition, configuration, live, and dynamic panel listed in the JSON. For daily frames the identity includes the timestamp. The edge comparison and Gemini logs remain separate. Success in native checks alone does not establish Android sensor or display performance.

## Optional serial timing and integrity

To repeat the serial CPU measurement, first build the archived v0.0.7 project into a separate folder. Set APP7 and BIN7 to the respective absolute paths. Stop concurrent replays. The runner pairs the two versions in alternating order with both executables pinned to one allowed CPU. Some hosts prohibit setting CPU affinity. The source timing criterion uses Linux elapsed time and can vary between runs.

~~~sh
python3 tests/release8/timing.py --app ../InstrumentTuner110_Android --lib "$BIN/core.a" --old-app "$APP7" --old-lib "$BIN7/core.a" --out "$OUT/timing"
~~~

To check the delivered files before editing, run the following with Python assertions enabled from InstrumentTuner110_Dev. Supply --zip with the original Android ZIP path to check its hash and contents as well. The source manifest covers the 71 project files. The private SDK setting is checked only for presence inside the original archive.

~~~sh
python3 tests/release8/audit.py --app ../InstrumentTuner110_Android
~~~
