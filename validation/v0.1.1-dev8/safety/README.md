# MONO response and beat stability

[Replay instructions](../../../tests/v0.1.1-dev8/safety/README.md) · [Focus results](focus/dev8-groups.csv) · [Gap results](gaps/dev8-summary.csv)

## Harp, handchimes and soprano saxophone

The focused replay changes the analysis start in 27 steps per callback. It includes the original nine starts. For each recording, both directions and three settings produce 162 moving streams. Adding 243 dry controls gives 729 streams per build. The reference is a dev6 dry recording evaluated at the sample clock of the imposed movement. A second, independent reference uses local spectral estimates from the source.

| Measure using the shared dry guide | Dev6 | Dev7 | Dev8 |
| --- | ---: | ---: | ---: |
| Harp moving errors above five cents, 50 earlier follow-up trials, 462 readings | 374 | 375 | 374 |
| Harp plus handchime moving errors above five cents, 68 earlier follow-up trials, 628 readings | 512 | 513 | 512 |
| Harp moving errors above five cents, all 27 starts, 1,500 readings | 1,213 | 1,214 | 1,213 |
| Handchime moving errors above five cents, all 27 starts, 1,500 readings | 1,248 | 1,248 | 1,248 |
| Soprano saxophone errors above five cents during the first 100 ms after stopping, 678 readings | 614 | 556 | 556 |
| Soprano saxophone strict holds out of 162 | 113 | 141 | 141 |

One harp stream differed from dev7. The Standard path with 583 leading samples at 44.1 kHz produced two updated pitch readings, 194.17 ms and 170.36 ms before the end of the final movement. Their absolute errors fell from 3.75 to 1.08 cents and from 6.14 to 3.77 cents. The independent spectrum guide favored both changes, with one fewer moving reading above five cents across all harp alignments. Each complete harp stream returned to its dev6 hash. The remaining 728 streams matched dev7 exactly.

This restores the specific loss of response without establishing high accuracy on fast harp movements. Even after recovery, only 65 of 162 harp turns reached strict tolerance on three consecutive readings after the stop. Twelve held within five cents, and none held within strict tolerance. The spectrum guide gives three strict arrivals on this sample. Many alignments share the same difficult source.

See the [three-version callback differences](focus/dev8-diff.csv) and [per-stream comparisons](focus/events.csv). These files include changes from dev6 to dev7 retained in dev8.

## Twenty-four other recordings

The [additional roster](gaps/plans.csv) varies reversal pause length between 33, 91 and 173 ms. The 24 source recordings span eight instrument families and do not share upstream files with the main recorded turns, the eight transfer schedules or the original reversal rosters. Three free-reed files and one organ file already appear in other older experiments. These are additional movement schedules over a known catalog.

Each of the 432 moved and 216 dry output digests matched dev7. The first 100 ms after the end of movement contained 1,099 errors above five cents on 1,280 readings under the frozen dev7 dry guide. There were 125 strict arrivals, 49 strict holds and 80 holds within five cents. The source spectrum guide gave 782 errors over five cents on 1,052 early readings, 104 strict arrivals and 48 strict holds. These results show no transfer gain on the selected waveforms. The timing cohorts contain different instruments, so comparing aggregate scores by pause length alone can be misleading.

The [dev7](gaps/dev7-turns.csv) and [dev8](gaps/dev8-turns.csv) tables retain both guides and report missing and wrong-note readings separately. Do not add counts across guide types, the focused replay and the historical panel.

## Beating and strobe output

All 2,640 historical and 1,152 expanded native output digests matched dev7. The historical packed observations also matched byte for byte across all 207,120 callbacks, including startup and silence. Both comparisons include detection labels and the four harmonic strobe channels. The [channel totals](beats/strobe.csv) report residual phase travel on historical trials.

| Panel or subset | Adjacent pairs | Steps over 1 cent, both versions | Steps over 5 cents, both versions |
| --- | ---: | ---: | ---: |
| [Historical, 2,640 streams](beats/adjacent.csv) | 160,072 | 29,798 | 9,093 |
| Historical, 792 stationary streams | 48,015 | 4,899 | 1,056 |
| [Historical, within 48 ms of a minimum on 660 stationary mixtures](beats/minima.csv) | 11,074 | 835 | 162 |
| [Expanded, 1,152 streams](summary.csv) | 107,258 | 21,423 | 10,446 |
| Expanded, within 48 ms of a minimum on 432 streams | 16,299 | 2,115 | 567 |

The expanded panel subtracts the movement of the midpoint of the sounding components before computing each step. Of 1,152 streams, 744 stayed within one cent of the component interval throughout 100–600 ms after the stop. A tuner can move between two components and still pass this interval criterion. The trough counts are subsets. Sharing the same errors on these signals provides evidence of stability across builds, while some audible jumps remain possible.

## Reversals on the historical recording set

