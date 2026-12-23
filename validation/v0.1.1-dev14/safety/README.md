# MONO motion, interference and strobe checks

[Methods and replay](../../../tests/v0.1.1-dev14/safety/README.md) · [Authenticated comparison inputs](baselines.csv) · [Offline check](../../../tests/v0.1.1-dev14/safety/check.py)

## Development screen

The [split-motion screen](split-ablation.csv) isolates implementation choices on dev13. Each row has eight fixed controls, 64 coordinated turns and 64 lower-component turns, all with the lower component dominant. The 270-input fixed sweep was run separately on the reference builds and the last two designs. Empty cells mean that sweep was omitted for an intermediate experiment. These are diagnostic variants. The deployed build also includes other MONO work and has its own measurements below.

The first defect came from adding an old offset to a carrier already catching up. Subtracting that progress eliminated 15 instances of overshoot exceeding 1 cent between 100 and 240 ms after movement began. It left all 42 small backward steps after the stop. Allowing more variation in measured speed when the upper three orders agreed closely on center and direction recovered four more sustained midpoint crossings. By itself it raised the backward-step count to 63. Reducing the prediction to 1.55 hops gave a lower mean absolute error of 0.283 cent, but one lower-component turn then produced a backward step above 1 cent.

Scaling the lead by remaining motion and using a bounded handoff reduced backward steps to 31 on coordinated movement and 29 on lower-only movement. Applying this handoff to every split altered 11 fixed streams and increased steps above 0.1 cent around minima from 1,412 to 1,470. Requiring a verified prediction in the preceding eight hops restored the complete fixed sweep to the original streams while preserving the targeted motion results. The separate 312-case transfer panel also reproduced every dev13 output in the isolated test. This absence of change limits what the targeted result says about transfer to other pitches.

## Modulation

The [new matched panel](modulation/summary.csv) includes 48 controls and 192 movements with even/odd amplitude changes, an imposed common trough or an overlapping vibrato. All 5,415 scheduled observations were tracked in each build. The motion residual subtracts the known commanded displacement and the matched control response. Differences in this table are small.

| Metric | dev12 | dev13 | dev14 |
|---|---:|---:|---:|
| Opposing raw steps above 0.1 cent during motion, 672 pairs | 81 | 85 | 81 |
| Opposing steps in first 160 ms after stop, 1,068 pairs | 164 | 164 | 164 |
| Opposing steps 160–430 ms after stop, 2,016 pairs | 252 | 250 | 249 |
| Mean absolute displacement error, first 160 ms after stop, cents | 2.35190 | 2.35246 | 2.35246 |
| Mean absolute displacement error, 160–430 ms after stop, cents | 0.79938 | 0.80134 | 0.80142 |
| Control residual steps above 1 cent, late, 504 pairs | 31 | 32 | 32 |

The late error against the control increased by 0.00008 cent from dev13. One extra control step above 1 cent against dev12 remains on the 164.3 Hz vibrato case. No control residual step count changed from dev13. Each deliberate movement is a known frequency change on synthetic oscillators. A step opposite that direction after the stop can be a return from overshoot.

## Split response

The [400-trial paired panel](mirror/summary.csv) tests both dominant envelopes, movements of each line in isolation and common shifts of both. The following results refer to the 64 common shifts with the lower line dominant. The 75 ms movement spans ±0.25, ±1, ±2 or ±5 cents. [Three successive midpoint observations](mirror/signed-response.csv) within 240 ms count as a hit. [Error against the fixed control](mirror/displacement.csv) counts the measured change relative to each turn's unshifted twin. [Matched contrast](mirror/contrast.csv) compares the two opposite turns and cancels common bias.

| Metric | dev12 | dev13 | dev14 |
|---|---:|---:|---:|
| Upward hits, out of 32 | 28 | 29 | 29 |
| Downward hits, out of 32 | 22 | 24 | 28 |
| Median time for hits, ms | 162.18 | 140.46 | 138.37 |
| Opposite steps above 0.1 cent while moving, 128 pairs | 0 | 0 | 0 |
| Opposite steps above 0.1 cent after stopping, 448 pairs | 29 | 42 | 31 |
| Above 1 cent ahead of target, 100–240 ms, 384 readings | 0 | 15 | 0 |
| Above 1 cent behind target in the same window | 94 | 61 | 24 |
| Mean absolute displacement error upward, cents | 0.8088 | 0.3966 | 0.2567 |
| Mean absolute displacement error downward, cents | 0.9486 | 0.8417 | 0.4028 |
| Pooled mean absolute error, 100–240 ms, cents | 0.8787 | 0.6192 | 0.3297 |
| Pooled mean absolute error, 240–450 ms, cents | 0.0788 | 0.0874 | 0.0704 |
| Matched contrast mean absolute error, 100–240 ms, cents | 0.8764 | 0.4313 | 0.3183 |

