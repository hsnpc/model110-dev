# MONO transfer and reversal results for 0.1.1-dev14

[Test definitions and reproduction](../../../tests/v0.1.1-dev14/transfer/README.md) · [Baseline receipts](baseline-receipts.csv) · [Final receipts](receipts.csv) · [Pairwise changes](visibility.csv)

The evaluation used 8,856 streams per version. The 6,768 legacy dev12 and dev13 streams per build came from previously recorded native callbacks. Their hashes were recomputed and checked before analysis. A further 2,088 streams per build were rendered and played through the baseline cores. All dev14 streams used the selected native core. We count each original primary shift only in the main settling study. Repeated modes, related directions and neighboring callbacks are correlated.

## Response to a reversal

| ms | Build | Scheduled | Net valid | Opposed | Weak | Correct | Hold valid | Opposed | Weak | Correct | Hold MAE (cents) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0–100 | dev12 | 1164 | 999 | 692 | 202 | 105 | 999 | 57 | 677 | 265 | 6.224926 |
| 0–100 | dev13 | 1164 | 999 | 693 | 201 | 105 | 999 | 57 | 677 | 265 | 6.224927 |
| 0–100 | dev14 | 1164 | 999 | 693 | 201 | 105 | 999 | 57 | 677 | 265 | 6.224931 |
| 100–240 | dev12 | 1698 | 1399 | 619 | 221 | 559 | 1395 | 79 | 215 | 1101 | 10.201083 |
| 100–240 | dev13 | 1698 | 1399 | 619 | 221 | 559 | 1395 | 79 | 209 | 1107 | 10.200512 |
| 100–240 | dev14 | 1698 | 1399 | 617 | 218 | 564 | 1395 | 73 | 209 | 1113 | 10.185491 |

[Class transitions](polarity.csv) · [Changed readings](changed-readings.csv) · [Hold comparisons](hold/summary.csv)

Net motion measures how far the output has moved since the last reading before the reversal. The matched comparison subtracts a control that follows the same trajectory up to reversal and stays at that offset. The measured and requested values are oriented toward the new direction and averaged across the two signs. Samples below −0.1 cent are opposed and those above +0.1 cent are correct. The weak category includes both boundaries. Coverage is measured separately for each comparison. Four supported net readings in the 100–240 ms window lack a valid matched pair in the baseline.

## Candidate checks

| Build | Net opposed | Weak | Correct | Hold opposed | Weak | Correct | Hold MAE (cents) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dev13 | 27 | 3 | 6 | 15 | 0 | 21 | 10.213927 |
| third | 25 | 3 | 8 | 15 | 0 | 21 | 9.727719 |
| fifth | 25 | 4 | 7 | 15 | 0 | 21 | 9.811189 |
| seventh | 25 | 0 | 11 | 9 | 0 | 27 | 9.630329 |

[Candidate summaries](selection/summary.csv) · [Raw steps around the handoff](selection/arm-steps.csv.gz)

The table is limited to 36 readings from one chromatic harmonica and one muted horn at 100–240 ms. The third and fifth development builds also ran the full historical reversal screen. These are overlapping development checks. Several implementation details changed together. The seventh candidate was superseded after an independent interference test. The final build requires confirmation from the preceding window for bass reversals. Its full replay uses the same source files and input hashes. The seventh candidate had already started its reserve panel when the new guard was introduced. That change was driven by the safety finding, before the reserve results were available.

The third candidate applied the confirmed correction directly. On the reflected harmonica in Standard, its additional displacement cycled through −5, 0, −5 and 0 cents at about 152, 176, 200 and 224 ms. The resulting 4.75- and 4.88-cent rebounds were hard to see in the paired average. The fifth limited the growth of the lead and tapered it. It reduced the largest additional opposing jump on this example below 1 cent, but converted one opposed net observation to weak. The seventh candidate also capped the reacquisition correction using agreement between upper partials and the remaining lag. On the muted horn, two consecutive readings in each of the three modes changed from opposed to correct relative to the matched hold. The raw reflected output recovered about 0.8 cent toward its earlier value over the next two hops. A successful sign test can coexist with a reversal in the raw output.

## Reversal latency and raw steps

| Build | Correct | ms | Net correct | ms | Halfway | ms | Recovered / lagged | ms | Overshoot / supported |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dev12 | 213 | 110.08 | 139 | 170.03 | 74 | 207.06 | 105 / 194 | 183.25 | 3 / 1380 |
| dev13 | 214 | 110.08 | 139 | 170.03 | 74 | 207.06 | 105 / 195 | 183.25 | 3 / 1380 |
| dev14 | 217 | 110.08 | 140 | 170.03 | 74 | 207.06 | 106 / 195 | 183.25 | 3 / 1380 |

