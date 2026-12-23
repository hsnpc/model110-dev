# Instrument Tuner 110 · MONO validation · 0.1.1-dev15

[Open the offline explorer](index.html) · [Design](../../docs/v0.1.1-dev15/DEVELOPMENT.md) · [Plan before implementation](../../docs/v0.1.1-dev15/PLAN.md) · [Replay](../../tests/v0.1.1-dev15/README.md) · [Build and timing](build/README.md)

This development build reduces severe post-turn errors on three recordings and reduces brief natural pitch reversals. The broader checks show **mixed transfer**. Neither the downward commands nor the reserved half of the main study gained a confirmed recovery. Moving the analysis origin exposes new failures. Results below are matched native replay measurements. They do not establish Android microphone latency, absolute pitch accuracy on a real tuning pin or a population-wide improvement.

## Settling on the original input clock

The [paired table](real/paired.csv) covers 96 recordings from eight instrument families, five trajectories, three settings and two signs. Each combination uses the same source for the opposite command. The original and reflected arms both contain upward and downward motions. Basic, Pro Standard and Pro Strong are separate trials. There are 240 trials for each signed size at 0.5, 1, 3, 5, 10 and 20 cents. The recordings have their own drift. A time-aligned untreated recording plus the imposed displacement defines the historical reference.

The scoring window is 100 to 600 ms after the movement stops. Three consecutive valid readings inside ±min(1 cent, a quarter of the commanded size) confirm arrival. Eligibility requires enough subsequent readings to observe a departure. Three consecutive valid readings outside the band count as one departure per trial. A trial is unresolved after a run beyond 1 cent if the final three readings do not confirm a strict return. A brief return, a final reading within 1 cent and an unsupported end can all occur in that category. A strict hold includes the 90% occupancy condition. The fixed-clock analysis uses the same post-arrival opportunities as dev14.

| Measure | dev13 | dev14 | dev15 |
|---|---:|---:|---:|
| Confirmed arrivals out of 2,880 | 1,710 | 1,712 | 1,713 |
| Eligible after arrival | 1,629 | 1,630 | 1,631 |
| Departures | 252 | 246 | 241 |
| Departures on dev14 clock | 253 | 246 | 241 |
| Runs beyond 1 cent | 114 | 108 | 99 |
| Unresolved after exceeding 1 cent | 86 | 81 | 72 |
| Runs beyond 5 cents | 22 | 22 | 19 |
| Final three readings in strict band | 1,439 | 1,444 | 1,447 |
| Strict holds | 459 | 459 | 459 |
| Valid observations | 50,995 | 50,995 | 50,995 |
| Matched arrival median, ms | 262.54 | 261.94 | 261.94 |
| Matched arrival P90, ms | 436.73 | 436.73 | 436.73 |

[Outcomes](real/outcomes.csv) · [Changes in both directions](real/transitions.csv) · [Shared samples](real/shared-window.csv) · [End states by family](real/endpoints.csv) · [Remaining departures](real/remaining.csv)

The change against dev14 was 5 fewer departures (2.0%) and 9 fewer unresolved trials (11.1%). All dev14 arrivals remained. Two came 166.67 ms earlier and one additional trial arrived. Timing uses the 1,710 common arrivals across all three builds. With a two-, three-, four- or five-reading rule on the same dev14 post-arrival clock, the departure count decreased by 1, 5, 9 or 8 respectively. See [duration sensitivity](real/sensitivity.csv).

- Rising departures were 131, 130 and 125. Rising unresolved counts were 40, 39 and 30. Falling departures were 121, 116 and 116. Falling unresolved counts were 46, 42 and 42. Looking by arm instead, the original arm stayed at 72 departures and 15 unresolved against dev14. Its reflected counterpart went from 174 to 169 and 66 to 57.
- [Changes by trial](real/changed-trials.csv) locate two prevented departures on piano D♭2 and three on straight-muted trumpet. Three new final confirmations came from the piano. Four electric-guitar trials still departed but avoided a sustained run above 1 cent. The trumpet did not acquire three new strict final confirmations. The nine reductions cannot be interpreted as nine independent successful retunings. Of the 72 remaining unresolved cases, 51 ended beyond 1 cent, 15 reentered late, two were within 1 cent without a strict confirmation and four lacked endpoint support.
- The reserved 48 recordings retained 140 departures and 30 unresolved cases in 1,440 trials. Both 0.5- and 1-cent commands together still accounted for 128 departures. These tight windows remain a priority. The 540 separate oscillator commands yielded 531 arrivals, one departure and zero unresolved cases in all builds.
- [Reference sensitivity](real/control-summary.csv) gives a common historical mean absolute error of 2.67125, 2.66928 and 2.66304 cents. An untreated dev14 control gives 244 to 239 departures and 81 to 72 unresolved. The spectral guide covers only 41,368 common readings and 723 complete final triples. Its 334 departures and 265 unresolved cases were unchanged, while mean error fell from 4.87453 to 4.86665 cents. It supplies little independent support for the endpoint count.

