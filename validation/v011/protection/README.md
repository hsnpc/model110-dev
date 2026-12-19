# v0.0.11 MONO tuning, beat minima and prior recordings

[Reproduction and definitions](../../../tests/release11/protection/README.md) · [Numerical summary](summary.json) · [Build identities](run.json)

The controlled motion and stationary-beat frame tables match v0.0.10. The continuous Standard replay of an earlier chromaharp recording showed a one-hop increase on one fine step and a larger excursion near amplitude dips. See the field section for the measured trade-offs.

## Controlled motion

The 546 primary runs, 60 two-source holdout runs, 32 overlap runs and 738 recorded-instrument trajectories produced matching decompressed frame tables in both builds. The first two trace sets include all four strobe bands. These comparisons cover the exported precision and the host engine.

| Primary metric | v0.0.10 | v0.0.11 |
|---|---:|---:|
| Acquired before 500 ms | 536/546 | 536/546 |
| Median time to first qualifying frame | 119.67 ms | 119.67 ms |
| Missing / beyond 50 cents / beyond 200 cents after 650 ms | 2 / 192 / 0 | 2 / 192 / 0 |
| Sustained midpoint crossings | 366/416 | 366/416 |
| Median MIC midpoint delay, Standard / Strong | 91 / 91 ms | 91 / 91 ms |
| Settled to one cent | 365/416 | 365/416 |
| Median settlement delay, successes | 69.33 ms | 69.33 ms |
| Median maximum overshoot, eligible turns | 0.00 cents | 0.00 cents |
| Reversals with sustained crossing / one-cent settlement | 58 / 56 of 60 | 58 / 56 of 60 |
| Pickup turns settled to one cent | 36/36 | 36/36 |
| Overlap successor acquired | 28/32 | 28/32 |
| Overlap missing / large mismatch frames | 0 / 288 | 0 / 288 |

The [trial pairs](motion/synthetic/paired.csv) include each turn's overshoot and latency. The [overlap panel](motion/overlap/paired.csv) still exposes errors on simultaneous decaying pitches. The [four strobe bands](motion/synthetic/ring-paired.csv) had no changes in tracking, phase, pitch or confidence across 73,710 primary and 8,100 holdout frames. For primary trials, the median of eligible per-trial band phase-error 95th percentiles was 0.0256 radians in each version. This statistic excludes ambiguous mixtures and troughs according to the legacy scorer. The direct comparison of logged values at minima includes them.

## Stationary signals and troughs

| Diagnostic | v0.0.10 | v0.0.11 |
|---|---:|---:|
| Fixed pitch at AM troughs, missing or over 5 cents | 0/2,948 | 0/2,948 |
| Same troughs, over 1 cent, Standard / Strong | 96 / 97 | 96 / 97 |
| Two fixed pitches, >0.5 cents outside the physical interval at troughs, Standard | 51/513 | 51/513 |
| Same metric, Strong | 35/513 | 35/513 |
| Largest trough excursion beyond the interval, Standard / Strong | 16.96 / 18.83 cents | 16.96 / 18.83 cents |
| Outside the interval by >0.5 cents over all late frames, Standard / Strong | 324 / 239 | 324 / 239 |
| Separate stationary dominant-third stress, high / missing frames | 18 / 0 of 2,560 | 18 / 0 of 2,560 |
| Dominant-third stress at stationary minima, high / missing | 8 / 0 of 1,096 | 8 / 0 of 1,096 |
| Dominant-third stress during turn trials, high / missing | 0 / 0 of 2,560 | 0 / 0 of 2,560 |

The [two-source holdout](motion/beat-holdout/physical_bounds.csv) keeps both frequencies fixed. Its excursions reflect a real remaining risk of apparent pitch motion at a minimum. The [dominant-third stress](beat3/comparison.json) is a separate test with its own envelope threshold. The host tests read published pitch and bands without observing the physical tuning mechanism.

## Recorded instruments with imposed pitch trajectories

The [paired trajectory results](motion/recorded/paired-summary.csv) cover 82 source recordings, eight instrument families and 23,616 post-motion frames. The [strict response measures](motion/recorded/response-summary.csv) use matched controls. Results include 386 C6–C8 trajectories. These controlled modifications do not reproduce every behavior of a peg or string.

| Metric | v0.0.10 | v0.0.11 |
|---|---:|---:|
| Missing / wrong / octave frames | 2,720 / 1,249 / 212 | 2,720 / 1,249 / 212 |
| Three-frame midpoint crossings | 499/738 | 499/738 |
| Median / 90th percentile midpoint delay | 162.62 / 338.17 ms | 162.62 / 338.17 ms |
| One-cent / strict settlement | 410 / 384 of 738 | 410 / 384 of 738 |
| Median strict settlement delay | 223.81 ms | 223.81 ms |
| Fine trajectories, strict settlement | 96/164 | 96/164 |
| C6–C8 trajectories, strict settlement | 170/386 | 170/386 |

## Earlier phone recordings