[Paired and single-arm timings](hold/speed.csv) · [Native movement](mirror/step-summary.csv) · [Native changes](mirror/step-changes.csv)

The 288 pairs use two consecutive readings to confirm each event by 240 ms. Each median covers only the events that reached confirmation. Recovered requires a prior net movement against the command followed by two correct net readings. Overshoot counts individual matched readings above the final commanded shift by more than 1 cent between the stop and 240 ms.

| ms | Build | Supported steps | Opposed >0.1c | >1c | >5c | Slides >1c | >3c | Variation (cents) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0-100 | dev12 | 2125 | 966 | 397 | 50 | 244 | 154 | 2030.33 |
| 0-100 | dev13 | 2125 | 967 | 397 | 50 | 244 | 154 | 2030.60 |
| 0-100 | dev14 | 2125 | 967 | 397 | 50 | 244 | 154 | 2030.60 |
| 100-240 | dev12 | 2913 | 370 | 68 | 15 | 52 | 23 | 2258.98 |
| 100-240 | dev13 | 2913 | 370 | 68 | 15 | 52 | 23 | 2259.24 |
| 100-240 | dev14 | 2913 | 382 | 68 | 15 | 53 | 23 | 2285.87 |
| 240-480 | dev12 | 4985 | 822 | 116 | 17 | 113 | 41 | 3528.82 |
| 240-480 | dev13 | 4985 | 822 | 116 | 17 | 113 | 41 | 3528.83 |
| 240-480 | dev14 | 4985 | 828 | 116 | 17 | 115 | 41 | 3525.49 |
| 100-480 | dev12 | 7898 | 1192 | 184 | 32 | 144 | 62 | 5787.80 |
| 100-480 | dev13 | 7898 | 1192 | 184 | 32 | 144 | 62 | 5788.08 |
| 100-480 | dev14 | 7898 | 1210 | 184 | 32 | 147 | 64 | 5811.36 |

Each step uses one raw arm on its own callback clock. A slide is the longest excursion by magnitude made up of consecutive opposite steps. The last window combines the preceding two windows and is not additive. Natural pitch fluctuations can appear in both measures.

## Continued tuning and repeated turns

| Panel | Build | Paired | Opposed | Weak | Correct | MAE (cents) | Steps against >1c | >5c | Halfway | Median ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| series | dev12 | 2566 | 145 | 542 | 1879 | 3.375400 | 412 | 68 | 513 / 1152 | 168.54 |
| series | dev13 | 2566 | 145 | 542 | 1879 | 3.375677 | 410 | 68 | 513 / 1152 | 168.54 |
| series | dev14 | 2566 | 145 | 542 | 1879 | 3.375677 | 410 | 68 | 513 / 1152 | 168.54 |
| unseen | dev12 | 1213 | 49 | 392 | 772 | 1.678237 | 205 | 27 | 218 / 576 | 166.85 |
| unseen | dev13 | 1213 | 49 | 392 | 772 | 1.678237 | 205 | 27 | 218 / 576 | 166.85 |
| unseen | dev14 | 1213 | 49 | 392 | 772 | 1.678237 | 205 | 27 | 218 / 576 | 166.85 |
| branch | dev12 | 1036 | 17 | 311 | 708 | 2.537818 | 218 | 28 | 135 / 432 | 192.08 |
| branch | dev13 | 1036 | 17 | 311 | 708 | 2.537818 | 218 | 28 | 135 / 432 | 192.08 |
| branch | dev14 | 1036 | 17 | 311 | 708 | 2.537818 | 218 | 28 | 135 / 432 | 192.08 |
| reserve | dev12 | 1158 | 56 | 317 | 785 | 2.401471 | 300 | 43 | 212 / 576 | 169.52 |
| reserve | dev13 | 1158 | 56 | 317 | 785 | 2.401471 | 300 | 43 | 212 / 576 | 169.52 |
| reserve | dev14 | 1158 | 56 | 317 | 785 | 2.401471 | 300 | 43 | 212 / 576 | 169.52 |
| boundary | dev12 | 1578 | 98 | 692 | 788 | 4.164343 | — | — | — | — |
| boundary | dev13 | 1578 | 98 | 692 | 788 | 4.164343 | — | — | — | — |
| boundary | dev14 | 1578 | 98 | 692 | 788 | 4.164343 | — | — | — | — |

