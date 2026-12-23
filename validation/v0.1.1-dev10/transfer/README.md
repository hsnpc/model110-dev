# Transfer results for 0.1.1-dev10

All 14,472 primary stream pairs matched byte for byte, including 144 gain checks. Across 298 rows of paired outcome statistics there were no gains or losses in this transfer suite. The additional 648 alignment comparisons also matched. The main long-turn comparison and the broader note-detection tests use separate inputs and denominators.

[Reproduction and definitions](../../../tests/v0.1.1-dev10/transfer/README.md) · [Matched output counts by cohort](coverage.csv) · [Paired outcomes](paired-effects.csv) · [Baseline inventory](dev9-inventory.csv)

The retained core uses SHA-256 3fcc3a601e746994f1e99265342880e37a5f792c2303e9b0dbb4ae26538cfba7. The frozen dev9 core uses 7449233704fa8d453c921a565550adb60520e7fee7ed590c45eff9a4a1875d87. The suite verified the prior dev9 queue against archived public stream digests. The signed ramps were recorded anew for both builds. The plateau and gain checks also reran dev9. All outputs in the primary comparison belong to native host replays. These stream hashes cover the callback fields emitted by each runner. They do not establish identical internal state or identical behavior on a microphone in a room.

## Previous movement tests

The [mirror panel](mirrored-summary.csv) repeats five inverted movements on the 96 main recordings. Its 1,440 movements had 854 strict arrivals, 818 eligible follow-ups and 178 departures in each build. The [schedule panel](schedules.csv) includes 32 slots in each of eight schedules. Against the dev9 dry guide, the 768 plain turns with 0.5 s of follow-up had 53 departures. Results for longer windows, shaped envelopes and partial guides stay separate. The [recorder panel](recorders/summary.csv) had 85 departures in 340 eligible fixed-guide trials. The [harp and ocarina check](sources/summary.csv) includes 792 streams on 22 recordings.

The [historical replay](historical/comparison.csv) contains 147 schedule entries and six paths in each of three modes. The [beat-minimum checks](historical/minimum-summary.csv) show identical excursion counts, one on the frozen group and seven on the reed group. Both builds retain the same coverage gaps. These are correlated controls and repeated settings. The main long-turn metric has a different guide and roster.

## New relative-pitch check

All [2,016 stream pairs](relative/streams.csv.gz) had identical public output bytes, including all 1,728 signed movements and 288 dry controls. This panel found neither a gain nor a regression on these trajectories. The result includes all 48 reserve recordings. There are [96 distinct upstream recordings](relative/plan.csv) across eight families and 46 instrument labels. None share a source hash with the main long movement panel. Of the 96, 24 appear on at least one of the specified older rosters. Repeated modes, sizes and directions are correlated.

[Signed contrast](relative/contrast.csv) estimates response to opposite shifts at matched source times. Each per-arm residual is measured relative to its imposed movement. Half the difference reduces shared source drift. A common bias could cancel. All errors in this section are in cents.

| Recordings | Signed pairs | Valid / scheduled instants | Mean absolute error | Late mean absolute error |
|---|---:|---:|---:|---:|
| Development | 432 | 11,239 / 14,499 | 3.78333 | 1.59493 |
| Reserve | 432 | 10,320 / 14,508 | 3.96418 | 1.68513 |
| Combined | 864 | 21,559 / 29,007 | 3.86990 | 1.63841 |

The late window starts at 500 ms on the source clock. The normal score admits each arm within ±50 cents of the moving nominal grid. This can exclude a slow response to a 70-cent shift. The [±100-cent sensitivity check](relative/sensitivity.csv) retains 22,130 instants and raises the full-window mean absolute error to 4.66457. Its late error is 2.18116 across 12,519 instants, compared with 12,348 in the main screen. Either screen gives identical support and errors across versions.

[Individual movements](relative/summary.csv) use the frozen dev9 dry guide at the integrated source position. Missing pitch and coarse deviations are counted independently of guide support. A departure requires an arrival and a later valid follow-up. Compare these counts only within this panel.

| Recordings | Movements | Midpoint seen | Strict arrival | Departures / eligible | Final three in tolerance |
|---|---:|---:|---:|---:|---:|
| Development | 864 | 670 | 514 | 93 / 508 | 401 |
| Reserve | 864 | 604 | 450 | 99 / 436 | 351 |
| Combined | 1,728 | 1,274 | 964 | 192 / 944 | 752 |

The combined midpoint delay was 145.625 ms among observed crossings. Median arrival delay after the stop was 211.769 ms among successful arrivals. Of 60,912 scheduled callbacks from 160 ms to just before 1 s, 46,405 had dry-guide support and 45,507 were valid for error scoring. There were 10,721 unvoiced and 3,535 out-of-band callbacks across the full schedule. The latter include sustained lag and natural pitch deviation. Neither count is a verified number of missed notes or false locks. In the main comparison the native inputs model mic gain, direct input and pickup settings. Actual hardware and live tuning remain separate checks.

## Direction changes and alignment

All 1,008 short-pause and 720 long-pause outputs matched byte for byte. The retained candidate leaves the horn callback from the initial experiment unchanged from dev9.

| Fixed dev9 dry reference | Movements | First midpoint | Return midpoint | Median return delay, ms | Departures / eligible |
|---|---:|---:|---:|---:|---:|
| [Short pauses](directions/summary.csv) | 864 | 681 | 563 | 140.792 | 18 / 285 |
| [Longer pauses](long-pause/summary.csv) | 576 | 458 | 370 | 124.176 | 20 / 191 |

Neither the [short](directions/thresholds.csv) nor [extended](long-pause/thresholds.csv) checks found a different crossing at 25%, 50%, or 75%, using one or two confirming callbacks. The [matched 160 ms](directions/equal-time.csv) observation window and its [extended counterpart](long-pause/equal-time.csv) also yielded identical outcomes. Delays are conditional on observing a crossing.

All [1,296 alignment streams](crest-hashes.csv.gz) on ocarina A5 and chromatic harmonica C6 matched byte for byte between dev9 and dev10. These checks include 27 starts at each sample rate on dry, turn, vibrato and turning vibrato paths. The three entries in [crest-changes.csv](crest-changes.csv) compare with a historical dev6 control and are shared by both builds.

## Why the initial candidate was dropped

The [initial run](initial/README.md) changed eleven outputs across four files, including a transient error on oboe. It reduced a horn error and improved one mirrored trumpet reversal in two modes. The [candidate comparison](candidate-comparison.csv) shows that the retained build reverted all eleven to the corresponding dev9 outputs. It gives up these small gains as well.

The [27-offset check](reflected-offsets/summary.csv) was added after observing the initial candidate on trumpet and oboe. The same 648 inputs were then rerun with the retained build, including 24 repeats of the original mirror offsets. These are separate from the primary counts. All 110 streams affected on the initial candidate returned to dev9 output. There were no remaining differences at any tested offset. The [offset comparison](candidate-offsets.csv) records which outputs changed in either experiment. The [own-dry sensitivity check](reflected-offsets/own-summary.csv) helps separate changes in the unshifted performance from errors that depend on the imposed movement. The reserve split and additional offsets test these recorded trajectories only.
