# Transfer tests for 0.1.1-dev10

The transfer suite contains 14,472 native replay pairs. The signed ramp experiment contributes 2,016 pairs, including dry controls. All prior transfer panels retain their original playback and scoring coordinates. A stream is a fresh native run. Settings, directions, recordings and callback offsets repeat across tests.

## Reproduction

Run from the Dev root with Bash, the reference g++ toolchain, Python 3.10 or newer, NumPy, SciPy, SoundFile and the expanded audio bank. Supply the dev9 and dev10 project roots and native archives built with compatible public headers. CORE6 anchors the alignment screen. PRIMARY contains dev9 long/inputs.csv from the main movement panel. Use clean work and output directories. Preserve the archived validation tables used by the checks.

~~~bash
export APP9=/path/to/dev9/InstrumentTuner110_Android
export APP10=/path/to/dev10/InstrumentTuner110_Android
export CORE6=/path/to/dev6/native/core.a
export CORE9=/path/to/dev9/native/core.a
export CORE10=/path/to/dev10/native/core.a
export PRIMARY=/path/to/dev9/panel
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export WORK=/path/to/empty/transfer-scratch
export OUT=/path/to/empty/transfer-results
export JOBS=2
R=tests/v0.1.1-dev10/transfer/replay.sh
bash "$R" baseline-crests directions-base relative-base base
bash "$R" relative crests directions candidate score levels verify posthoc
~~~

The no-argument command runs all stages. To isolate the new experiment, run only relative-base and relative. A fresh run generates PCM, public callback captures, executables, and temporary diagnostic probes under WORK. Only reports and manifests belong in OUT. Change-only tables are absent when there are no changes.

For the published run, freeze.py checked the prior dev9 queue against 12,312 archived stream identities before reuse. A cold replay uses the commands above. The optional cache inventory needs the previous scratch tree as its first argument and a report directory as its second. The plateau and gain checks rerun dev9 directly. verify.py compares reference stream digests, aggregate counts and build identities. Archived binary hashes require the original compiler and settings.

## New signed ramps

The roster is selected before testing dev10. Each of eight instrument families contributes six development and six reserve recordings. The reserve split is held back from choosing engine parameters. The 96 original file hashes are unique and disjoint from the main dev9 movement panel. Selection filters out review flags, absolute catalog offsets of 25 cents or more and excerpts with less than 1,198 ms of usable audio. The deterministic ranking favors files outside prior panels and spreads instrument kinds, bands and sources. The prior and older columns document reuse in earlier experiments. The wider bank has already been tested.

Each recording has three distinct movement sizes. A 240 ms linear ramp from 160 to 400 ms changes playback speed in cents. After 400 ms the displacement stays constant through 1 s. A longer dry pass through 1.035 s supports source-time interpolation on the faster positive track. The computer integrates the instantaneous speed, resamples the recording at that source clock after low-pass filtering and applies identical rendering to the control at zero displacement. The imposed change is known. Natural timbre evolution and source pitch drift remain in the recording.

| Factor | Schedule |
|---|---|
| Displacements in cents | Both signs of 0.25, 0.5, 1, 2, 3, 5, 10, 20, 35, 50 and 70 |
| A4 in Hz | 390, 415, 432, 437.6, 440, 442, 463.3 and 490 |
| Offset in cents | −50.3, −49.7, −23.1, −8.7, +11.6, +34.5, +49.7 and +50.3 |
| Sample rate and initial alignment | 44.1 or 48 kHz, 27 possible fractions of the nominal hop |
| Modes | Pro Standard and Pro Strong at −66 dBFS, Basic Strong at −68 dBFS |
| Input models | Mic at −42 dB with simulated gain, direct at −18 dB using the mic profile with gain bypassed, pickup at −18 dB with gain bypassed and pickup profile |

Each family and split includes every size, two recordings per input type and three per sample rate. Each split covers all 66 size × input × rate combinations at least once. All three modes run per trajectory with the same PCM and starting offset. Source, reference pitch, route and rate are linked, so differences between the route groups alone cannot establish a route effect. The host model excludes phone acoustics, hardware gain changes and UI polling.

## Two complementary scores

**Signed contrast.** Each arm has a residual equal to its reported cents relative to the starting grid minus the exact imposed movement. Interpolate the two residuals separately onto the unshifted source-time grid from dev9 dry callbacks. Use half the positive arm residual minus half the negative arm residual. This reduces shared drift and constant pitch bias. A negative value indicates an undersized response, while shared errors can cancel. This measure does not establish absolute tuning accuracy. The dry pitch itself is absent from this calculation.

