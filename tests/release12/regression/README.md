# v0.0.12 MONO regression against v0.0.11

This directory runs the established instrument and synthetic suites against the production core. The [paired comparison](../../release10/regression/compare.py) selects versions 011 and 012. The [audit](audit.py) extends the earlier analysis with per-family results on transformed inputs, individual frame regressions and an inventory of excluded Gemini checks. See the [results](../../../validation/v012/regression/README.md).

## Replay

Use the Dev directory as the working directory with Python 3.10 or newer, NumPy, SciPy, SoundFile, Bash, a C++17 compiler and GNU ar. Leave Python assertions enabled. The private recordings stay outside the development kit. The two app trees must match the releases under comparison. Use new, absolute scratch paths.

~~~sh
export APP="$(realpath ../InstrumentTuner110_Android)"
export OLD_APP="$(realpath ../InstrumentTuner110_Android_011)"
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
export BIN="$PWD/build/production12" OLD_BIN="$PWD/build/production11"
export OUT="$PWD/build/regression12" REGRESSION_BASE="$PWD/build/restored11"
export JOBS=2 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
R=tests/release12/regression
python3 tests/range/native.py --app-root "$OLD_APP" --out "$OLD_BIN"
python3 tests/range/native.py --app-root "$APP" --out "$BIN"
bash "$R/replay.sh" restore
bash "$R/replay.sh" all
~~~

The archived v0.0.11 baseline uses GCC 14.2.0 and the matching host libraries. The reference stage checks build hashes and replays 48 direct and 128 transformed trials from the original sources, comparing every trial and frame field. A different build or rendering stack can invalidate exact comparisons. Establish a local paired baseline before interpreting any such differences.

For a quicker diagnostic before the full replay, run `bash "$R/replay.sh" preview all` for the 500 screened C6–C8 recordings or `bash "$R/replay.sh" overlap` for all 128 transformed tail mixtures. Run `bash "$R/replay.sh" struck` to inspect the VSCO2 D3 viola and G2 cello and VCSL E6 kalimba. Early versions of the attack detector promoted one of their upper lines or selected a lower note during decay. Each command exercises both modes. These previews leave the release measurements untouched.

To cache the original input waveforms, export CACHE as an absolute scratch path and run `bash tests/range8/replay.sh cache` before replay. The cache reader checks the renderer, plan, catalog and per-input digests. Every candidate output is computed on the selected binary. After scoring, both engines replay each changed direct or transformed case in both modes again from uncached audio. The results include the exact comparison of every reacquired trial and frame field.

The runner accepts each stage individually. Start with reference. The independent stages are native, probes, controlled, legacy, dynamics, edges, daily, live, poly, overtones, strikes and gemini. Multiple workers can run distinct stages with the same builds and scratch path. Run audio after the three range panels, then summary after all guards and audit last. For duplicate suppression on Linux, create an empty `$OUT/.workers` directory before launching the stages. Each worker uses flock and verifies the stage receipt against both builds. Remove temporary receipts after the audit. Use a fresh output path for another build. The audit rejects missing, duplicate and failed stages.

## Read the measurements

- Direct trials cover 3,247 recordings, with 56 existing label exclusions. The screened results retain 3,191 recordings per mode. C6–C8 has 500, including 185 piano inputs. Transformed trials cover 5,252 renderings of 409 source IDs, including 986 renderings whose original labels are C6–C8. The 657-clip legacy panel overlaps this material. Counts across panels or renderings are correlated.
- Each measured frame belongs to the first 500 ms after onset. A correct estimate is less than 50 cents from the rendered guide. Three consecutive correct frames qualify as stable. A clean trial also has zero wrong frames. A no-output trial has no voiced frames at all. A wrong-only trial has voiced estimates but no correct frame. Missing frames include initial waiting. On tail mixtures, an off-guide estimate may be another still-audible note.
- In the track strings, `+` means correct and `-` means no output. The letters `u` and `d` represent one octave above or below the guide, `U` and `D` two octaves, using a 100-cent window. The `x` category covers other wrong pitches. The partial counts use a tighter 50-cent window around integer ratios 2, 3, 4, 5 and 9 and their reciprocals. A ratio alone does not identify an error's acoustic cause.
- The timing comparison pairs identical inputs and modes. First is the first correct frame. Third is completion of the first three-frame correct run. Positive changes mean a later detection. Delay flags use analysis-hop counts. The joint stable and joint clean subsets exclude lost and gained acquisitions, so the tables list gains and losses separately.
- Review rows identify lost stable or clean acquisitions, new silence, wrong-only trials, octave flags, new wrong frames, previously correct frames becoming blank and delays over one hop. The family table includes both the direct screened inputs and all transformed inputs, grouped by the source instrument. Distinct input counts refer to source IDs before rendering. Legacy windows cover 0–500 ms and 500–1,000 ms with independent eligibility.
- The POLY comparison covers compatibility of 232 native rows. Host timings exclude Android capture, JNI polling and visible UI hold. The fixed-pitch and motion panels here have their own definitions. The release-specific field, protection and kalimba results remain separate.

## Verify without recordings

~~~sh
bash tests/release12/regression/replay.sh verify
python3 tests/release10/regression/storage.py --archive validation/v012/regression --restore "$PWD/build/restored12"
~~~

The storage index verifies uncompressed SHA-256 digests. Unchanged payloads and sparse row edits use the existing v0.0.9 archive for compact storage. All reported measurements compare v0.0.11 with v0.0.12. To archive a new completed replay, use the same storage script with `--pack "$OUT" --archive "$PWD/build/archive12"` and an empty destination.

## Optional historical recordings

The paired Gemini run uses the same portable configuration as v0.0.11. It disables 17 checks linked to the [11 historical recordings](../../gemini/fixtures-sha256.txt) plus two optional harp checks. The [excluded check list](../../../validation/v012/regression/skipped-checks.csv) identifies each original test and its expected input digest when available. The [Gemini instructions](../../gemini/README.md) describe the separate fixture-enabled replay.
