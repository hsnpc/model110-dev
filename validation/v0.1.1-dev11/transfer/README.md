# MONO transfer checks for dev11

[Playback and audit instructions](../../../tests/v0.1.1-dev11/transfer/README.md) · [Native builds](series/builds.csv) · [Rules used in the earlier transfer suite](../../../tests/v0.1.1-dev10/transfer/README.md)

All comparisons use the same PCM, callback alignment and settings within a trial. New schedules have fresh dev9, dev10 and dev11 captures. The earlier panel uses archived dev9 and dev10 outputs and a fresh dev11 capture. Each comparison uses the complete native stream recorded by its own driver. A stream is one run with a fresh tuner. Repeated modes, positions and adjustments on the same recording are correlated. Do not add the departure counts in this report to the main long-turn panel.

## Multiple turns on 96 additional recordings

The [schedule](series/plan.csv) contains 12 recordings in each of eight families, across 54 instrument labels. File hashes are disjoint from the previous 96-file signed ramp panel and the 96-file main movement panel. Each recording has one schedule at nominal octave and another one octave lower. Every schedule has two to five successive turns, followed through the final adjustment in three modes with signed and control branches. Last-turn magnitudes range from 0.5 to 20 cents with gaps from 50 to 1,000 ms.

The [1,728 native replays](series/coverage.csv) gave identical public readings in all three builds for 113,940 callbacks. Pitch, detection, target and all four harmonic traces matched. These identical results provide a regression control. They do not show an improvement across all families.

| Family | Paired samples supported / scheduled | MAE at 0–100 ms, cents | MAE at 100–240 ms, cents |
|---|---:|---:|---:|
| Bowed | 696 / 726 | 3.994 | 4.435 |
| Brass | 617 / 729 | 3.689 | 2.769 |
| Free reed | 726 / 726 | 3.495 | 1.665 |
| Organ | 475 / 723 | 4.448 | 4.434 |
| Piano | 483 / 720 | 3.059 | 3.610 |
| Pitched percussion | 237 / 723 | 3.929 | 4.221 |
| Plucked | 459 / 723 | 4.734 | 4.981 |
| Woodwind | 720 / 726 | 3.854 | 2.431 |
| All | 4,413 / 5,796 | 3.859 | 3.376 |

The [paired contrast](series/contrast.csv) follows both signs at the same source times. Each family has 72 pairs. Timing starts with the final turn. There are 1,847 supported early samples and 2,566 supported late samples. Of the latter, 488 exceed five cents. Unequal support, movement size, source drift, decay, overlap with earlier turns and settings limit comparisons between families. In particular, few paired samples survive for pitched percussion.

The [individual movements](series/summary.csv) include 576 continuing and 576 reversing adjustments. A midpoint was confirmed within 240 ms in 254 and 259 movements respectively. The median confirmation time among all 513 crossings was 168.54 ms. Of 496 strict arrivals, 380 had sufficient follow-up and 33 left tolerance again. The two directions contributed 13 / 184 and 20 / 196 departures. The last three callbacks were in tolerance for 228 movements.

Of 8,827 qualifying adjacent same-target numeric readings, 227 moved by more than five cents. A total of 410 moved by more than one cent against the imposed direction. Of 4,639 qualifying ring movements, 708 moved against the numeric reading. These diagnostic counts include natural fluctuations, other turns and real partial motion. They cannot be interpreted as that many wrong notes.

## Signed ramps and reversals from earlier versions

These native outputs matched for dev9, dev10 and dev11.

| Panel | Streams per build | Movements | Confirmed midpoint | Return midpoint | Median return delay, ms | Departures / eligible |
|---|---:|---:|---:|---:|---:|---:|
| [Signed ramps](legacy/relative/summary.csv) | 2,016 | 1,728 | 1,274 | — | — | 192 / 944 |
| [Short pauses](legacy/directions/summary.csv) | 1,008 | 864 | 681 | 563 | 140.79 | 18 / 285 |
| [Longer pauses](legacy/long-pause/summary.csv) | 720 | 576 | 458 | 370 | 124.18 | 20 / 191 |

The [signed ramp contrast](legacy/relative/contrast.csv) includes 864 pairs on a separate 96-file roster. MAE was 3.86990 cents overall and 1.63841 cents late on 21,559 and 12,348 supported comparisons, respectively. This test uses a 240 ms ramp, starts late scoring at 500 ms on the source clock and covers changes up to 70 cents. The median midpoint time was 145.625 ms among 1,274 confirmed movements. Short and long pauses use the frozen dev9 dry guide.

## Focused repeats and endings on the two affected recordings

This [1,296-run check](boundary/coverage.csv) uses two recordings, 72 derived waveforms, three modes and six reference settings per instrument. It contains 864 moving and 432 control streams. The reference setting changes the target grid while holding PCM fixed. No detection, target or harmonic trace changed across 93,960 callbacks. The [direct comparison](boundary/direct-summary.csv) found numeric pitch changes on 1,877 callbacks in 309 accordion streams and 132 callbacks in 132 harp streams between dev10 and dev11. Results here have limited generality because many runs share each recording and these cases were studied while tuning the change.