- The full source-time window covers 160 to 960 ms, with the upper edge excluded. The late window begins at 500 ms, approximately 100 ms after the stop. Both interpolated arms must be valid. Unsupported callbacks and residuals outside ±50 cents break interpolation.
- The wider ±100-cent screen in sensitivity.py checks whether the main screen omits slow large movements. It retains the original score and reports the intersection of valid time points for both builds. Individual contributions, support gains and losses, and changes larger than 0.1 cent are included. A larger band can admit unrelated pitches.

**Fixed dry guide.** For each signed movement, interpolate the matching dev9 dry pitch at the integrated source position. Add the imposed movement to this guide. Score each build against that same trajectory on its native callback times from 160 ms to just before 1 s. Late scoring begins at 500 ms. Require a dry guide within 50 cents of the starting grid and a reported pitch within 50 cents of the moving grid. Report blanks and out-of-band readings separately. Errors in the dry guide affect this score.

- Halfway means the first valid signed crossing of half the prescribed displacement. Delay starts at the true 280 ms midpoint and is conditional on a crossing. Early crossings can have negative delay.
- Strict arrival requires three consecutive valid callbacks at or after the 400 ms stop within the smaller of 1 cent and one quarter of the displacement. The time stamp is the confirming callback. Eligibility requires three consecutive valid callbacks thereafter. A departure needs three consecutive valid readings outside the strict tolerance. Terminal success requires all final three scheduled callbacks inside it.
- These departure counts have a separate denominator from the main long movement experiment. Avoid pooling them. The baseline tables are generated before dev10 comparison and checked against the recomputed dev9 results.

## Previous panels

See the [dev9 protocol](../../v0.1.1-dev9/transfer/README.md) for signed turns, pauses, crossing thresholds, common deadlines, alignment sensitivity, schedules, microphone gain and previous trajectory definitions. The current pair is dev9 and dev10. Historical scorer slots reflect/dev5 and reflect/dev6 map to dev9 and dev10, respectively. The mirror panel retains its historical movement guide and the alignment screen retains the dev6 dry guide. The short and long-pause checks use dev9 dry and offline partial guides. The gain probe compiles instrumented copies in scratch and must reproduce the original dev10 public stream bytes.

## Paired effects

The final verify stage runs effects.py on single-guide rows and exports paired-effects.csv. This file separates favorable and unfavorable movements. Each comparison uses the fixed guide, or dev9 dry for direction changes and signed ramps. The schedules include the first 0.5 s of follow-up only. Arms denote movement types, pause lengths in milliseconds or the split within the new experiment. Rows with absent values on both sides are omitted. Counts labelled gained and lost refer to observations available for one build only, particularly measured crossing and arrival times. Lower and higher count changes among shared rows. For error totals and delays a lower value is generally better. For successful arrivals and coverage a higher value is generally better. Delay sums apply to matched observations only. Do not sum across panels with shared material.

## Post-hoc start offsets

The mirror replay identified changes on one trumpet and one oboe with vibrato. The posthoc stage replays these two files at 27 fractions of a nominal hop at their assigned sample rates. It includes the original offset, each mirrored 1-cent slow, quick and reversing movement, and a dry pass in every mode. These 648 pairs include 24 repeated original streams whose PCM and callback hashes must agree with the mirror panel. The 624 added alignments are exploratory repeats of two known files. They are reported outside the 14,472 primary transfer comparisons.

The fixed guide for each new offset uses the corresponding dev9 dry trace. A second guide uses offline partial estimates. For the dry pass only the latter is scored to avoid a trivially perfect dev9 score. MAE covers common supported readings from 180 ms to 1.136 s after the onset. The arrival and retention tests use the historical half-second window starting 100 ms after the last movement, with a 0.25-cent strict tolerance. The one-cent hold statistic requires at least 90% of that window and the final three readings inside ±1 cent. Adjacent steps use consecutive tracked reports on the same target. Each guide row contains the same step counts, so take one row per setting when adding them.

For the own-guide sensitivity check, own_offsets.py replays a dev10 movement only if the matched dry stream differs from dev9. Its PCM and callback hashes must match the 27-offset screen. Identical dry guides yield identical scores and are retained directly. The dev9 score always uses its own dry guide. verify_offsets.py checks core digests, changed samples, repeated guide identities and the summary counts. The initial candidate, stored separately in the results, motivated this diagnostic. The final candidate uses the same files and offsets.

To reproduce the candidate comparison after a complete run, use the supplied initial summary and the new output tree as inputs.

~~~bash
python3 tests/v0.1.1-dev10/transfer/candidates.py validation/v0.1.1-dev10/transfer/initial "$OUT"
~~~

The initial candidate omitted the 144 gain stress pairs. This comparison uses the 14,328 shared tests and the two 648-stream offset screens. Identical dev9 output hashes identify unchanged streams in both runs. The offset study contains 24 repeated mirror streams. It must be counted separately.
