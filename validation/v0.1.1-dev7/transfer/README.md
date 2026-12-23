# Recorded transfer tests

[Reproduction and methods](../../../tests/v0.1.1-dev7/transfer/README.md)

## Reflected motion

The same 96 sources used by the main assessment were replayed with the sign of every imposed adjustment reversed. The 1,440 movements and 576 controls produced 129,906 callbacks per build. Input hashes and every measured field other than the published pitch match.

[The paired results](mirrored-summary.csv) give the following counts under the historical fixed guide.

| Outcome | dev6 | dev7 |
| --- | ---: | ---: |
| Strict arrival | 854 | 854 |
| Sufficient follow-up | 818 | 818 |
| Three consecutive departures | 178 | 178 |
| Departures beyond one cent | 90 | 90 |
| Departures beyond five cents | 17 | 17 |
| Strict hold | 212 | 212 |
| Final three in tolerance | 685 | 685 |

[One pitch estimate changed](mirrored-frames.csv). It occurred in Standard mode 100.42 ms after a five-cent upward turn on bass recorder. Absolute error against the historical control rose from 0.083 to 0.964 cent. Against the local spectral estimate it fell from 2.282 to 1.401 cents. The incoming step grew from 2.52 to 3.40 cents and the following step shrank from 1.40 to 0.52 cent. Neither reference changed the arrival or departure classification. The two guides disagree on which measurement is closer to the true sounding pitch.

## Additional scheduled turns

[Eight schedules](plans.csv) contain four recordings per family per schedule. The six existing plans use 188 distinct original files across 192 slots. The additional pair uses a further 64 distinct files. All 64 are disjoint from the six plans, primary panel, plateau panel and both initial dev2 reversal rosters by source hash. The 16 additional free-reed and organ selections have prior uses in other studies. Source selection used the recording metadata and older file lists before scoring the new engine. None of these checks is a substitute for observing a person tuning a physical instrument.

Recordings are replayed in three settings using two controls and two tuning paths. One control and one tuning path include a shaped amplitude dip or a vibrato release. The paths include two sample rates, nine starting offsets and 132 reference pitches spanning 390–490 Hz across the eight schedules. Keep the six older schedules and the additional pair separate when assessing transfer.

Across all eight schedules, 3,072 of 3,072 streams reproduced the same output bytes on 282,096 callbacks. Acquisition, pitch, target, clarity, RMS and timing thus agree in the early, half-second and longer supported intervals. The following fixed-control counts apply to both builds at the half-second endpoint.

| Plans | Path | Trials | Arrivals | Departures / eligible | Beyond 1 cent | Beyond 5 cents | Strict holds | Final three |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Established | Plain | 576 | 287 | 44 / 277 | 23 | 4 | 115 | 237 |
| Established | Cycle | 288 | 146 | 14 / 143 | 7 | 0 | 73 | 118 |
| Established | Dip | 288 | 143 | 19 / 123 | 12 | 0 | 17 | 121 |
| Additional | Plain | 192 | 100 | 9 / 97 | 7 | 0 | 50 | 90 |
| Additional | Cycle | 96 | 46 | 13 / 46 | 7 | 5 | 22 | 35 |
| Additional | Dip | 96 | 49 | 8 / 47 | 5 | 0 | 1 | 41 |

The original panel's reduction in repeat departures does not transfer to these schedules. The extra cycle path still has [five large excursions](large-returns.csv) from two recordings.

- On muted trumpet, a 10-cent upward move produced the same lag in all three settings. From 323 to 370 ms after the move the Standard estimate rose from 10.24 to 10.42 cents, while the fixed control rose from 15.54 to 17.86 cents and the partial guide from 18.04 to 18.61 cents. Both guides support checking delayed tracking here.
- On muted horn, a half-cent downward move with a vibrato release produced excursions in Pro Strong and Basic. From 390 to 438 ms the Basic estimate rose from 16.46 to 18.14 cents. The fixed control stayed near 11–12 cents, while the partial guide was near 17 cents. A discrepancy in the control trajectory may contribute to the counted failure. Both cases remain in the score.