[Six continuous replays](motion/field/summary.json) use 45,393 native frames per mode. The [Standard](motion/field/standard/event-summary.csv) and [Strong](motion/field/strong/event-summary.csv) tables count 428 high-confidence attack windows on three recordings. Three more recordings supply tuning sweeps and beat-like dips. The seventh clip, [chromaharp 89](field89/roles.csv), has 898 annotated frames per mode in its own replay. The historical screen samples describe the original videos.

| Diagnostic | Standard, v0.0.10 → v0.0.11 | Strong, v0.0.10 → v0.0.11 |
|---|---:|---:|
| Acquired anchors out of 428 | 373 → 373 | 374 → 374 |
| Piano C6–E7 out of 93 | 90 → 90 | 90 → 90 |
| Piano F7–C8 out of 99 | 78 → 78 | 80 → 80 |
| Chromaharp 88 peak MONO excursion at observed dips, cents | 5.516 → 7.257 | 3.090 → 3.090 |
| Chromaharp 89, off by more than 50 cents | 126 → 126 | 56 → 56 |
| Chromaharp 89, missing | 119 → 119 | 102 → 102 |

All previous attack hits and first-match times were preserved. In clip 85 a single Standard B7 reading near 31.516 s replaced a missing result. It falls within overlapping windows for the C8 and B7 descents. The three-frame criterion still marks both attacks as misses. Unique correctly anchored frames in Standard increased by one. The [Standard](motion/field/standard/guitar-crossings.csv) and [Strong](motion/field/strong/guitar-crossings.csv) guitar threshold times did not change. Across all six earlier recordings Standard lost 187 previously active frames and gained 110. Strong gained six without losing any.

**One fine step was slower in the continuous Standard chromaharp replay.** In clip 88, the three [fine-step midpoint delays](motion/field/standard/fine-steps.csv) changed from 339, 131 and 254 ms to 363, 131 and 254 ms. The first step took one additional hop, with no missing frame in any of the three windows. Absolute step-size errors changed from 0.439, 0.067 and 0.876 cents to 0.390, 0.060 and 0.887 cents. Strong retained the earlier 172, 155 and 254 ms delays. The [middle downward sweep](motion/field/standard/ramp-summary.csv) went from 12 to 11 of 14 reference points within 50 cents, while its 95th percentile absolute error dropped from 1,324.4 to 78.1 cents. Those point counts include only the fixed coarse acoustic references.

The [beat-like interval](motion/field/standard/beat-candidate.csv) retained all 52 MONO valley frames. The Standard peak deviation increased by 1.741 cents, from 5.516 to 7.257 cents. The span between the 10th and 90th percentiles over the full interval grew from 4.385 to 6.850 cents. These deviations are relative to the replay's own median. The causes of these dips are uncertain. The known stationary controls above remain unchanged.

The first Standard difference in clip 88 occurred at 87.8625 s, with a reading of 91.46 Hz in place of 1,151.44 Hz. In a post hoc review of [87.86, 88.50) s the four readings above 1 kHz and four missing readings disappeared. Spectral energy near 92, 183, 368 and 462 Hz supports the lower note, although this interval has no fixed onset label. Each clip plays continuously. A change early in a clip can affect later tracker state. The [changed intervals](motion/field/changed-intervals.csv) list sample-aligned observations, including changes outside all annotated windows. A lost or gained active frame alone does not establish whether a real note was lost or recovered.

The [seventh recording](field89/paired.csv) retained every annotated frame's classification in both modes. In the 98.48–99.28 s one-third window Standard retains 32 of 34 readings within 50 cents of 124.2 Hz and Strong retains 28. This window exposed a regression in an experimental rule for one-third pitch candidates. The final engine excludes that rule. Over the [entire recording](field89/whole.csv), Standard gained 15 active frames and Strong retained all existing active flags. The numerical band records changed at 44 annotated frames in Standard and one in Strong.

## Harmonic selection, bass and output

| Acquisitions | v0.0.10 | v0.0.11 |
|---|---:|---:|
| Third-partial controls, same string / new upper | 96/96 · 48/48 | 96/96 · 48/48 |
| Reserved third-partial controls, same string / new upper | 48/48 · 45/48 | 48/48 · 45/48 |
| Main bass controls, lower / upper | 28/64 · 32/32 | 28/64 · 32/32 |
| Additional bass entries | 32/48 | 32/48 |

All 240 third-partial cases and 144 generated bass cases match the full logged output digests. Both 32-case beat-stress groups retain the same scored rows. All 1,376 output probe frames match at logged precision.

The [main third-partial](thirds/main/changes.csv), [reserved third-partial](thirds/holdout/changes.csv), [bass](bass/v011.csv) and [entry](bass/entry-v011.csv) panels report individual misses and gaps. The two clip 89 rows in the bass file are omitted from these totals. [Output checks](output/comparison.json) cover 344 frames each for live A4 changes, manual lock, presets and pickup, with 616 repeatable pre-mute reset comparisons per build. All comparisons run on native host code. They do not measure on-device audio capture, rendering or thermal behavior.
