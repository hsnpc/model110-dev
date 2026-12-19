# v0.0.11 MONO instrument regression

The [shared runner](../../release10/regression/README.md) uses the same scoring code and frozen input plans for both versions. Its default comparison remains v0.0.9 against v0.0.10. This wrapper selects v0.0.10 as the reference and v0.0.11 as the candidate. It checks the expanded v0.0.10 results and measures a fresh v0.0.11 replay. Separate field, transition and tuning suites cover other conditions.

## Reproduce

Run from the development kit directory with Python 3, NumPy, SciPy, SoundFile, Bash, a C++17 compiler and GNU ar. Use a fresh scratch directory. Enable Python assertions. The reference and candidate must use matching application source trees, compiler and libraries. Keep recordings outside the development archive.

~~~sh
export APP="$(realpath ../InstrumentTuner110_Android)"
export OLD_APP="$(realpath ../InstrumentTuner110_Android_010)"
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
export BIN="$PWD/build/production11" OLD_BIN="$PWD/build/production10"
export OUT="$PWD/build/regression11" REGRESSION_BASE="$PWD/build/restored10" JOBS=2
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
R=tests/release11/regression
python3 tests/range/native.py --app-root "$OLD_APP" --out "$OLD_BIN"
python3 tests/range/native.py --app-root "$APP" --out "$BIN"
bash "$R/replay.sh" restore
bash "$R/replay.sh" preview fast
bash "$R/replay.sh" all
~~~

The preview runs a deterministic subset of high notes. Other choices are `all`, `piano` and `thirds`. The final score always uses the complete panels. To cache the input PCM, export CACHE as an absolute scratch path and run `bash tests/range8/replay.sh cache` before the preview or replay. Cached input bytes are checked against the renderer, clip catalog, plan and frame digests. The shipped archive omits these waveforms.

The reference stage verifies 48 direct and 128 transformed mode trials against archived trial and frame values from v0.0.10, including exact binary checks. The compiler for the saved release was GCC 14.2.0. A mismatch needs a paired local baseline run before interpreting small differences. The runner writes one log and one exit status per stage. The all command runs reference, daily, live, poly, overtones, strikes, edges, dynamics, native, controlled, probes, audio, legacy, gemini and summary. The final audit checks provenance, coverage and paired metrics. For every direct or transformed case with a changed trial or frame field, it renders the recording again without the PCM cache, then compares both engines in both suppression modes with every saved field. Run individual stages in a separate fresh directory when investigating failed tests.

For parallel scheduling, use one fresh output directory with an empty `.workers` subdirectory. On Linux with flock, concurrent requests for the same stage wait and verify the build digests before reusing a completed result. Keep source trees, recordings and the reference directory unchanged throughout the run. Remove the temporary worker receipts before packing. Run audio after all three range panels, summary after the guards and audit last.

## Interpret the measurements

- The 3,247 direct recordings per profile include 56 existing review exclusions. The screened set contains 3,191 recordings including 500 nominal C6–C8 inputs. The transformed cases apply the retained reference pitch, detuning, level, onset alignment and overlap variations. Their nominal high-register subset uses the source labels before transformation. The earlier 657-recording panel overlaps the direct panel.
- An analysis frame within 50 cents of the specified input is correct. Three consecutive correct frames before 500 ms qualify as a stable acquisition. Clean adds the requirement that no frame is wrong. A silent trial has no voiced output at all. Missing frames include initial waiting time, even for a trial that later stabilizes. Three successive wrong frames with one target count as a sustained wrong lock. These categories overlap.
- The summary CSVs separate changes from wrong to correct, wrong to unavailable, unavailable to correct, unavailable to wrong and losses from previously correct frames. Each pair uses identical case, mode and frame time. The changed frame tables retain the raw Hz and target even when category codes agree.
- The onset and partials table pairs both stable cases and both clean cases separately. Positive delays mean the candidate is later. First refers to the first correct frame. Third refers to completion of the first run of three correct frames. Differences exceeding one analysis hop use frame indices to avoid rounding. The review table also lists lost acquisitions, lost clean acquisitions, new silence, newly wrong-only cases, new incorrect outputs and new octave flags.
- Upper and lower bins count wrong frames within 50 cents of a factor of 2, 3, 4, 5 or 9 or its reciprocal. For each bin, to fields count departures to the specified result and from fields count arrivals. Other wrong means a wrong pitch outside that particular bin. The legacy octave flags retain the broader 100-cent bands around one or two octaves. The bins describe ratios to a target. A real overtone, another ringing note or a source label mismatch can all produce such a ratio.
- The legacy replay tests 44.1 and 48 kHz and direct and attenuated inputs, with a separate late-decay view. The 232 POLY rows test compatibility. Native timing, Android capture, JNI polling and visible display duration are different measurements. The review records cover the native implementation.

## Verify or expand the archived results

The storage format shares unchanged files with v0.0.9 and stores sparse line edits against that version. All numerical comparisons use v0.0.10. Verification and restoration work without the private recordings or native builds.

~~~sh
bash tests/release11/regression/replay.sh verify
python3 tests/release10/regression/storage.py --archive validation/v011/regression --restore "$PWD/build/restored11"
~~~

For an additional replay, use the storage script with `--pack "$OUT" --archive "$PWD/build/archive11"` after audit. Use an empty destination. The index records SHA-256 digests of the uncompressed contents.