### Families on both commands

Each family contributes 12 recordings and 360 movements. The last two columns compare counts against dev14. See [the complete trial ledger](real/scores.csv) for all rows. The [remaining list](real/remaining.csv) additionally includes the one oscillator departure.

| Family | Dev13 departures | Dev14 | Dev15 | Dev13 unresolved | Dev14 | Dev15 | Departure change | Unresolved change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Bowed | 43 | 43 | 43 | 10 | 10 | 10 | 0 | 0 |
| Brass | 36 | 31 | 28 | 25 | 20 | 17 | -3 | -3 |
| Free reed | 41 | 41 | 41 | 4 | 4 | 4 | 0 | 0 |
| Organ | 11 | 11 | 11 | 0 | 0 | 0 | 0 | 0 |
| Piano | 18 | 17 | 15 | 9 | 9 | 7 | -2 | -2 |
| Pitched percussion | 2 | 2 | 2 | 2 | 2 | 2 | 0 | 0 |
| Plucked | 27 | 27 | 27 | 13 | 13 | 9 | 0 | -4 |
| Woodwind | 74 | 74 | 74 | 23 | 23 | 23 | 0 | 0 |

## Start position, level and pitch

[Start cohorts](real/start-cohorts.csv) · [Start-by-start comparison](real/origins.csv) · [Affected cases](real/origin-edits.csv) · [Duration](real/horizons.csv)

We replayed the 252 dev13 departure conditions at nine sample positions. The 246 dev14 failures are a subset. These are deliberately hard cases with 2,214 starts. Both versions use a dev13 untreated reference at each offset. This differs from the historical scoring guide above. Counts from these two panels should never be added.

| dev14 failure cohort at nine starts | dev14 | dev15 |
|---|---:|---:|
| Arrived | 1,748 | 1,757 |
| Eligible | 1,708 | 1,717 |
| Departures on each build's clock | 757 | 763 |
| Unresolved on each build's clock | 311 | 311 |
| Departures on the shared eligible set | 757 | 754 |
| Unresolved on the shared eligible set | 311 | 304 |
| Runs beyond 5 cents | 82 | 79 |
| Final confirmations | 1,095 | 1,097 |

Five previous departures disappeared and eleven appeared. Nine newly eligible piano starts all departed, with seven unresolved. Two previously eligible electric-guitar starts lost final confirmation and added departures in Basic and Pro Strong. Both are at the same shifted origin. Comparing only the shared eligible set removes the nine new opportunities. **The raw nine-start count worsened.** The result on the common set cannot replace it.

### Additional sensitivity check after selection

The [495 streams](real/gain-pitch.csv) on the three sources responsible for the reductions comprise 135 controls, 24 original movements and 336 altered movements at three levels and five offsets including the original pitch. Relative to the dev14 reference, altered departures went from 61 to 81 and unresolved from 19 to 31. Severe runs fell from 15 to 13. The [control analysis](real/stress-controls.csv) localizes all 24 extra departures to one electric-guitar recording shifted up 19 cents. All six corresponding stationary controls changed too. The other 312 altered movements improved from 61 to 57 departures and 19 to 7 unresolved.

Using each build's own untreated trace, the 24 guitar cases have zero departures for both builds. Across all 336 altered movements this guide yields 61 to 57 and 19 to 7. A common output shift cancels in this test, which limits its use for judging stability. Half the difference between opposite commands provides another check. At +19 cents the mean absolute displacement error on 252 supported pairs rose from 0.02982 to 0.03156 cent. At the original pitch, the same contrast improved from 0.24255 to 0.08354 cent and opposed readings fell from 48 to zero. [Paired contrasts](real/control-contrast.csv) · [Example traces](real/guitar-offsets.csv). Both fixed and self-relative results are retained because these controls cannot establish absolute ground truth.

## Response, direction and simultaneous corrections

[Full response report](transfer/README.md) · [Priority observations](transfer/arbitration/summary.csv) · [Interruptions](transfer/arbitration/interrupt-summary.csv) · [Individual paths disabled](real/isolation-summary.csv)

The 10,782 streams per build include 8,856 historical streams, 774 additional movements on 43 sources outside the earlier transfer set, and 1,152 closely spaced turn and release cases. Target, tracking and recorded harmonic channels stayed identical across 735,120 callbacks per build. These panels overlap the settling tests. All 1,926 additional streams reproduced dev14 exactly. The aim is to rule out broad response damage, including on sources that did not motivate the change.