[Arm changes](changed-arms.csv) · [Per-source and per-family response](response.csv) · [New reserved schedules](reserve/plan.csv) · [Pause and resume schedules](branch/plan.csv)

The paired MAE uses positive and negative arms at the same source time at 100–240 ms after the command. It cancels shared motion to first order. The halfway and opposing-step measures are per-arm results over the first 240 ms. The original recording can contribute to raw opposing steps. The boundary panel uses a distinct release window and its own per-arm measures. Previously unused in this transfer series, the 48 reserved recordings were excluded from candidate selection. The 24 branch-panel recordings came from dev13's unseen roster.

## Historical shifts under reflection

| Build | Arrival | Eligible | Departed | Run >1c | Unresolved | Run >5c | Terminal | Strict holds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dev12 | 854 | 818 | 178 | 90 | 70 | 17 | 685 | 203 |
| dev13 | 854 | 818 | 178 | 90 | 70 | 17 | 685 | 212 |
| dev14 | 854 | 818 | 174 | 86 | 66 | 17 | 689 | 212 |

The reflected panel contains all 1,440 sign-reversed shifts. Its main score uses the original frozen playback reference. The next table pairs each shift with its original direction and unshifted control. The 74 and 16 groups are fixed to the prior dev13 primary results and overlap.

| Trials | Window | Build | Eligible | Opposed | Weak | Correct | MAE (cents) | Bias MAE (cents) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 16 | turn | dev12 | 93 | 33 | 5 | 55 | 7.418048 | 1.608788 |
| 16 | turn | dev13 | 93 | 33 | 5 | 55 | 7.418048 | 1.608788 |
| 16 | turn | dev14 | 93 | 33 | 5 | 55 | 7.418048 | 1.608788 |
| 16 | tail | dev12 | 108 | 0 | 0 | 108 | 2.125134 | 3.495544 |
| 16 | tail | dev13 | 108 | 0 | 0 | 108 | 2.125134 | 3.495544 |
| 16 | tail | dev14 | 108 | 0 | 0 | 108 | 2.054531 | 3.426713 |
| 74 | turn | dev12 | 420 | 82 | 96 | 242 | 2.297740 | 0.535022 |
| 74 | turn | dev13 | 420 | 82 | 96 | 242 | 2.297740 | 0.535022 |
| 74 | turn | dev14 | 420 | 82 | 96 | 242 | 2.297740 | 0.535022 |
| 74 | tail | dev12 | 476 | 12 | 16 | 448 | 0.681484 | 1.004274 |
| 74 | tail | dev13 | 476 | 12 | 16 | 448 | 0.681484 | 1.004274 |
| 74 | tail | dev14 | 476 | 12 | 16 | 448 | 0.665465 | 0.988657 |
| 1440 | turn | dev12 | 6950 | 887 | 1580 | 4483 | 5.485501 | 0.739385 |
| 1440 | turn | dev13 | 6950 | 887 | 1575 | 4488 | 5.485383 | 0.739519 |
| 1440 | turn | dev14 | 6950 | 885 | 1572 | 4493 | 5.481896 | 0.738809 |
| 1440 | tail | dev12 | 7733 | 404 | 338 | 6991 | 1.421172 | 1.208211 |
| 1440 | tail | dev13 | 7733 | 404 | 338 | 6991 | 1.421084 | 1.208191 |
| 1440 | tail | dev14 | 7733 | 404 | 338 | 6991 | 1.417615 | 1.204749 |

[Full source-clock comparison](mirror/cross-summary.csv) · [Reflected stability results](mirror/summary.csv)

The turn window covers 100–240 ms from the beginning of the final movement. The tail window covers 450–600 ms after stopping. A correct sign does not imply a correct magnitude or a successful final settling event.

## Timbre and acquisition checks

| Build | Condition | Paired | MAE (cents) | Above 1c | Above 5c |
| --- | --- | --- | --- | --- | --- |
| dev12 | flat | 647 | 4.905835 | 411 | 201 |
| dev12 | shelf | 639 | 5.214651 | 400 | 233 |
| dev12 | shelf_only | 650 | 0.522808 | 49 | 9 |
| dev12 | interaction | 639 | 0.737974 | 120 | 19 |
| dev13 | flat | 647 | 4.905835 | 411 | 201 |
| dev13 | shelf | 639 | 5.214651 | 400 | 233 |
| dev13 | shelf_only | 650 | 0.523063 | 49 | 9 |
| dev13 | interaction | 639 | 0.737975 | 120 | 19 |
| dev14 | flat | 647 | 4.905835 | 411 | 201 |
| dev14 | shelf | 639 | 5.214651 | 400 | 233 |
| dev14 | shelf_only | 650 | 0.523063 | 49 | 9 |
| dev14 | interaction | 639 | 0.737975 | 120 | 19 |