These values are cents relative to the rendered source's nominal frequency. The low strict-hold count on the additional dip path should be read alongside reference availability and the number of usable measurements.

## Historical and plateau controls

The [first candidate](first-pass/README.md) introduced a local error on both a chromatic harmonica and an ocarina. A vibrato crest looked like a stopped turn. On harmonica, a reading 557 ms after onset had 0.62 cents of error under dev6 and 8.73 cents under the first candidate. The spectral guide agreed on the direction of the regression. The final rule requires a difference below 0.75 cent between the current full-width and half-width root slope estimates before a fitted trajectory can override the bounded carrier path. This check is local to that decision.

On the separate 147-recording replay, [one pitch reading](historical/changes.csv) changed among 151,026 callbacks across 2,646 streams. During a downward turn on ocarina, absolute error fell from 11.05 to 10.15 cents against the time-mapped dev6 reference and from 9.72 to 8.82 cents against the local spectral guide. The 12 changed vibrato readings on the first candidate returned to their exact dev6 values. The paired motion and beat checks showed no change to detection, target, coarse errors, arrivals, arrival times, holds or repeated departures. All 48 plateau streams and the two dev6 runs matched exactly.

## Additional vibrato sensitivity test

The [extra alignment test](crest-summary.csv) repeated the two affected samples at 44.1 and 48 kHz using nine alignments and three settings. The first candidate had already exposed these recordings, so this test measures sensitivity on familiar input. The rendered vibrato moves rapidly. Absolute error measures how closely each estimate follows the instantaneous reference, including any lag. Counts in this table are readings above five cents out of 1,755 paired readings per row.

| Source | Motion | dev6 | First candidate | Final dev7 |
| --- | --- | ---: | ---: | ---: |
| Chromatic harmonica | Turn | 463 | 463 | 463 |
| Chromatic harmonica | Vibrato | 1,480 | 1,480 | 1,480 |
| Chromatic harmonica | Vibrato and turn | 1,516 | 1,523 | 1,516 |
| Ocarina | Turn | 523 | 523 | 523 |
| Ocarina | Vibrato | 1,503 | 1,516 | 1,511 |
| Ocarina | Vibrato and turn | 1,480 | 1,494 | 1,480 |

Both vibrato-with-turn paths reproduced dev6 pitch values at every callback in [the 108 streams](crests.csv). One limitation remains. On ocarina with vibrato alone, seven of 54 stream settings changed across 16 callbacks. These all used 44.1 kHz with offsets 4, 5 or 6 of 9 (zero indexed). Paired mean absolute error rose from 13.9784 to 13.9999 cents. The 48 kHz result was unchanged. This is a small increase averaged over the 54 stream settings, with larger differences at individual callbacks.

## Data guide

- [Roster and stream totals](groups.csv) count changes in native data. [Builds](builds.csv), [inputs and outputs](streams.csv.gz) and [mirrored results](mirrored.csv.gz) identify the exact pairs.
- [Scheduled results](schedules.csv) and [trial pairs](paired.csv.gz) distinguish the fixed control, each build's own control and the local spectral guide. The three follow-up durations overlap. A strict hold needs at least 90 percent of scheduled readings in tolerance, including the final three. Empty or missing estimates do not count toward a hold.
- [Early response](response-summary.csv) includes delays to the halfway threshold and paired mean absolute errors around the stop. [Timing checks](clock.csv) also divide the first 250 ms into three windows. The last columns repeat one assessment per cohort across these windows. They fix the dev6 arrival callback and follow-up denominator for both engines. This catches apparent gains due to later acquisition or lost follow-up. [Individual anchors](anchored.csv.gz) and [window counts](early.csv.gz) allow paired checks.
- [Historical comparisons](historical/comparison.csv) and [near-minimum readings](historical/minimum-summary.csv) use the older dry, moving, vibrato and beating schedules. The [plateau control](plateau/streams.csv) includes two dev6 executions to check reproducibility.