[Paired trial outcomes](mirror/matched.csv) show no lost midpoint hits against dev13. Of the 53 retained, two were earlier and 51 occurred at the same time. The median change among retained hits was zero. Thirteen turns had fewer opposing steps after the stop, five had more, and 46 had the same count. On lower-component-only turns the count fell from 61 to 29 over 448 pairs, retaining 57 midpoint hits. Movement of one line in a mixture is inherently ambiguous for a single-pitch tuner.

When the upper line dominates, only 2 of 64 common turns passed the sustained midpoint test in each version. The limited transfer of the improvement remains an important constraint. The targeted result should be interpreted alongside the separate instrument-family and independent-pair measurements.

The [312 independent pair trials](held/summary.csv) retained 20 of 48 coordinated hits with the lower line dominant and 12 of 48 with the upper line dominant. The complete dev14 engine changed 14 streams compared with dev13. Thirteen share the same changed prefix at 173.17 Hz before movement. Only one measurement changed after the start of a turn. In the upper-only +5 cent trial at 1,552.33 Hz, the reading at 420 ms moved from 5.279 to 5.001 cents relative to the mixture center. Both values were inside the physical interval.

The [270 stationary neighbors](fixed/summary.csv) reproduce the full output streams of both references. Steps over 0.1 cent held at 1,412 out of 7,630 tracked pairs near minima and zero out of 3,720 late pairs. The largest late step remained 0.0774 cent. The result is specific to that stationary sweep.

## Bass reversal confirmation

The initial dev14 trial accepted a brief coincidence of four upper partials as evidence of pitch motion. On a 60.649 Hz pair in Standard mode this moved one reading from +1.460 to +0.398 cents between +1.583 and +1.290 cents relative to the pair center. Its largest current spread was only 0.469 cent, but on the preceding hop the sixth partial was moving the wrong way with a spread of 22.27 cents. On the 46.12 Hz unison, the fifth partial had a similar conflict.

The final implementation checks the preceding hop at the current guide. The [per-order measurements](bass-markers.csv) record the same 22 current-hop candidates for both versions. The table uses the lowest level among all four orders, all modes and all indicated hops, divided by the gate for that hop. Spread columns use the largest measured spread for an individual order. Counts refer to accepted adjustments.

| Input | Hops | Previous minimum level | Current minimum level | Previous max spread, cents | Current max spread, cents | Prior conflict | Trial e250143f | Final 5d6569ca |
|---|---|---:|---:|---:|---:|---|---:|---:|
| Fixed pair, 60.649 Hz | 62 | 2.70 | 4.85 | 22.286 | 0.469 | 6f | 3 | 0 |
| Fixed unison, 46.12 Hz | 61 | 1.82 | 7.48 | 152.217 | 0.446 | 5f | 3 | 0 |
| Recorded tuba, quick and reverse | 59–62 | 2.14 | 2.23 | 1.035 | 1.032 | None | 16 | 16 |

Raising the current level threshold enough to reject the two stationary examples would also discard the tuba adjustments. Both synthetic conflicts failed the preceding direction and spread checks. These examples alone do not establish the individual necessity of both checks. The [clean output hashes](bass-signals.csv) show one changed pitch callback for each synthetic input and mode. Both fixed pairs recovered the entire dev12 and dev13 streams in all three modes. All six tuba streams were unchanged. The 16 retained activations came from four successive hops on each of two trajectories in Standard and Basic. Pro Strong produced no candidate on this recording in either build. These are dependent observations of one source recording.

## Legacy beat and strobe panel

The [2,640-input panel](beats/identity.csv) emits 207,120 callbacks per release. All non-pitch columns were unchanged. [All 10,560 strobe rows](beats/tables.csv) and 660 original stationary score rows matched dev12 exactly. The original stationary score has a coarser tolerance than the [step counts](beats/steps.csv).

| Stationary, multiple components only | dev12 | dev13 | dev14 |
|---|---:|---:|---:|
| Steps above 0.1 cent within 48 ms of the scheduled minimum, 1,998 pairs | 671 | 671 | 671 |
| Steps above 0.05 cent in the 1.01–1.51 s tail, 13,196 pairs | 5,814 | 5,823 | 5,814 |
| Above 0.1 cent, same tail | 4,551 | 4,563 | 4,551 |
| Above 0.25 cent, same tail | 2,931 | 2,937 | 2,931 |
| Above 1 cent, same tail | 1,076 | 1,076 | 1,076 |
| Above 5 cents, same tail | 225 | 225 | 225 |
| Total absolute step size in that tail, cents | 5,243.39 | 5,245.93 | 5,243.39 |
| Above 0.1 cent over 0.61–1.51 s, 24,311 pairs | 9,068 | 9,080 | 9,070 |
| Above 1 cent, same full window | 2,169 | 2,169 | 2,170 |