The shelf-only condition changes the relative level of the partials with no commanded shift. Interaction measures how the paired response to a shift changes when the shelf is engaged. Both comparisons are at 100–240 ms.

| From | To | Streams | Callbacks per build | Changed streams | Detection fields | Harmonic fields |
| --- | --- | --- | --- | --- | --- | --- |
| dev12 | dev13 | 8856 | 577674 | 82 | 0 | 0 |
| dev13 | dev14 | 8856 | 577674 | 48 | 0 | 0 |
| dev12 | dev14 | 8856 | 577674 | 84 | 0 | 0 |

Changed streams count any difference in the native output. Detection covers the callback index, tracked flag and selected target. Harmonic fields cover all four strobe channels. The transfer study uses modulated recordings under host replay. It cannot establish absolute performance on every instrument or on-device recording chain.

## Interpreting changes

The raw reversal checks show a tradeoff. Across 100–480 ms the number of steps against the command by more than 1 cent stayed at 184, including 32 above 5 cents. Three extra steps over 1 cent at about 189 ms replaced three at 212 ms on the same reflected bass recording. On the chromatic harmonica, the reflected Standard and Basic outputs drifted back by 3.08 and 3.56 cents respectively as the correction faded. Those new cumulative slides account for both extra arms above 3 cents. Positive net movement in a paired comparison therefore does not establish a smooth release on each arm.

The dev14 reflected panel gained four terminal successes and lost four unresolved departures. All four were concentrated on the same tuba excerpt. The reflected improvements covered its quick and reversing adjustments in Standard and Basic.

The boundary panel is identical across dev12, dev13 and dev14 on all 1,296 native streams. Its counts differ from those printed in the dev13 report because the common support now spans dev12–dev14. The historical report also required dev10 and dev11. That earlier mask retains 1,566 readings at 100–240 ms and gives 86 opposed, 692 weak and 788 correct readings on each of the current builds. The current mask includes 12 additional opposed readings on every build. The new per-arm neutral is fixed at dev12. Earlier results using the dev9 control are available in the [previous report](../../v0.1.1-dev13/transfer/README.md).

[Candidate comparison](selection/seventh-delta.csv) covers the original and reflected real-source captures. The final safety check restored one callback to its dev13 value on a reflected trombone reversal in Standard at about 636 ms from the start of the last turn. All remaining primary and mirrored real-source callbacks matched candidate seven. The seventh candidate was used only for investigation. The aggregate tables above were computed from the final archive.

## Scope

This report covers controlled modulation of recorded sources. Counts from the general detection suite and stationary and moving beat tests are documented separately. The primary and reflected errors use a fixed, unshifted native guide aligned to source time. That guide can follow a real instrument's modulation with its own delay. The measured error includes these interactions and cannot be equated to absolute pitch error measured by an external reference.

## Direction, latency and coverage

Across all 1,399 supported historical turn readings, the two fewer opposed readings came from Basic on one chromatic harmonica. Three additional net responses went from weak to correct on the muted horn. The six matched-hold gains came from two callback positions in three modes on that same horn. The commanded effect and the movement of the live display answer different questions. These results support a localized gain, with no evidence of a broad improvement across the reserve set.

The first 100 ms retained dev13's extra opposed reading compared with dev12. The number of confirmed matched responses by 240 ms rose by three relative to dev13 while midpoint count and median did not change. Changes in early accuracy, observed response speed and movement smoothness should remain separate in interpreting these results.

No change occurred in paired 100–240 ms response error, counts of opposing steps above 1 and 5 cents or halfway confirmation on the historical, dev13 additional, pause and reserve schedules relative to dev13. All release-boundary and shelf replays preserved their dev13 streams. This comparison does not restore the small increase in historical multi-turn response error from dev12 to dev13.

One small regression occurred in the first 100 ms of the historical multi-turn series. Taking a negative sign of any magnitude as opposition gives 558 such readings in dev13 and 561 in both dev12 and dev14. The matched error changed from 3.858951 to 3.858956 cents. Applying the ±0.1-cent weak band leaves counts unchanged at 58 opposed, 1,350 weak and 399 correct. The remaining multi-turn panels retained their aggregate 0–100 ms results.
