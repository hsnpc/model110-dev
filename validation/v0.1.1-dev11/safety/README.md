# MONO response and cancellation checks

[Methods and replay](../../../tests/v0.1.1-dev11/safety/README.md) · [Native comparisons](inventory.csv) · [Build identities](builds.csv)

The clearest improvement is the handoff on one stationary two-component signal. Its 11.345-cent jump fell to 0.083 cent. A separate recording experiment found fewer spurious movements when a tuning adjustment stopped before a cancellation. There are still small fluctuations in the stationary pair, larger discrepancies on some repeated adjustments and missed detections on a fading harp.

## Repeating or reversing a turn after correction

The [120 targeted replays](late/summary.csv) use an accordion and a harp with the same recorded prefixes that activated correction in earlier runs. Each of the 90 added cancellation trials has a matching condition without the extra dip. The other 30 trials supply those references. The tests vary the timing of the added dip relative to a stopped, repeated or reversed movement. The three settings share the same source material.

| Observation with an added cancellation | Eligible observations | dev9 | dev10 | dev11 |
| --- | ---: | ---: | ---: | ---: |
| No second turn, step over 1 cent within 48 ms of the dip | 63 pairs | 1 | 10 | 1 |
| No second turn, over 5 cents from the matching dry result | 150 readings | 0 | 24 | 0 |
| Moving, step error over 1 cent near the dip | 252 pairs | 52 | 82 | 52 |
| Moving, step error over 5 cents near the dip | 252 pairs | 0 | 9 | 0 |
| Moving, step error over 5 cents 48–165 ms after the dip | 276 pairs | 15 | 15 | 12 |
| Moving, opposite step over 1 cent | 540 pairs | 23 | 29 | 17 |
| Moving, opposite step over 5 cents | 540 pairs | 12 | 12 | 12 |
| Moving, over 5 cents of tail error against the stopped reference | 360 readings | 90 | 90 | 78 |
| Moving, over 5 cents from the matching dry result | 600 readings | 35 | 87 | 59 |

The direction matters. The accordion had 27, 27 and 6 tail errors above five cents on reversed adjustments, out of 108 readings per build. Repeated adjustments in the same direction had **42, 42 and 51** errors out of 108. The [per-trial differences](late/pairs.csv) retain both effects. The largest observed step error across the two dip windows fell from 9.492 to 8.346 cents.

With the notch exactly at the next turn, all 15 harp trials lost ten scheduled readings each in every build. These 150 gaps are excluded from pitch comparisons and included in the missing counts. Detection, target, level, clarity and the four harmonic channels match across builds on the 120 replays with imposed changes. In the 30 dry trials, the count of step errors above five cents from 48 to 165 ms went from 0 to 6 to 0 across 150 pairs. The dry moving tail error count above five cents went from 12 to 36 to 10 across 144 readings.

## Broader recording controls

All [864 ordered stream comparisons](recorded/comparison.csv) on 16 recordings match across the three builds. Each of eight instrument families contributes 108 trials including the solo controls. The [per-family summaries](recorded/dev11-summary.csv) and [individual trials](recorded/dev11.csv) retain failures.

| Controlled interference | Trials | Adjacent voiced pairs near dip | Step error over 5 cents | Missing at dip |
| --- | ---: | ---: | ---: | ---: |
| Stationary | 96 | 378 | 15 | 12 of 384 |
| Tuning movement | 480 | 1,890 | 63 | 60 of 1,920 |

On the mixed moving trials, 352 of 480 reached three consecutive readings beyond the signed midpoint, with a median of 111.70 ms among arrivals. A moving source with added interference may lag, fluctuate or disappear. Even the unmodified recording can drift. The dry replays contribute another 288 trials. The mixed and dry arrivals use each condition's own stationary guide.

## Stationary pair at 478.024 Hz

The [replayed trajectory](stationary/frames.csv) uses two fixed frequencies at −6.444 and +6.420 cents around the nominal center. It was the sole changed stream in the [1,152 expanded controls](expanded.csv). All 1,152 detection and target sequences and four-ring traces match. A reading between the two components has zero interval error. This convention cannot identify a unique correct pitch inside the interval.

| Metric on this Standard-mode signal | dev9 | dev10 | dev11 |
| --- | ---: | ---: | ---: |
| Absolute step at 370.95 ms, cents | 4.060 | 11.345 | 0.083 |
| Maximum absolute step after 100 ms, cents | 7.371 | 11.345 | 1.312 |
| Readings over 5 cents outside the component interval | 1 | 1 | 0 |
| Total absolute variation after 100 ms, cents | 23.810 | 23.810 | 9.807 |
| Variation within 48 ms of a minimum, cents | 1.106 | 1.106 | 3.192 |
| Steps over 0.1 cent within those 28 pairs | 4 | 4 | 15 |
| Variation in the late window, cents | 0.027 | 0.027 | 1.291 |

