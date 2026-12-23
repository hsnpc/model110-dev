# MONO movement and transfer checks for dev12

[Playback and audit](../../../tests/v0.1.1-dev12/transfer/README.md) · [Previous report](../../v0.1.1-dev11/transfer/README.md)

The study compares native callbacks on matched PCM. The earlier transfer panels contribute 15,120 streams, multiple turns contribute 1,728 and the accordion and low harp contribute 1,296. The new timbre calendar adds 864 for a total of 19,008 per build. The totals include controls, different modes, audio transformations and repeated settings. They count playbacks. The primary 84-departure measure uses a separate panel.

The dev10 and dev11 comparison uses checked archived captures and summaries for previous panels. Multi-turn and boundary scores were recomputed before candidate playback. The new timbre calendar ran in all three builds. The final candidate used the same native archive throughout.

## Pitch changes during a timbre shift

All 864 [streams](timbre/streams.csv.gz) yielded matching public output in all three builds, covering 49,428 callbacks including the tracked flag, target, numeric frequency and four harmonic channels. All tests here used the microphone gain path. The 48 recordings span 34 instrument labels, with six recordings from each of eight families. The [source audit](timbre/overlap.csv) found no recording in common with the primary, signed, short or long reversal, multiple-turn and boundary calendars. Sixteen recordings also appear under different transformations elsewhere in the earlier transfer battery.

| Relative error | 0–100 ms | 100–240 ms | 240–410 ms | Supported / scheduled at 100–240 ms | Above 5 cents at 100–240 ms |
|---|---:|---:|---:|---:|---:|
| Signed pitch response, dry | 3.308 | 4.906 | 2.602 | 647 / 849 | 201 |
| Signed pitch response, shelf | 3.346 | 5.215 | 3.269 | 639 / 849 | 233 |
| Stationary shelf-only displacement | 0.150 | 0.523 | 0.559 | 650 / 849 | 9 |
| Interaction of pitch change and shelf | 0.050 | 0.738 | 1.086 | 639 / 849 | 19 |

The [mean absolute errors](timbre/summary.csv) are in cents. The first two rows follow opposite signed turns. Their valid sample sets differ. The last row isolates the difference on common support. The shelf is a centered, gradual spectral tilt, which retains the imposed pitch trajectory and changes the energy distribution across frequencies. A natural-vibrato violin ensemble accounted for all nine stationary-control shifts above five cents at 100–240 ms. The moving interaction still exceeded five cents in 56 of 739 supported samples at 240–410 ms. Natural drift, gain changes, vibrato and low support limit conclusions about these residuals. For pitched percussion, the shelf-only comparison retained just 29 of 105 scheduled callbacks at 100–240 ms.

## Multiple continuous adjustments

[Native coverage](series/coverage.csv) spans 1,728 replays and 113,940 callbacks. The 96 recordings represent 54 instrument labels. Every source contributed a nominal and a one-octave-down schedule. Histories contained two to five turns with a final pause of 50–1,000 ms. The [signed contrasts](series/contrast.csv) use both directions of the last turn, with 72 pairs per family.

| Family | Supported / scheduled in 0–240 ms | dev10 and dev11 MAE, 100–240 ms | dev12 MAE, 100–240 ms |
|---|---:|---:|---:|
| Bowed | 696 / 726 | 4.435 | 4.435 |
| Brass | 617 / 729 | 2.769 | 2.769 |
| Free reed | 726 / 726 | 1.665 | 1.663 |
| Organ | 475 / 723 | 4.434 | 4.434 |
| Piano | 483 / 720 | 3.610 | 3.610 |
| Pitched percussion | 237 / 723 | 4.221 | 4.221 |
| Plucked | 459 / 723 | 4.981 | 4.981 |
| Woodwind | 720 / 726 | 2.431 | 2.431 |
| All | 4,413 / 5,796 | 3.375790 | 3.375400 |

The mean absolute errors are in cents. Early paired error remained 3.859 cents. The later window retained 2,566 valid paired readings with 488 errors over five cents. Across [1,152 moving branches](series/summary.csv), 513 reached the midpoint within 240 ms, 254 continuing and 259 reversing. Median confirmation took 168.54 ms. All builds had 496 strict arrivals, 380 with follow-up, 33 departures and 228 in-tolerance endings. Counts come from this multi-turn schedule only. Limited support for decaying pitched percussion makes cross-family ranking unreliable.