The [per-stream comparison](beats/direct.csv) attributes the 12 removed crossings above 0.1 cent to 1,082.43 Hz and 165.78 Hz pairs, each with two adjacent steps in three modes. The [callback audit](beats/changes.csv) finds no stationary pitch changes relative to dev12 in the tail. Two other three-component signals changed earlier. The 165.78 Hz case in Standard mode at 0.720 seconds gained a +2.25-cent correction followed by +1.25 and +0.25 cents. It contributed the extra step exceeding 1 cent in the full window and [lost one reading within 5 cents of a physical component](beats/trial-edits.csv).

Across [924 common ramps and reversals](beats/signed.csv), the movement window retained 1,992 opposing steps above 0.1 cent, 610 above 1 cent and 170 above 5 cents in 10,731 pairs. After the turn, opposing steps above 1 cent were 884, 886 and 886 respectively out of 18,480 pairs. Above 0.1 cent they rose from 3,080 to 3,085 to 3,088. The 139 steps above 5 cents were unchanged. These aggregate counts include jumps and corrections on ambiguous mixtures.

## Additional unisons

The [864 trials](unisons/summary.csv) exercise 12 pitches, 2 or 3 voices, four level balances and three modes. For each of 288 fixed controls the suite also moves the lowest voice alone and then all voices together. Dip steps end within 48 ms of a measured minimum of the known fundamental envelope. The late window starts at 1.1 s.

| Fixed mixtures | dev12 | dev13 | dev14 |
|---|---:|---:|---:|
| Steps over 0.1 cent near dips, 4,751 pairs | 1,895 | 1,895 | 1,895 |
| Over 1 cent near dips | 533 | 533 | 533 |
| Over 5 cents near dips | 134 | 134 | 134 |
| Steps over 0.1 cent late, 5,451 pairs | 2,060 | 2,066 | 2,060 |
| Over 1 cent late | 524 | 524 | 525 |
| Over 5 cents late | 91 | 91 | 91 |
| Total absolute step size late, cents | 2,521.64 | 2,526.51 | 2,525.22 |
| Over 0.1 cent from 120 ms onward, 17,162 pairs | 7,865 | 7,873 | 7,868 |
| Over 1 cent from 120 ms onward | 2,024 | 2,024 | 2,029 |

The [step audit](unisons/fixed-step-changes.csv) identifies five added steps over 1 cent. Standard mode gained one on scene 30 at 132.6 Hz and one on scene 33 at 196.52 Hz. Scene 38 at 196.52 Hz added one in each mode. The first occurs at 1.210 seconds. The others occur between 0.546 and 0.584 seconds. The reversal correction adds +2.25 cents, then +1.25 and +0.25 on successive observations. The 132.6 Hz readings remain in the physical interval. This is a residual momentary stability cost on stationary inputs whose lower harmonics temporarily agree on a displacement.

When all voices move together, the displacement error from 0.9 through 1.1 seconds was 2.49250, 2.49243 and 2.49250 cents over 2,413 matched readings. Late steps over 0.1 cent rose from 2,232 to 2,236 to 2,239 and those over 1 cent from 515 to 515 to 518. Each version had 95 over 5 cents. When only the lowest voice moves, late steps over 0.1 cent rose from 2,605 to 2,605 to 2,611. The counts above 1 cent and 5 cents held at 690 and 125.

## Recorded cancellations

The [recorded panel](recorded/comparison.csv) uses 16 recordings from eight families. Each source is replayed alone and with two strengths of a pitch-shifted, phase-cancelling copy. The solo reference, the manipulated control and the source's natural fluctuations all contribute to the results. The two overlaid sources belong to the same recording.

| Metric | dev12 | dev13 | dev14 |
|---|---:|---:|---:|
| Paired stationary steps over 0.1 cent at minima, 378 pairs | 145 | 146 | 146 |
| Paired stationary steps over 1 cent / 5 cents, same window | 45 / 15 | 45 / 15 | 45 / 15 |
| Paired stationary steps over 0.1 cent during recovery, 456 pairs | 228 | 228 | 228 |
| Paired stationary steps over 0.1 cent late, 858 pairs | 634 | 634 | 634 |
| Paired movement hits, 480 trials | 352 | 352 | 352 |
| Median paired response, ms | 111.70 | 111.70 | 111.70 |
| Solo movement hits, 240 trials | 183 | 183 | 184 |
| Median solo response, ms | 159.79 | 159.79 | 160.42 |
| Paired movement tail error vs solo, 3,534 readings, cents | 4.62669 | 4.62641 | 4.62008 |
| Paired movement tail above 5 cents vs solo | 848 | 848 | 844 |

