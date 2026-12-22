# Recorded holdout and within-source controls

## Final recheck of the same sample

The original 43-recording roster and the 61 within-source free-reed controls were reserved for the first frozen candidate. A separate synthetic stress experiment then identified a problem after repeated modulation stopped. The final build adjusted the blend after modulation. All 2,646 candidate streams were replayed on the same recordings against the same dev2 observations. Count these as one set of recorded trials. The recheck adds no independent sources or blind confirmation.

Every pilot and final raw callback stream hash matched. The scored observations, keyed outcomes and supplementary summaries also matched. The following digests identify the two builds and their common stream table.

| Item | SHA-256 |
|---|---|
| First candidate core | `c47df9cd5de7be5a69000f9686878df9eee874eb5139a418dae04702debb9bd3` |
| Final core | `4456567feed8b0bd756331dacf8eb5ea291bdb487023e0e98d3740812b958f93` |
| Both candidate stream tables | `de1331198264cafba6246fb225bd6e062dd43d4f1f8821eeb0337e8a3fdc9406` |

## Final build compared with dev2

Each engine processed 2,646 independently reset streams. The scheduled PCM hashes, profiles, rates, time maps and alignments match. Each recording contributes repeated conditions. The two panels share one recording. Keep their results separate. The first value in each pair is dev2 and the second is dev3.

## Frozen roster of 43 recordings

1,548 streams produced 88,359 callbacks per build. Tracked output changed at 33 callbacks across 6 streams. The two builds differed in target Hz on 0 callbacks. Tracked callbacks gained 0 and lost 0. Coarse flags added 0 and cleared 0 on jointly voiced observations.

| Motion | Trials | Shared dry pairs | Shared MAE in cents | Fixed-guide ±5 c endpoints | Gains / losses |
|---|---:|---:|---:|---:|---:|
| Turn and stop | 258 | 5575 | 8.292264 → 8.292264 | 102 → 102 | 0 / 0 |
| Slow vibrato | 258 | 5759 | 14.073721 → 14.046942 | 0 → 0 | 0 / 0 |
| Vibrato during turn | 258 | 5249 | 17.178031 → 17.159745 | 0 → 0 | 0 / 0 |
| Stationary mixture | 258 | 5626 | 0.708695 → 0.708695 | 158 → 158 | 0 / 0 |
| Co-moving mixture | 258 | 5213 | 5.738048 → 5.738048 | 111 → 111 | 0 / 0 |

Turns had 27 → 27 strict holds, with 0 gained and 0 lost. Strict arrivals were 93 → 93, with 0 earlier and 0 later among common arrivals. Three-frame departures after arrival were 10 → 10. Both signed legs reached their half-destination criteria on 0 → 0 trials. Only 0 → 0 trials both passed the leg criteria and held within five cents.

| Slow modulation | Center MAE in cents | Output steps >5 c | Opposing | Opposing with guide step >1 c | Step errors >5 c |
|---|---:|---:|---:|---:|---:|
| Vibrato alone | 7.825659 → 7.818267 | 588 → 588 | 358 → 358 | 339 → 339 | 2649 → 2649 |
| During turn | 12.574042 → 12.569156 | 692 → 694 | 489 → 489 | 455 → 455 | 2477 → 2480 |

Under continuing vibrato the ±5 c endpoint column scores the instantaneous trajectory. Subtracting the simultaneous vibrato-only dev2 control to isolate center movement gives 41 → 41 holds, 0 gained and 0 lost.

Strict center arrivals under that frozen control were 32 → 29. With each build’s own vibrato-only control, arrivals were 32 → 32. The simultaneous center comparison uses two tracked outputs and reflects any change in either member. A changed pairing alone does not establish whether the true center moved.

Stationary mixture excursions occurred in 34 → 34 trials. Among 156 trials with a marked level trough, 115 → 115 provided at least one three-callback supported sequence nearby. Near-trough excursions were 1 → 1, 0 new and 0 removed.

The single free reed in this roster was button accordion plk_acc_050_002, with six turn trials. Its dry-guided strict holds were 0 → 0 and ±5 c holds were 3 → 3. The independent partial guide yielded 0 → 0 ±5 c holds. This one recording cannot represent the family.

## Within-source panel of 61 free reeds

1,098 streams produced 62,667 callbacks per build. Tracked output changed at 59 callbacks across 12 streams. The two builds differed in target Hz on 0 callbacks. Tracked callbacks gained 0 and lost 0. Coarse flags added 0 and cleared 0 on jointly voiced observations.