Three observations from one adjustment account for the entire difference. On one chromatic harmonica recording, a −10-cent reversal followed a +5-cent turn, a 380 ms pause and an amplitude dip. Exactly [one callback per mode](series/changes.csv.gz) changed 208.25 ms into the final turn. The [neighboring steps](series/neighbors.csv) in Pro Strong and Basic changed from +0.830 and +0.316 cents to +0.121 and +1.025 cents. Both now exceed the one-cent opposing-step criterion on the second transition. The two-step displacement is unchanged. Across the panel the count of opposing steps above one cent therefore increased from 410 to 412 of 8,827. The number above five cents held at 68 and the count of steps above five cents in either direction held at 227. Detection, targets and all four harmonic outputs remained identical. The tiny mean error improvement and the two added threshold crossings describe one recording.

## Repeated-turn check on accordion and low harp

All 1,296 streams and 93,960 callbacks [matched dev11](boundary/coverage.csv). In the earlier dev10 to dev11 comparison, 309 accordion and 132 harp streams had changed. The table below requires the same valid callbacks in all three builds. The contrasts compare opposite signs. The last two columns count changes between adjacent same-target numeric readings during the turn.

| Recording and build | MAE at 0–100 ms | MAE at 100–240 ms | Above 5 cents at 100–240 ms | Steps above 5 cents | Opposing steps above 1 cent |
|---|---:|---:|---:|---:|---:|
| Accordion dev10 | 2.556 | 4.309 | 191 / 918 | 103 / 3,552 | 145 / 3,552 |
| Accordion dev11 and dev12 | 2.211 | 2.964 | 58 / 918 | 52 / 3,552 | 25 / 3,552 |
| Low harp dev10, dev11 and dev12 | 3.487 | 5.747 | 324 / 648 | 42 / 3,096 | 138 / 3,096 |

The [common-support contrasts](boundary/support-summary.csv) and [adjacent steps](boundary/steps-summary.csv) retain the earlier improvement on accordion. For the harp, dev11 and dev12 each contributed 12 more valid adjacent readings than dev10. Including those extra observations yields [54 large steps](boundary/summary.csv) and 150 opposing steps versus 42 and 138 on shared support. The [stationary controls](boundary/controls-summary.csv) still show four large accordion steps near the end of the file, down from 73 in dev10.

The [offline spectrum comparison](boundary/spectrum-summary.csv) shows a different view. The moving accordion branches at 100–240 ms have a mean absolute error of 12.375 cents in dev11 and dev12 versus 14.076 cents in dev10. Above-five-cent counts rose from 1,158 to 1,167 of 1,404. The harp has 8.886 cents and 732 of 972 in all builds. The offline estimate can be affected by natural pitch fluctuations and by the end of the input. Neither repeated settings nor adjacent steps are independent samples of new instruments.

## Earlier signed turns and reversals

The [signed movement panel](legacy/relative/contrast.csv) repeated 2,016 native replays. All builds matched, with a mean paired absolute error of 3.8699 cents over 21,559 valid callbacks, falling to 1.6384 cents over 12,348 valid callbacks at least 100 ms after the imposed ramp ended. Its [individual movements](legacy/relative/summary.csv) include 1,274 midpoint crossings among 1,728 moving branches. The median crossing delay was 145.625 ms measured relative to the midpoint of the imposed ramp. These windows and thresholds differ from the multiple-turn experiment.

| Dry-guide reversal measure | dev10 and dev11 | dev12 |
|---|---:|---:|
| Short gap, mean absolute error in cents | 7.749083 | 7.749054 |
| Short gap, return events | 563 / 864 | 563 / 864 |
| Short gap, median return delay in ms | 140.792 | 140.792 |
| Long gap, mean absolute error in cents | 4.146842 | 4.146842 |
| Long gap, return events | 370 / 576 | 370 / 576 |
| Long gap, median return delay in ms | 124.176 | 124.176 |