| Same-time comparison | dev9 | dev10 | dev11 |
|---|---:|---:|---:|
| Accordion, paired MAE at 0–100 ms, 864 samples | 2.361 c | 2.556 c | 2.211 c |
| Accordion, paired MAE at 100–240 ms, 918 samples | 4.108 c | 4.309 c | 2.964 c |
| Accordion, late errors over 5 cents | 161 | 191 | 58 |
| Accordion, steps opposing the turn by over 1 cent / 3,552 | 94 | 145 | 25 |
| Accordion, steps over 5 cents / 3,552 | 52 | 103 | 52 |
| Accordion, ending steps over 5 cents / 1,271 | 41 | 53 | 32 |
| Accordion, control ending steps over 5 cents / 648 | 4 | 73 | 4 |
| Harp, paired MAE at 0–100 ms, 810 samples | 3.535 c | 3.487 c | 3.487 c |
| Harp, paired MAE at 100–240 ms, 648 samples | 5.747 c | 5.747 c | 5.747 c |
| Harp, late errors over 5 cents | 324 | 324 | 324 |
| Harp, steps over 5 cents / 3,096 | 54 | 42 | 42 |
| Harp, extended-window steps over 5 cents / 5,148 | 126 | 90 | 90 |
| Harp, extended-window peak step | 8.489 c | 13.385 c | 11.385 c |

**Accordion E4.** The [paired movement](boundary/support-summary.csv) improved in each of the four delay groups. For late errors, 501 common samples improved by more than 0.1 cent and none worsened by that amount from dev10. The [same-target steps](boundary/steps-summary.csv) dropped by 30 and 21 at the 495 and 575 ms delays. The two shorter delays retained the same counts. Expanding the window 115 ms earlier leaves the reduction intact.

The ending window from 20 ms before to 110 ms after the clip ends includes silence, fades and an actual new note. The changed arms lost 24 large steps and gained three, all three in the 495 ms delay group. The 31.665-cent maximum remained on the new-note ending. On the [controls](boundary/controls-summary.csv), 69 large ending steps present in dev10 were absent in dev11. The end of a rendered source is a reproducible cue. It may occur at a different time than the internal estimator handoff.

**Harp G1.** Results depend on the support rule. The common late samples did not improve. The [all-supported comparison](boundary/contrast.csv) adds 12 late paired samples in the 230 ms delay group. All 12 exceeded five cents, raising the late mean from 5.747 to 5.834 cents. The all-supported movement screen also counts 12 more large steps than dev10. On the common 3,096 transitions the count stayed at 42 with no gains or losses. The largest step at the 355 ms delay increased from 2.591 to 4.591 cents even as the peak over the wider interval decreased. No movement or control exceeded a five-cent step in the ending window.

### Why the reference matters

| Moving-arm mean absolute error in cents | dev9 | dev10 | dev11 |
|---|---:|---:|---:|
| Accordion against dev9 control, 3,564 samples | 3.377 | 4.102 | 4.264 |
| Accordion against the build's control, 3,564 samples | 3.377 | 3.552 | 2.658 |
| Accordion against the offline source estimate, 2,916 samples | 14.628 | 13.697 | 12.738 |
| Harp against the offline source estimate, 2,052 samples | 8.210 | 8.171 | 8.171 |

The [fixed and within-build comparisons](boundary/summary.csv) disagree for the accordion. A shared error in both controls and movements can favor the within-build score. A change in the control itself can penalize the fixed score. The [post-hoc spectral reference](boundary/spectrum-summary.csv) was added to investigate this disagreement independently of the engine. On that reference 630 moving accordion samples improved by over 0.1 cent and 51 worsened by that amount from dev10. The control remained at 12.962 cents. The harp control improved from 7.132 to 7.110 cents while the moving score held steady.

The offline estimate is a smoothed consensus of recording partials. It can favor a different carrier and cannot adjudicate every unison or beat. It has no coverage past the final source estimate. The best-supported conclusion is a more accurate response to the imposed second movement on the accordion. Absolute pitch accuracy remains uncertain. The harp result is mixed.

## Previous transfer schedules and audit records

The [legacy coverage table](legacy/coverage.csv) separates the 14,472 existing comparisons from the 648 supplemental oboe and trumpet onset alignments in the final row. The separate 96-source multi-turn series and 1,296-run stress screen are outside those counts. Across these schedules the package contains 18,144 stream comparisons per build, including repeated settings and controls.

All 14,472 existing comparisons matched in the native driver output across dev9, dev10 and dev11. The 648 additional alignment comparisons also matched. Of 18,144 stream comparisons, only the focused repeat panel produced changes from dev10 to dev11. In particular the 2,646 historical streams included 151,026 callbacks with unchanged target, power and frequency records. The [298 effect rows](legacy/paired-effects.csv) compare dev9 with dev11 and agree with the archived dev9 and dev10 results. The expanded recorder, harp and ocarina checks have separate [recorder totals](legacy/recorders/summary.csv) and [source totals](legacy/sources/summary.csv). The earlier 96-source signed panel and both reversal panels in this report are subsets of the 14,472.

The [legacy run hashes](legacy/streams.csv.gz) retain the original key and PCM with all three version-specific output hashes. [Build records](legacy/builds.csv) cover the legacy drivers that supply archive and executable hashes. The inverted movement driver uses a temporary executable and records its input and output hashes. Its 2,016 stream identities also match the earlier run. Earlier dev9 and dev10 native results are checked against the [archived release comparison](../../v0.1.1-dev10/transfer/README.md). New multiple-adjustment and repeat checks use [a separate native probe](../../../tests/v0.1.1-dev11/transfer/panel.cpp).