The large discontinuity occurred 121.43 ms from the nearest minimum. The [window summaries](stationary/summary.csv) show a tradeoff in finer stability. The largest step near a minimum was 0.299 cent in dev10 and 0.297 cent in dev11. The largest late step grew from 0.004 to 0.159 cent.

## Historical beat and movement controls

The first two rows below overlap. The second row selects fixed-pitch mixtures with two or three voices. Near-dip steps in the 1,728 fundamental and 432 whole-spectrum controls subtract the scheduled shift of the center. These controls are reported separately because the waveforms and scoring clocks differ.

| Panel | Trials | Adjacent pairs | Over 1 cent | Over 5 cents |
| --- | ---: | ---: | ---: | ---: |
| [Historical beats and tuning](../../v0.1.1-dev10/safety/beats/adjacent.csv), all | 2,640 | 160,072 | 29,798 | 9,093 |
| [Stationary mixtures near a minimum](../../v0.1.1-dev10/safety/beats/minima.csv) | 660 | 11,074 | 835 | 162 |
| [Fundamental minimum](../../v0.1.1-dev10/safety/trough/dev10-summary.csv), stationary | 432 | 1,728 | 69 | 21 |
| Fundamental minimum, moving | 1,296 | 5,184 | 791 | 75 |
| [Whole-spectrum cancellation](../../v0.1.1-dev10/safety/deep/dev10-summary.csv), stationary | 216 | 936 | 0 | 0 |
| Whole-spectrum cancellation, moving | 216 | 936 | 506 | 144 |

The three versions produced identical native streams in these panels. In the 1,296 moving fundamental cancellations, 1,224 reached the midpoint at a median 194.56 ms. All 216 shifts amid whole-spectrum cancellations reached the midpoint at a median 176.92 ms. Rapid shifts can still have large transient errors.

In the expanded controls, dev9, dev10 and dev11 had 21,423, 21,422 and 21,418 steps over one cent and 10,446, 10,446 and 10,445 steps over five cents across 107,258 adjacent voiced pairs. The 432 minimum-window subsets had 2,115 and 567 such steps across 16,299 pairs in every build.

The [historical reversal panel](../../v0.1.1-dev10/safety/reversals/summary.csv) pairs 4,956 moves and 1,398 references. All stream digests match. Its guide supports 3,970 movements, with 1,948 arrivals and a median 232.45 ms among arrivals. All 612 continuity replays, 144 interruptions, 36 reset cases, 147 cancellation probes and 112 long notes retain their original results.

All 738 [short-turn trials](../../v0.1.1-dev10/safety/short/response.csv) on 82 source recordings retained their timing results and all 23,616 scored frame rows. The three-frame midpoint criterion was met in 516 trials at a median of 162.62 ms. The scaled arrival criterion was met in 400 trials. Across the 992 expiration probes, 384 repeated adjustments reached the three-frame one-cent criterion at a median delay of 70.67 ms. Of those, 22 later left it for three consecutive readings. These historical panels use different time origins and motion shapes, so their latencies are reported separately.

The [27-start checks](../../v0.1.1-dev10/safety/focus/dev10-groups.csv) on harp, handchimes and soprano saxophone reproduced the historical output across 729 replays. The 1,044 boundary trials, 648 [altered-pause trials](../../v0.1.1-dev10/safety/gaps/dev10-summary.csv), 1,377 parameter sweeps, 729 confirmation probes and 36 slow-turn score rows also matched.

## Scope and verification

All 22 historical panels ran on the [final native library](builds.csv). The [inventory](inventory.csv) covers 20,564 stream comparisons, 738 short-turn comparisons on recorded frame tables and 36 slow-turn score comparisons. The 21,338 trial slots include both 540-case synthetic stress sets. Only the reported stationary pair changed in the historical panels. The 864 and 120 new recording schedules are separate from this count. A temporary [dev10 observer](observer.csv) recorded two positive proposals across the 15 panels instrumented, both on the expanded schedule. Every final comparison used the uninstrumented dev11 library.

## Interpretation

The dev9 and dev10 arms of the original schedules use checked native captures retained from the previous comparison. The new recording controls and targeted stationary study were run on all three builds. All timings refer to host callbacks. The comparisons do not measure Android capture latency, CPU load or acoustic behavior on a particular device. Different panels reuse some of the same recordings, settings and synthesizer seeds. The trial counts describe coverage. They include multiple observations per instrument.