On [short reversals](legacy/directions/summary.csv), the only changed stream of 1,008 was a second chromatic harmonica recording with a 230 ms pause and the Standard profile. Its cumulative absolute error across 33 valid dry-guide readings fell by 0.723 cents. Neither response time nor arrival count changed on this input. The [longer pause battery](legacy/long-pause/summary.csv) matched on all 720 streams.

## Mirrored movements and other transfer checks

A separate [mirrored schedule](legacy/mirror-summary.csv) reverses the direction of the primary imposed movements while keeping the same control recordings. The 2,016 comparisons comprise 1,440 moving branches and 576 controls. All nine strict holds lost in dev12 came from a single muted French horn recording. In each of the slow, quick and paused one-cent downward adjustments, a single callback in each mode was about 0.75 cents lower. [At 224–229 ms after the stop](legacy/mirror-edits.csv), absolute error relative to the fixed guide increased from approximately 0.11–0.13 cents to 0.85–0.88 cents. The dry control also shifted at this frame in all three modes. The offline spectral reference showed the same direction of change for these readings.

The strict test requires at least 90% of the assessment window and the last three samples to stay inside the smaller of 1 cent and a quarter of the imposed movement. For this file the tolerance was 0.25 cents. The broader one-cent hold count and the three-consecutive-sample departure count were unchanged. The loss affects precision after very small turns on this recording. The small change in aggregate error conceals the effect at the strict threshold.

| Mirrored movements | dev10 and dev11 | dev12 |
|---|---:|---:|
| Strict holds | 212 / 1,440 | 203 / 1,440 |
| Holds within one cent | 507 / 1,440 | 507 / 1,440 |
| Holds within five cents | 861 / 1,440 | 861 / 1,440 |
| Arrivals | 854 | 854 |
| Departures with sufficient follow-up | 178 / 818 | 178 / 818 |
| In-tolerance endings | 685 | 685 |
| Fixed-guide MAE on 25,491 readings | 2.725413 | 2.725679 |

The other [changed legacy streams](legacy/changed-streams.csv) are the short harmonica reversal and a shaped movement on an Iowa tuba E2 recording in each mode. The tuba error fell by about 0.692 cents on one reading in each mode. [Individual differences](legacy/metric-changes.csv) retain separate guide and schedule results. The [callback detail](legacy/trace-edits.csv) records target and detection changes and includes harmonic checks where the driver provides them.

The [legacy inventory](legacy/coverage.csv) includes 2,646 historical playbacks, 714 recorder replays, 792 additional harp and ocarina replays, 1,296 ocarina and harmonica alignment checks, 144 gain variants and 48 plateau tests that all matched across builds. Digests include the original keys, inputs and build-specific outputs in the [legacy stream table](legacy/streams.csv.gz). The historical dev9 outputs match dev10 and dev11 on that entire legacy inventory, so the final comparisons use the dev9 references there.


## Additional oboe and trumpet start offsets

Among the final [648 offset replays](legacy/offsets/summary.csv), all trumpet outputs matched. A single oboe file accounted for 24 changed streams and 36 readings, with 16 dry streams, two slow movements and six reversals affected. The [driver](../../../tests/v0.1.1-dev10/transfer/reflected_offsets.py) checks equality of every native column except numeric pitch. In the additional 26 start alignments, slow-turn MAE against the fixed dry guide rose from 1.041257 to 1.041474 cents and reversal MAE rose from 1.850484 to 1.850522 cents. Each used 3,129 shared samples. Reversals scored against the [same-build dry guide](legacy/offsets/own-summary.csv) improved from 1.850484 to 1.848383 cents. Changed dry controls account for the different signs of the two comparisons. No arrival, departure or above-five-cent count changed. One-cent step counts increased by two in slow movements and decreased by two in reversals.

In total, 43 of 19,008 streams had at least one changed reading versus dev11. Their 55 changed callbacks came from five recordings. The clearest local loss was the horn's precision after a one-cent downward adjustment. The short harmonica reversal and multi-turn data retain the prior return and midpoint timings, with two more one-cent opposing steps in the multi-turn series. These data leave less-supported instruments, real playing conditions and other source recordings open for further testing.
