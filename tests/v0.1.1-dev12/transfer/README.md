# MONO transfer and timbre controls for dev12

[Measured results](../../../validation/v0.1.1-dev12/transfer/README.md) · [Multi-turn and boundary specifications](../../v0.1.1-dev11/transfer/README.md) · [Earlier movement panels](../../v0.1.1-dev10/transfer/README.md)

## Audit an existing result

From the Dev root, run the following with Python 3.10 or newer. The verifier uses only the standard library. It checks build identities, baseline tags, matched stream records, overlap, change counts and recomputed totals. It accepts the validation directory as its first argument.

~~~bash
python3 tests/v0.1.1-dev12/transfer/verify.py validation/v0.1.1-dev12/transfer
~~~

## Reproduce the experiment

A native run requires Bash, Python 3.10+, NumPy, SciPy, SoundFile, g++ with C++17 support, the expanded audio bank and the versioned native builds used for the comparison. Use the published compiler and build settings to reproduce executable hashes. Set the variables documented in the dev11 transfer instructions. They include APP9 through APP11, CORE6, CORE9 through CORE11, AUDIO, PRIMARY, WORK and OUT. PRIMARY is the dev9 primary movement scratch directory. Add APP12 and CORE12 for the candidate. Point WORK and OUT at fresh writable directories. The following commands run from the Dev root.

~~~bash
export JOBS=2
R=tests/v0.1.1-dev12/transfer/replay.sh
bash "$R" baseline
bash "$R" timbre boundary series authenticate
bash "$R" relative directions crests candidate score levels verify posthoc report
~~~

The same runner accepts all stages in one call with no arguments. A cold run reconstructs the reference series and boundary captures and the dev9 reference slots of the older drivers. CACHE10 can point to a complete final dev10 transfer scratch root to reuse the historical reference. CACHE11 can point to the final dev11 scratch root containing series and boundary captures. The recorded experiment used both caches. The baseline stage regenerates the calendar and boundary inputs, matches captured inputs, build records and callback hashes to archived versions, and rescores both releases. It renders and plays the new timbre clips in both builds.

The candidate replays all four panels. The oldest runner stores the new build in a temporary second slot called dev10. The export step checks this slot against CORE12 and matches every earlier reference key, input and output hash to the existing comparison. The final tables explicitly name dev10, dev11 and dev12. The paired effects use the dev9 guide and its native streams, which matched dev10 and dev11 throughout the legacy battery. The multi-turn and boundary panels retain that same fixed dev9 guide for branch-level comparisons. Their signed measurements use both moving branches from the build under test.

## Independent pitch and timbre manipulations

The new calendar uses six source recordings in each of eight families. Eligible files have at least 1,198 ms after onset, MIDI 27–106, an absolute reference deviation below 25 cents and no review flag. Source hashes exclude the 336 recordings covered by the primary movement, signed, short reversal, long reversal and multiple-turn calendars. A deterministic selection favors diverse instrument kinds and register bands. The overlap audit also compares the chosen hashes against older playback panels. A single recording can supply multiple settings. Results from separate settings are correlated.

Each input has one of eight A4 values from 390 to 490 Hz, an additional detuning between −50.3 and +50.3 cents, a partial-hop start, a 44.1 or 48 kHz clock and the microphone gain path. The primary pitch adjustment begins 480 ms after onset, lasts 65 or 175 ms, and has magnitude 0.25, 1, 2, 5, 10 or 20 cents. The recording clock follows the integrated instantaneous frequency ratio, with the same antialiasing, interpolation and sample coordinates used in the previous multi-turn generator. Each recording contributes a stationary control and both signs of the same pitch adjustment. All three branches also run with the timbre envelope, in each of Standard, Pro Strong and Basic. This produces 48 × 3 × 2 × 3 = 864 native streams per build.

The timbre envelope crossfades from the input to a centered shelf over 399–620 ms using a raised cosine. The shelf attenuates either high or low frequencies. Its kernel starts with a 241-tap windowed low-pass filter around 2.5 times the nominal fundamental, limited to 0.012–0.32 times sample rate. Autocorrelation centers the 481-tap response and removes group delay. The selected band retains a gain of 0.22. Each kernel is checked for symmetry, negligible imaginary response and nonnegative gain. The control has no imposed pitch shift. Natural pitch drift, attack shape, amplitude changes, envelope sidebands and the tuner's gain processing still affect measurements. This test models changes in relative spectral energy during tuning.

## Interpreting the columns

The relative error uses observations at corresponding source positions. It subtracts the imposed cents trajectory before interpolation and accepts tracked readings within 50 cents of that trajectory on the detuned grid. Windows are 0–100 ms, 100–240 ms and 240–410 ms from turn onset. The last window includes settling even for the longer ramps.

- **flat** and **shelf** measure half the difference between positive and negative residuals for that coloration.
- **shelf_only** measures the difference in the two stationary-control readings at the same time.
- **interaction** measures the signed shelf response minus the signed flat response. It requires both moving signs and both colors at the same source position.

The summary uses absolute values after differencing. The denominators are common valid callbacks across the builds under comparison. Scheduled and per-build valid counts are preserved. The pre-candidate tables use the two baselines, while final results intersect all three builds. The error measures relative tracking of an imposed change. It cannot establish the absolute pitch or intended note of a recorded performance.

The unchanged series and boundary schedules retain their original time windows and target rules. The boundary support, steps, controls and offline spectral comparisons now require common data in dev10, dev11 and dev12. In coverage tables a changed stream compares each build with dev11. In step tables the fields marked new and gone compare dev12 with the named baseline.

For any changed series callbacks, the neighbors table shows the adjacent pitch steps on both sides. It applies the same target, 50-cent and 0–240 ms criteria as the branch-level step counts. Blanks indicate unavailable or out-of-window steps. Each row represents a single changed callback and adjacent steps can appear in more than one row.

The legacy change list records each stream with a different digest. The trace coverage table identifies the comparison format available in scratch. The callback detail records pitch differences in cents, both target values, a detection change indicator and a harmonic change indicator where available. The full harmonic probe supplies four independent channels. Earlier drivers may only supply numeric pitch and target. A blank indicator means the measurement was unavailable.

For the final 648 offset replays, the original native driver checks all non-pitch columns for equality. Its compact edit table omits the absolute target, so both target fields are blank on these rows. The offset report keeps the original dry9 label for the frozen reference guide and labels the two engines dev11 and dev12. The dev9 native outputs on this panel matched the archived dev10 and dev11 streams exactly. The same equivalence holds for the earlier mirrored controls.
