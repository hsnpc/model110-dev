# Gemini host regression suites

The 20 C++17 suites originate from `Gemini_MODEL110_v005_20suites_checks.zip`, SHA-256 `68157c3da639eff6f2d33ff7c1c918f0739203f216e09c29519d4c571315ffd6`. The v0.0.6 runner builds separate translation units, retains the synthetic waveforms and thresholds, and reports missing recordings as skipped. Checks previously combining synthetic data and recordings have separate outcomes. Use the same runner and recording set for comparisons.

## Commands

Run from the development kit root with Python 3.8+ and g++. Set `cpp` to the app's native source directory. The standalone Gemini runner takes a native directory, whereas `tests/verify.py --app-root` takes the Android project root.

```sh
cpp=../InstrumentTuner110_Android/app/src/main/cpp
python3 tests/gemini/run_suites.py "$cpp" replay/plan --dry-run --no-fixtures
python3 tests/gemini/run_suites.py "$cpp" replay/current --no-fixtures
python3 tests/gemini/summary.py replay/current
python3 tests/gemini/run_suites.py "$cpp" replay/quick --no-fixtures --only crossval legato
```

The runner accepts a literal `set(TUNER_CORE_SOURCES ...)` list in `core_sources.cmake`. It falls back to `tuner.cpp` for v0.0.5. Compile flags are `-std=c++17 -O3 -Wall -Wextra -Werror`. Up to three workers run in parallel. Use `--jobs 1` on a constrained host. The sidecar timing suite runs last on its own and may still vary with host load.

Use `--core-lib build/host/libtuner110_core.a` to reuse a matching host archive. The runner records the hash but cannot establish that the archive came from the supplied source. Rebuild after edits. To compare two native roots, run `bash tests/gemini/replay.sh /path/to/v005/app/src/main/cpp "$cpp"`. If a suite fails, the shell script stops early. Compare completed output folders directly with `summary.py`.

## Optional recordings

`--no-fixtures` disables recording playback. Without this flag the runner looks in `tests/gemini/fixtures/` or the directory given by `--fixtures-dir`. The extractor uses ffmpeg to produce 48 kHz mono float32 PCM and warns on differences from `fixtures-sha256.txt`. Use a fresh output directory to avoid overwriting older extractions.

```sh
python3 tests/gemini/extract_fixtures.py /path/to/mp4 recordings/fixtures
python3 tests/gemini/run_suites.py "$cpp" replay/field --fixtures-dir recordings/fixtures --require-fixtures
```

`--require-fixtures` checks the 11 listed recordings before execution. The additional harp recordings `repro_buzz_real.f32` and `repro_cs6_real.f32` remain optional. Missing recordings cannot earn a pass through fixed fallback values.

## Interpreting results

The selected output directory receives `results.json` and `logs/`. A full run includes 250 checks that can run without recordings, 17 checks for the 11 listed recordings and two optional harp checks. Multiple tests can use the same recording. The portable run therefore skips 19 checks.

- `[PASS] [FIELD]` means the test read and evaluated real PCM. `[SKIP] [FIELD]` contributes no pass. `[SYNTH]` identifies simulated inputs in cases that also cover field conditions.
- `active_checks_passed` includes `field_checks_passed`. Avoid double counting them.
- `abi_ok` checks three public constants. The portable JNI check covers pre-gain and frame JSON serialization. Neither proves a complete binary compatibility or device integration test.
- Some legato checks reuse a waveform under different conditions. Totals are regression counts, not an estimate of real-world accuracy.