| Response measure | dev13 | dev14 | dev15 |
|---|---:|---:|---:|
| Net opposed readings at 100–240 ms out of 1,399 | 619 | 617 | 617 |
| Net correct readings | 559 | 564 | 564 |
| Opposed vs matched hold out of 1,395 | 79 | 73 | 73 |
| Confirmed reversals by 240 ms out of 288 | 214 | 217 | 217 |
| Cumulative retreats over 3 cents at 100–480 ms | 62 | 64 | 60 |
| Opposing steps over 1 cent | 184 | 184 | 184 |
| Opposing steps over 5 cents | 32 | 32 | 26 |

All 217 shared reversal confirmations retained dev14 timing (median 110.08 ms and P90 177.97 ms). The continuous panel retained 513 of 1,152 halfway crossings with a 168.54 ms median. Two of the four eliminated retreats occurred on chromatic harmonica and two on piano D♭2. The paired reversal error edged up from 10.18549 to 10.18611 cents. Nine opposing steps over 1 cent replaced nine at other times. A single Basic harmonica direction measured without the opposite command slowed from 223.94 to 271.60 ms. One reflected piano Pro Standard movement added a 6.58-cent opposing step. Strong and Basic removed seven over 5 cents. The muted horn checks at nine offsets retained 69 opposite readings among 2,835 and a 0.24172-cent displacement error.

Instrumentation reproduced production outputs for 576 reversal streams and 1,152 release streams in each of dev14 and dev15. There were zero dual writes. Only four historical reversal streams used the lead, all on one harmonica. No qualified plateau competed on these particular callbacks. The largest lead decreased from 5 to 3.35 cents and the maximum release age stayed at four callbacks. The natural trombone checks address competition separately.

On 216 supplemental interruption schedules for the harmonica, retreats over 3 cents fell from 53 to 29. The number of net opposed readings increased from 142 to 151 out of 647 and halfway hits fell from 22 to 21 out of 144. One same-direction continuation during a shallow dip lost confirmation. Actual second reversals stayed at 16 of 72.

## Beating and changes in harmonic balance

[Full interference report](safety/README.md) · [Fixed unisons](safety/unisons/summary.csv) · [Second turns](safety/reversal/summary.csv) · [Timbre](timbre/summary.csv)

The 9,022 retained plus 672 new interference trials showed no differences in tracked state, target or monitored harmonic channels. Of the 9,694 outputs, 109 differed in pitch from dev14. The separate 288 vibrato diagnostics replay a subset.

- Late stationary steps above 0.1 cent stayed at 0 for neighboring tones, 4,551 for wide pairs and 2,060 for fixed unisons. Late fixed-unison steps above 1 cent were 524, 525 and 524. At dips they stayed at 533, with 134 above 5 cents. The new second-turn sweep returned from 7,208 to 7,198 residual steps over 1 cent, equal to dev13.
- All 400 targeted split-pair outputs reproduced dev14. With the lower component dominant, 57 of 64 coordinated turns crossed halfway by 240 ms, with zero readings more than 1 cent ahead in the 100–240 ms window. With the upper component dominant, only 2 of 64 passed. The new difficult cancellation test had only 17 of 168 reversal hits in each version.
- Less visible motion does not guarantee better absolute accuracy. In the 1,728-trial trough sweep, stationary readings over 5 cents outside the physical interval increased from 962 to 987 out of 24,336. For moving carriers they increased from 6,114 to 6,116 out of 72,978. The wider report details the reed and vibrato tradeoffs.
- All 576 timbre controls retained their state signatures. The [216 bass](controls/bass.csv) and [144 swell](controls/swells.csv) cases matched dev14. Across [360 weak-root trials](controls/weak-summary.csv), one mixed waveform in three modes produced [nine less accurate readings](controls/weak-edits.csv), at most 2.25 cents worse. Their errors were already above 5 cents. The counts beyond 1 and 5 cents stayed unchanged.

## Nonstandard tuning and private captures

All [2,688 off-grid streams](offgrid/incremental.csv) matched dev14 on 152,782 callbacks across references from A4 390 to 490 Hz. Replaying three previously sensitive sources across nine origins yielded [378 matched inputs](offgrid/alignment-streams.csv) and 270 scored trials per build. No trial fields changed between dev14 and dev15 at these offsets.

The [81 private replays](controls/field-compare.csv) combine three extracts, three settings and nine starts. All 405,906 outputs matched dev14, as did all seven [scoring tables](controls/field-scores.csv). The [field profile](controls/field-summary.csv) retained 623 crossings and 485 timely responses in 675 movement windows. Of 351 endpoint windows, 190 held and 184 ended with three qualifying readings under the field protocol. These windows are dependent observations with an estimated guide. No reference sensor measured the absolute string frequency.

