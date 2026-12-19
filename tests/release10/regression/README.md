# MONO acquisition and compatibility checks for v0.0.10

Run from the development kit with assertions enabled. The suite uses the same direct recordings, screening, render plans, 500 ms scoring window, audio interfaces and guard inputs as the [prior release](../../release9/README.md). The 89 recording, dynamic tuning, field, sub-bass and third-partial panels are separate. Analysis here does not include Android polling, hardware timing, UI hold or thermal measurements.

## Reproduce

Extract v0.0.9 sources separately for the baseline. Use Python with NumPy, SciPy and SoundFile, a C++17 compiler and GNU ar. Define these absolute paths in the development kit directory. The candidate output must be a new build directory. Do not overwrite versioned validation records.

~~~sh
export APP="$(realpath ../InstrumentTuner110_Android)"
export OLD_APP="$(realpath ../InstrumentTuner110_Android_009)"
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
export BIN="$PWD/build/production10" OLD_BIN="$PWD/build/production9"
export OUT="$PWD/build/regression10" JOBS=2
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
R=tests/release10/regression
python3 tests/range/native.py --app-root "$OLD_APP" --out "$OLD_BIN"
python3 tests/range/native.py --app-root "$APP" --out "$BIN"
python3 "$R/baseline.py" --build "$OLD_BIN" --audio "$AUDIO" --out "$OUT/v009-crosscheck.json"
python3 "$R/high.py" "$BIN" --audio "$AUDIO" --subset all --jobs "$JOBS"
for stage in daily live poly overtones strikes edges dynamics native controlled probes audio legacy gemini summary
do
    bash "$R/replay.sh" "$stage" || echo "Inspect failed stage $stage"
done
python3 "$R/examples.py" --audio "$AUDIO" --out "$OUT"
~~~

The baseline check requires the original compiler and libraries to reproduce the saved reference's exact hashes and numeric strings. It checks 24 direct and 64 probe cases in both modes. For a different toolchain compare both builds on that toolchain before interpreting tiny numeric differences. Use the optional verified range PCM cache by setting CACHE to the root created by tests/range8/replay.sh cache. The high-register preview accepts --cache pointing to the native **subfolder**. Private waveforms and caches stay outside the development archive.

## Reading the results

- The fast high-register screen is for iteration. It selects up to two piano and three other direct clips at each MIDI pitch 84–108 by deterministic SHA-256 order of clip identifiers. The all and piano screens cover the complete pre-screened C6–C8 set and the Piano, KawaiUpright and FeltUpright subset. The optional thirds preview draws only recordings with a previously observed upward or downward factor-of-three error. Its selection is biased toward possible recoveries. The final comparison uses all rows in the range panels, including the high groups regardless of whether the preview was run.
- Native uses 3,247 real clips per mode, with 56 pre-existing label exclusions for screened metrics. The family, instrument and band groups as well as piano, C6–C8, C6–C♯6 and F7–C8 overlap. G♯6 and G♯7 use MIDI 92 and 104. Probe "nominal" reports the label before the prescribed reference or offset transformation. Controlled inputs use precise synthesized harmonics with auto and matched fixed targets.
- Third-up and third-down count frames within 50 cents of three times or one third of the rendering reference, plus the number of cases with at least one such frame. On overlap probes this is target-relative, since another note may actually be sounding. Three consecutive tracked frames with absolute error below 50 cents within 500 ms count as a stable acquisition. Clean excludes trials with wrong frames. Held3 means three consecutive wrong frames on a single target. First-hit percentiles use only cases with at least one correct frame. The predeclared pitch, interval, missing, wrong and wrong-to-blank measures are paired by exact trial keys and frame times. A favorable net acquisition count alone can hide lost cases. Track strings show + for a correct frame, - for unavailable, d/u and D/U for one or two octaves down/up, x for other errors.
- The legacy replay covers the original 657 clips in 8 configurations. The screened late window uses only recordings with at least one second of source material and the existing review exclusions. This collection partly overlaps the direct recordings. The strike and harmonic-growth controls keep the original [trace8 rules](../../trace8/README.md). POLY is a compatibility check only. Edge comparison excludes the CPU measurement. Wall-clock timing in the Gemini suite can depend on concurrent load.
- Run summary after all guard stages, audio after all three range stages, and inspect each exit status. Exact hashes for frame CSVs refer to uncompressed payloads. Raw candidate data can be regenerated from the fixed plans, build and audio inputs.

## Sampled acoustic context

The eight post hoc examples list both engines at each analyzed native frame alongside the eight strongest local spectral peaks from 30 Hz to 5 kHz in the direct input. They include a case where the nominal label and early measured attack may differ. These peak lists use a centered 50 ms Hann window, an interpolated log-magnitude peak and a 30 Hz minimum peak separation. Near the end of the one-second replay the available window shortens. There is no assumed one-to-one mapping between peak rank and harmonic order, and near-silence peaks are unreliable. The window can see future audio and is used only for interpretation. This file does not alter any scoring rule.

## Verify or restore the shipped comparison

Large data files are stored once when uncompressed output is identical to v0.0.9. Sparse changes use a compressed list of replacement lines. The index records each logical file's uncompressed SHA-256 digest. The v009 location points to the same relative pathname under validation/v009/regression. Each changed-lines file is a gzip-compressed JSON list of pairs containing a zero-based physical line number and its UTF-8 replacement, including the line ending. Complete snapshots are reconstructed before checking the candidate hash. No audio or build is needed to verify the saved results.

~~~sh
python3 tests/release10/regression/storage.py
python3 tests/release10/regression/storage.py --restore "$PWD/build/restored10"
~~~

The restore directory must be fresh. CSV content is verified exactly. Gzip headers and compression settings can differ. To compact another replay after all stages finish, specify both --pack and a new --archive path.