The [one remaining small step above dev12](recorded/microsteps.csv) near a stationary minimum is in pitched percussion. There were no new such steps against dev13. The solo median includes a new Basic chromatic harmonica reversal hit at 219.29 ms. One retained hit on the same instrument was 23.83 ms earlier and no retained hit became slower. This suite times the first of three consecutive readings past halfway. The split-motion suite above records the third reading, so their absolute latencies should be kept separate. All 120 [late accordion and harp playbacks](late-identity.csv) were unchanged.

## Controlled cancellation tests

The two cancellation panels pair a fixed carrier with a control whose upper partial moves alone, then impose a true turn on both. Arrival timing starts at the center of the programmed ramp and uses the first of three observations past halfway relative to the control. A departure in this panel requires three consecutive observations more than 1 cent beyond the outer physical component, after three consecutive observations within 1 cent of that interval. The separate long-stop benchmark uses different trajectories and scoring.

| Test | dev12 | dev13 | dev14 |
|---|---:|---:|---:|
| Deep cancellation, movement hits out of 216 | 216 | 216 | 216 |
| Median arrival relative to ramp center, ms | 176.92 | 176.92 | 176.92 |
| Movement departures among 216 acquired | 22 | 22 | 22 |
| Movement readings over 5 cents outside the interval, 12,096 observations | 996 | 996 | 984 |
| Trough panel, movement hits out of 1,296 | 1,224 | 1,224 | 1,224 |
| Median arrival relative to ramp center, ms | 194.56 | 194.56 | 194.56 |
| Movement departures among 1,258 acquired | 184 | 184 | 184 |
| Movement readings over 5 cents outside the interval, 72,978 tracked observations | 6,116 | 6,116 | 6,114 |
| Stationary carrier readings over 5 cents outside the interval, 24,336 observations | 987 | 987 | 962 |

The [deep panel](deep/microsteps.csv) retained six steps over 0.1 cent and none over 1 cent across 936 stationary-carrier pairs at the minimum. In the [trough panel](trough/microsteps.csv), 457 of 1,728 such pairs exceeded 0.1 cent, 69 exceeded 1 cent and 21 exceeded 5 cents in every version. This test includes large register errors, so a stable count still leaves important failures.

At 168–398 ms after the trough, the same control groups had 1,302, 1,305 and 1,299 steps over 0.1 cent among 4,176 pairs. The counts above 1 cent rose from 259 to 259 to 265, while all three had 50 steps above 5 cents. All six additional steps above 1 cent occur on the [163.52 Hz equal-level reed](trough/changed.csv), cases 624–629. This affects one stationary and one upper-only waveform in each of three modes. The same waveform can yield fewer readings outside the true interval and still have larger changes between readings.

## Extended scene sweep

The [1,152 extended playbacks](expanded.csv) include fixed pairs, a moving component, a common turn, isolated root or upper-partial changes, single tones and vibrato with or without release. This suite measures the step in observed pitch minus the midpoint of the instantaneous physical interval. It includes active movement, onset, release and decay.

| Full window starting at 100 ms | dev12 | dev13 | dev14 |
|---|---:|---:|---:|
| Missing readings among 109,941 scheduled positions | 2,264 | 2,264 | 2,264 |
| Over 1 cent outside the physical interval | 25,845 | 25,845 | 25,838 |
| Over 5 cents outside | 15,586 | 15,586 | 15,584 |
| Over 50 cents outside | 3 | 3 | 3 |
| Residual steps above 1 cent, 107,258 pairs | 21,418 | 21,415 | 21,434 |
| Residual steps above 5 cents | 10,445 | 10,445 | 10,449 |

Compared with dev13, vibrato release contributed six extra residual steps over 1 cent, including four over 5 cents. Sustained vibrato contributed the other 13 extra steps over 1 cent. The 144 stationary waveforms reproduced the dev13 outputs, including all three large errors above 50 cents. Across all 16,299 near-minimum pairs, counts above 1 and 5 cents held at 2,115 and 567.

## Coverage and interpretation

The [playback inventory](inventory.csv) compares 9,022 native trials per engine on 11 panels using matched input digests. All dev14 playbacks used the final 5d6569ca archive. The two older versions use verified archive data on unchanged tests and fresh measurements on the modulation panel. The output changed on 275 trials against dev12 and 260 against dev13. No tracked-state, target or recorded harmonic-channel signature changed in any panel. The direct strobe comparison includes all four harmonic rows for every historical beat trial. These tests do not measure a rendered Android display, microphone preprocessing or end-to-end latency.

The split-response gains transfer unevenly. The former extra small steps in the historical stationary tail have cleared. The fixed unison and delayed trough checks still reveal occasional larger corrections, and vibrato release remains a concern. Mode repetitions and shared source material keep these trial counts from representing independent samples of all performances.