[Earlier private recordings](controls/older.csv) cover 12 concert harp, chromaharp, digital piano, electric guitar and kalimba excerpts. All 86,171 Standard-mode outputs matched dev14. These are separate from the three extracts above.

## Acquisition and instantaneous pitch stability

[Full instrument report](bank/README.md) · [Three versions](bank/three-versions.csv) · [Event thresholds](bank/thresholds.csv) · [Short reversals](bank/span.csv) · [Trombone traces](bank/plateau.csv)

The inventory covers 3,247 excerpts, 2,577 source files, 71 labels and five collections. The three builds produced the same acquisition results across 69,390 starts, with 60,126 nominal locks, 5,880 empty starts, 4,906 incorrect-note runs and 2,116 octave runs. These categories can overlap. The C6–C8 subset retained 9,090 locks in 10,944 starts. The 24,693 auxiliary trials also showed no detection sequence differences. Unchanged counts still leave missed notes and harmonic errors.

The candidate captured strobe digests across all main starts. The directly comparable subset contains 7,397 unique starts and 515,374 callbacks per build. All four monitored channels agreed. Historical data cover a subset of strobe starts. This limits direct three-version phase comparisons.

A brief excursion needs two opposite moves on one target. Its magnitude is the smaller step. It can flag real movement around a vibrato extremum as well as error. There were 2,350,058 eligible triples.

| Measurement | dev13 | dev14 | dev15 |
|---|---:|---:|---:|
| Excursions above 0.1 cent | 142,753 | 142,589 | 142,511 |
| Above 0.25 cent | 81,751 | 81,740 | 81,672 |
| Above 1 cent | 16,499 | 16,522 | 16,500 |
| Above 3 cents | 3,153 | 3,156 | 3,153 |
| Above 5 cents | 973 | 973 | 973 |
| Opposing travel above 1 cent over four hops | 83,022 | 83,183 | 83,030 |
| Retreat above 1 cent over four hops | 45,689 | 45,757 | 45,693 |

The 23 extra dev14 events above 1 cent disappeared. One new 1.434-cent excursion on a D3 electric guitar in Pro Strong left the count one above dev13. The residual correction moved the center reading from −1.065 to −2.556 cents, with neighbors near −1.00 and −1.12. The long-window guide favors different builds depending on its time alignment. Ocarina and muted trumpet recovered their dev13 counts of 26 and 204. Changes versus dev14 affected 264 samples in 102 starts from 20 excerpts. Ordinary single steps above 0.1 cent increased by 39, while those above 1 cent decreased by 53.

On the natural D4 trombone, two of the three relevant start offsets entered the plateau two callbacks earlier, replacing a reversal proposal. At the third offset a 10.81-cent step remains. This distinction matters because the controlled reversal streams did not exercise the same competition.

**Reference timing matters.** On the nearest natural reference, correct readings rose by one to 59,757 and opposed readings stayed at 61,758. At a 1.5-hop lag, correct fell by 15 to 69,769 and opposed increased by 20 to 52,447, including a net 18 on three alto saxophone vibrato clips. Of 493,614 supported natural guide readings, those within 1 cent fell from 157,806 to 157,802 and those within 5 cents fell from 322,511 to 322,506. Controlled trials with known imposed movements are the stronger evidence about turn direction.

## Endpoint and duration limits

On the 21,870 shared post-arrival readings, mean absolute error fell from 0.36410 to 0.35686 cent and strict misses fell from 2,265 to 2,229. Among unresolved trials, the 57 last readings beyond 1 cent comprised 40 lagging and 17 overshooting in dev14. The 51 in dev15 comprise 34 lagging and 17 overshooting. The [isolation study](real/isolation-summary.csv) uses 21 edited real streams, ten variants and no unedited controls. It identifies which correction changed an outcome on those inputs. It cannot estimate a population error rate.

The [longer observations](real/horizons.csv) use 192 signed movements on the original 96 excerpts played 800 cents lower to extend their duration, plus 72 oscillator controls. This changes the acoustic task. All three builds had 22 departures and 12 unresolved cases on the extended real panel. Strict final confirmations at 600, 900 and 1,200 ms were 98 of 166, 104 of 160 and 95 of 162 with supported endpoints. The corresponding oscillator counts were 70, 71 and 71 of 72. On the separate standard-duration oscillator panel one tone22 callback regressed by 2.25 cents without changing the trial outcome.

## Development decision

Keep the revision as a **development candidate**. The main clock gains and recovered reversal stability justify further testing. The offset, alternate reference, reed cancellation and harmonica results preclude a blanket claim of non-regression. Priorities for the next build are the newly observed electric-guitar residual, the downward and small-change cases, the delayed harmonica continuation and the remaining 19 severe post-turn runs. Keep held-out recordings and shared eligibility checks visible. Use independent measurements during live turns before interpreting the relative-control gains as improved pitch accuracy.