The 4,956 movements and 1,398 reference streams matched the dev7 native output hashes and input identifiers. The [window comparison](reversals/windows.csv) also scores movement before the final stop. For the last moving segment, 14,558 out of 25,558 readings were beyond five cents under the fixed guide. The separate spectrum guide counted 15,005 out of 23,019. Both results were unchanged.

| Fixed reference, all families | Dev7 | Dev8 |
| --- | ---: | ---: |
| Errors above five cents in the first 100 ms after the stop, 15,270 supported readings | 10,472 | 10,472 |
| Midpoint reached on every leg | 700 | 700 |
| Three consecutive readings within strict tolerance after the stop | 1,948 | 1,948 |
| Median time to the third in-band reading, ms | 232.448 | 232.448 |
| Later losses on those arrivals | 152 | 152 |
| Uninterrupted strict holds | 438 | 438 |
| Holds within five cents | 1,706 | 1,706 |

Strict tolerance uses one quarter of the final displacement up to one cent. The fixed guide follows the older dry capture on the source clock of the imposed motion. This protocol uses its own sources and scoring windows. The 152 losses have a different definition from the main settling experiment. The [prior comparison](../../v0.1.1-dev7/safety/README.md) documents the dev6 to dev7 changes retained here, including the early response to the soprano saxophone.

## A second adjustment around correction expiry

All 992 [timing and expiry trials](identity.csv) matched. The clock is the observed expiry of the earlier dev4 correction. It provides a common event schedule across versions. The 384 second turns change pitch by ±0.25, ±2 or ±20 cents over 95 ms, starting 1 ms before or 1, 25 or 210 ms after that historical time.

Both builds reached three consecutive readings within one cent on all 384 second turns, with a median 70.669 ms from the end of motion to the third reading. Twenty-two later left the band for three consecutive readings. From 100 to 2,100 ms after the turn, 349 remained continuously within the band. No readings were missing on the 33,948 scheduled callbacks after these turns. This check does not locate the internal expiry of dev8.

## Short turns

On 738 short trajectories drawn from 82 recordings, [endpoint scores](short/summary.csv) retained 400 strict arrivals with a 218.1 ms median, 42 later losses, 91 strict holds, 110 one-cent holds and 220 five-cent holds. Both Pro Standard and Basic Strong were tested. All 738 trial records, including midpoint delays, and all 23,616 callback records matched dev7 at the driver's recorded precision. Missing, wrong-note and octave counts matched.

| [Short-turn checks](short/error-summary.csv) | Supported readings | Dev7 | Dev8 |
| --- | ---: | ---: | ---: |
| Fixed guide, errors above one cent | 19,115 | 11,542 | 11,542 |
| Fixed guide, errors above five cents | 19,115 | 6,995 | 6,995 |
| Spectrum guide, errors above five cents | 15,677 | 6,736 | 6,736 |

A [follow-up on the chromatic harmonica](plateau.md) identified a new first-stop delay in a preliminary version. The final engine restored the dev7 trajectory on all 81 settings and offsets on the same recording, while retaining the harp adjustment. Only the diagnostic tables mention that earlier candidate.

## Additional controls

The [output digests](extra-identity.csv) and [paired measurements](extra-summary.csv) compare dev7 and final dev8. All recorded stream hashes matched. The [continuity panel](continuity/summary.csv) includes 612 streams. The 609 measurable first responses retained a 14.667 ms median. The additional [144 interrupt and 36 reset checks](continuity/controls.csv) also matched. Silence and note changes contribute to the 544 missing post-event readings. Three post-event readings were assigned the wrong note in both versions.

| Control | Trials | Both engines |
| --- | ---: | --- |
| Phase cancellation | 147 | 990 of 18,669 voiced readings exceeded the component interval by more than 5 cents. There were 393 steps over 5 cents. |
| Two-component dips | 192 | 2 of 780 readings near a dip exceeded the interval by more than 5 cents, with none missing. |
| Different beat spacing and onset | 192 | Within 48 ms of a minimum there were 155 steps above 1 cent and 38 above 5 cents. |
| Generated stress signals | 540 | 2,602 steps above 5 cents and 360 two-second holds within 1 cent. |
| Independent stress seeds | 540 | 3,811 steps above 5 cents and 378 two-second holds within 1 cent. |
| Adjustment after modulation | 729 | 727 arrivals and 700 one-cent holds. |
| Small changes after modulation | 324 | 324 arrivals and 312 one-cent holds. |
| Slow drift and stationary checks | 80 | 80 one-cent holds and 56 quarter-cent holds. |
| Delayed second adjustment, switch or mute | 112 | 94 late holds. The new note accounts for 13 losses, and an eight-cent adjustment for five. |
| Swept trajectories | 1,377 | All output hashes matched, including repeats of the same input at three A4 references. |
| Slow modulation | 36 | All published metrics matched across 1,980 readings. |

The two-component dip panel allows any estimate within the component interval. Of the 192 trials, 171 maintained this interval with a one-cent allowance, while only seven maintained that tolerance relative to the primary component alone. This distinction matters when tuning one string against another.