| Motion | Trials | Shared dry pairs | Shared MAE in cents | Fixed-guide ±5 c endpoints | Gains / losses |
|---|---:|---:|---:|---:|---:|
| Turn and stop | 183 | 5664 | 7.714172 → 7.714172 | 109 → 109 | 0 / 0 |
| Slow vibrato | 183 | 5877 | 13.860439 → 13.798221 | 0 → 0 | 0 / 0 |
| Vibrato during turn | 183 | 5566 | 16.550471 → 16.550471 | 0 → 0 | 0 / 0 |
| Stationary mixture | 183 | 5796 | 0.514694 → 0.514694 | 166 → 166 | 0 / 0 |
| Co-moving mixture | 183 | 5498 | 5.715934 → 5.715934 | 117 → 117 | 0 / 0 |

Turns had 47 → 47 strict holds, with 0 gained and 0 lost. Strict arrivals were 128 → 128, with 0 earlier and 0 later among common arrivals. Three-frame departures after arrival were 11 → 11. Both signed legs reached their half-destination criteria on 11 → 11 trials. Only 7 → 7 trials both passed the leg criteria and held within five cents.

| Slow modulation | Center MAE in cents | Output steps >5 c | Opposing | Opposing with guide step >1 c | Step errors >5 c |
|---|---:|---:|---:|---:|---:|
| Vibrato alone | 8.054741 → 8.020823 | 746 → 747 | 483 → 487 | 428 → 432 | 2673 → 2656 |
| During turn | 12.14085 → 12.14085 | 979 → 979 | 632 → 632 | 563 → 563 | 2644 → 2644 |

Under continuing vibrato the ±5 c endpoint column scores the instantaneous trajectory. Subtracting the simultaneous vibrato-only dev2 control to isolate center movement gives 29 → 29 holds, 0 gained and 0 lost.

Strict center arrivals under that frozen control were 35 → 35. With each build’s own vibrato-only control, arrivals were 35 → 35. The simultaneous center comparison uses two tracked outputs and reflects any change in either member. A changed pairing alone does not establish whether the true center moved.

Stationary mixture excursions occurred in 21 → 21 trials. Among 90 trials with a marked level trough, 90 → 90 provided at least one three-callback supported sequence nearby. Near-trough excursions were 7 → 7, 0 new and 0 removed.

This panel covers 29 diatonic harmonica recordings, 15 chromatic harmonica recordings and 17 button accordion recordings. One button accordion also appears in the 43-source panel under a distinct schedule.

## Changed callback review

Count one row per changed observation, preserving repeated profiles. A smaller distance outside the mixture span or a smaller single-voice absolute error counts as better. Ties include observations inside the component span in both builds. The dry column here uses the shared trimmed mask. The partial column uses all jointly voiced, independently supported observations.

| Panel | Path | Sources | Changed callbacks | Better / worse / tied, dry | Better / worse / tied, partial |
|---|---|---:|---:|---:|---:|
| frozen | vib | 1 | 18 | 18 / 0 / 0 | 18 / 0 / 0 |
| frozen | vibturn | 1 | 15 | 15 / 0 / 0 | 15 / 0 / 0 |
| reed | vib | 4 | 59 | 51 / 8 / 0 | 53 / 6 / 0 |

The changed-frame table covers every edited callback. Its masks identify which observations contribute to each comparison.

8 changed callbacks were farther from the mapped dry guide. They occurred on ext_diatonicharmonica_096_be593dbd. The largest increase was 4.491 cents at 738.10 ms on ext_diatonicharmonica_096_be593dbd. The changed sample count is correlated across repeated strong profiles.

## Reading the results

The hold denominator includes all trials, including unsupported or silent endpoints. Errors depend on usable evidence. Inspect the coverage columns alongside the means. Shared MAE trims with a fixed nominal guard on both outputs. The paired summary also gives jointly voiced dry and independent partial comparisons without that output trim. In a mixture, error means distance outside the imposed component span. Natural articulation may move an individual voice outside that approximation.

Each dry reference follows the source clock, so it carries the original recording’s drift and the baseline tracker’s own error. No absolute physical ground truth exists for these imported recordings. Agreement with the independent spectral guide is a useful sensitivity check. The imposed bends and beat mixtures simulate tuning over recorded attacks and decays. Their timings are host callback timings. See the test README for the complete scoring rules.
