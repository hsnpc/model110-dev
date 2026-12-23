# MONO interference, turning response and vibrato

[Reproduction and definitions](../../../tests/v0.1.1-dev15/safety/README.md) · [Reference checks](baselines.csv) · [Playback identities](inventory.csv)

The original 9,022 native trials cover eleven panels. The new 672 trials test a second turn against its own matched hold during partial cancellation. The 288 vibrato and release streams are a diagnostic subset of the extended sweep. The data include repeated modes and matched variants of the same source. A count of streams or callbacks should never be interpreted as a count of independent recordings.

The older results use authenticated raw captures, direction and step counts recomputed on the same inputs, and fresh native measurements for the new and supplementary analyses. Both historical beat archives also passed regeneration of waveform digests and verification of every output table. The playback inventory uses the native core digests for dev13, dev14 and dev15. Callback measurements start at the native input and exclude device capture, display and user-interface latency.

## New paired reversal panel

The [672-trial panel](reversal/summary.csv) uses two amplitude orderings, 12 pitches, four command paths and seven types of interference. These include shallow and deep dips, one vibrato peak or valley overlapping the handoff, tremolo and an even/odd gain exchange. Every baseline and candidate tracked all 17,136 scheduled readings.

| Residual steps over 1 cent, 4,116 adjacent pairs per path | dev13 | dev14 | dev15 |
|---|---:|---:|---:|
| No commanded turn | 1,451 | 1,454 | 1,451 |
| First turn followed by a hold | 1,684 | 1,684 | 1,684 |
| Genuine reversal | 2,122 | 2,126 | 2,122 |
| Continued turn in the same direction | 1,941 | 1,944 | 1,941 |
| Total, 16,464 pairs | 7,198 | 7,208 | 7,198 |

The 4,693 residual steps above 3 cents and 3,395 above 5 cents were unchanged. There were [16 edited streams against dev14](reversal/changes.csv), all at 165.783 Hz. On the no-turn path, raw steps above 0.1 cent rose from 2,114 to 2,118 and the mean absolute late error against the center rose from 10.347 to 10.352 cents. A physically valid outer component can deviate from the center even when it is stable.

All versions reached halfway by 240 ms in 17 of 168 genuine reversals and 25 of 168 continuations. The lower component was dominant on four of the 17 reversal hits and 11 of the 25 continuation hits. The sustained hit requires three readings past halfway relative to the matched hold. This is a deliberately difficult cancellation near the second turn. The reversal changes did little to close the gap on that geometry.

The 100–240 ms windows each offered 1,008 matched readings. All builds had 99 opposed on returns and 154 on continuations. Among 2,016 overlapping windows per path, retreats above 3 cents over two to four callbacks held at 192 and 159 respectively. This panel has its own timing and controls and should be kept separate from the recorded-source direction panel.

## Unisons

The [864 unison trials](unisons/summary.csv) compare 288 fixed controls with two motion conditions. The fixed late window starts at 1.1 seconds. The full window starts at 120 ms.

| Fixed mixtures | dev13 | dev14 | dev15 |
|---|---:|---:|---:|
| Steps over 0.1 cent near dips, 4,751 pairs | 1,895 | 1,895 | 1,895 |
| Over 1 cent near dips | 533 | 533 | 533 |
| Over 5 cents near dips | 134 | 134 | 134 |
| Steps over 0.1 cent late, 5,451 pairs | 2,066 | 2,060 | 2,060 |
| Over 1 cent late | 524 | 525 | 524 |
| Over 5 cents late | 91 | 91 | 91 |
| Total absolute step size late, cents | 2,526.51 | 2,525.22 | 2,521.60 |
| Over 0.1 cent in the full window, 17,162 pairs | 7,873 | 7,868 | 7,865 |
| Over 1 cent in the full window | 2,024 | 2,029 | 2,024 |

The [20 changed stationary steps](unisons/fixed-step-changes.csv) cover five streams. At 132.6 Hz in Standard mode, a 2.548-cent step at 1.210 seconds fell to 0.298 cent. Four earlier crossings disappeared at 196.52 Hz, one in Standard and three on the same waveform in all modes. The full-window 1,945 readings beyond the physical interval by more than 1 cent were unchanged. The gain here is smoother motion.

When all voices moved together, full-window steps over 1 cent fell from 2,208 to 2,201. When the lowest voice alone moved, they fell from 2,344 to 2,338. Each returns to the dev13 count. The coordinated displacement error from 0.9 through 1.1 seconds held at 2.49250 cents in dev14 and dev15 across 2,413 supported readings.

## Split pairs and adjacent controls

All 400 [targeted pair streams](mirror/summary.csv) matched dev14. The table follows the 64 coordinated turns with the lower member dominant. [Signed response](mirror/signed-response.csv) needs three consecutive midpoint observations by 240 ms. [Displacement error](mirror/displacement.csv) compares the measured shift relative to the fixed twin against programmed movement.

| Metric | dev13 | dev14 | dev15 |
|---|---:|---:|---:|
| Rising midpoint hits out of 32 | 29 | 29 | 29 |
| Falling midpoint hits out of 32 | 24 | 28 | 28 |
| Median confirmation, ms | 140.46 | 138.37 | 138.37 |
| Opposing steps above 0.1 cent after stopping, 448 pairs | 42 | 31 | 31 |
| Ahead by over 1 cent at 100–240 ms, 384 readings | 15 | 0 | 0 |
| Behind by over 1 cent at 100–240 ms | 61 | 24 | 24 |
| Mean absolute displacement error at 100–240 ms, cents | 0.61917 | 0.32972 | 0.32972 |

With upper dominance the coordinated hit count remains 2 of 64. For the [312 independent trials](held/matched.csv), all three builds had 20 of 48 coordinated hits under lower dominance and 12 of 48 with the upper line dominant. The 13 edited streams against dev14 share a change before the imposed turn. The [post-turn callback table](held/dev15-frames.csv) matches dev14 exactly.

All [270 neighboring stationary traces](fixed/summary.csv) reproduce both references. Near minima, 1,412 of 7,630 steps exceeded 0.1 cent and 46 exceeded 1 cent. Among 3,720 late pairs the peak was 0.0774 cent, leaving zero steps above 0.1 cent.

All 240 original [modulation trials](modulation/summary.csv) matched dev14. There were 81 opposing steps over 0.1 cent during movement, 164 in the first 160 ms after stopping and 249 in the following 270 ms. The latter had mean absolute displacement error of 0.80142 cent.

## Extended scenes and vibrato

The [extended sweep](expanded.csv) measures 1,152 controlled signals including interference, vibrato, tapering vibrato, isolated partial changes and short pitch turns. The full window begins 100 ms after onset. A residual step is the size of the change in pitch error relative to the programmed interval midpoint.

| Metric | dev13 | dev14 | dev15 |
|---|---:|---:|---:|
| Missing readings among 109,941 scheduled positions | 2,264 | 2,264 | 2,264 |
| Over 1 cent beyond the physical interval | 25,845 | 25,838 | 25,842 |
| Over 5 cents beyond the interval | 15,586 | 15,584 | 15,586 |
| Over 50 cents beyond the interval | 3 | 3 | 3 |
| Residual steps over 1 cent, 107,258 pairs | 21,415 | 21,434 | 21,418 |
| Residual steps over 5 cents | 10,445 | 10,449 | 10,445 |
| Sustained vibrato steps over 1 cent, 12,249 pairs | 11,212 | 11,225 | 11,215 |
| Tapering vibrato steps over 1 cent, 15,788 pairs | 3,903 | 3,909 | 3,903 |
| Tapering vibrato steps over 5 cents | 2,192 | 2,196 | 2,192 |

The residual step count moved toward dev13. Three extra steps over 1 cent remain during sustained vibrato. On tapering vibrato, smoother steps coincide with a small loss of instantaneous accuracy. [Paired waveforms](expanded-changes.csv) show that four more readings exceeded 1 cent and two more exceeded 5 cents against dev14. All six threshold changes in the net counts come from indices 4, 8 and 36. Across all 16,299 near-minimum pairs, counts above 1 and 5 cents held at 2,115 and 567.

The supplementary [vibrato analysis](vibrato/summary.csv) independently replayed 288 waveforms per build. The driver output hashes matched their original extended-sweep traces. The 144 sustained inputs had ±14-cent vibrato. A sinusoid fitted on the 1.02–2.10 s interval gave a median amplitude of 3.1615 cents for all builds. Median phase lag was 53.724, 53.591 and 53.591 ms respectively. One 2.2 Hz setting in its three modes [lost 0.044 cent in fitted amplitude and added 1.25 ms of lag](vibrato/deltas.csv) against dev14. Each of those three fits returned to the dev13 result.

| Vibrato rate, 36 streams each | dev15 median amplitude, cents | dev15 median phase lag, ms |
|---|---:|---:|
| 2.2 Hz | 9.103 | 64.64 |
| 4.6 Hz | 3.223 | 55.98 |
| 5.2 Hz | 2.281 | 53.59 |
| 6.3 Hz | 1.190 | 51.89 |

The output pitch already attenuates fast vibrato substantially. The phase estimate is wrapped and can be unreliable at low amplitude. It measures modulation in the reported pitch, separate from the optical channel and device latency. Among the 144 tapering cases, the steady window retained 6,263 tracked pairs and zero residual steps above 1 cent. There were 132 unsupported readings in 6,537 scheduled positions.


## Historical beats and strobe

The [2,640-trial sweep](beats/identity.csv) captured 207,120 callbacks per engine. Every non-pitch field, all [10,560 harmonic strobe rows](beats/tables.csv) and all 660 original stationary score rows were unchanged. The [fine stationary check](beats/steps.csv) counts changes below the resolution of the original scores.

| Fixed mixtures | dev13 | dev14 | dev15 |
|---|---:|---:|---:|
| Steps over 0.1 cent from 0.61–1.51 s, 24,311 pairs | 9,080 | 9,070 | 9,068 |
| Over 1 cent | 2,169 | 2,170 | 2,169 |
| Over 5 cents | 413 | 413 | 413 |
| Steps over 0.1 cent from 1.01–1.51 s, 13,196 pairs | 4,563 | 4,551 | 4,551 |
| Over 1 cent | 1,076 | 1,076 | 1,076 |
| Over 5 cents | 225 | 225 | 225 |

The [165.78 Hz three-voice mixture](beats/changes.csv) in Standard returns to dev13 at 0.720–0.767 s. A separate two-voice mixture at the same center retains its dev14 result in three modes, with [one fewer reading within 5 cents of a component](beats/trial-edits.csv) than dev13 in each mode. On single-component movement, dev15 lost the dev14 improvement of two steps above 5 cents on trials 415–416 and four readings within the 5-cent tolerance on trial 750.

For [924 coordinated commands](beats/signed.csv), all builds had 1,992 opposed steps over 0.1 cent during motion among 10,731 pairs. In the tail, those counts moved from 3,085 to 3,088 to 3,082 among 18,480 pairs. All six steps removed from dev14 followed ascending commands. Mean tail displacement error was 11.49267, 11.49225 and 11.49263 cents respectively. Fewer small opposed steps do not guarantee closer tracking of the commanded frequency.

## Synthetic cancellations

Each sweep includes stationary carriers, an upper partial moving by itself, and true turns with and without the conflicting partial. Arrival uses the first of three midpoint readings against the matched control, timed from the center of the programmed movement. Departure requires three consecutive readings more than 1 cent outside the physical interval after three consecutive readings within that tolerance. The recorded-source long-stop benchmark has its own definition.

On [432 deep cancellations](deep/microsteps.csv), all three builds had six stationary-carrier steps over 0.1 cent and none over 1 cent in 936 pairs near the minimum. Each reached 216 of 216 movement targets with a median arrival of 176.92 ms and 22 departures. Among 12,096 motion readings, 996, 984 and 996 respectively exceeded the physical interval by over 5 cents. The 12 additional readings against dev14 came from [one waveform in three modes](deep/changed.csv), a 3-cent turn at 140.70 Hz with a conflicting second partial.

The [1,728-trial trough sweep](trough/microsteps.csv) reached 1,224 of 1,296 movement targets with a 194.56 ms median arrival and had 184 departures among 1,258 initially acquired cases in each version. The 432 stationary carriers include 216 with one displaced upper partial.

| Metric | dev13 | dev14 | dev15 |
|---|---:|---:|---:|
| Stationary-carrier steps over 0.1 cent at the minimum, 1,728 pairs | 457 | 457 | 457 |
| Over 1 cent at the minimum | 69 | 69 | 69 |
| Over 5 cents at the minimum | 21 | 21 | 21 |
| Over 0.1 cent at 168–398 ms after the trough, 4,176 pairs | 1,305 | 1,299 | 1,302 |
| Over 1 cent at 168–398 ms | 259 | 265 | 259 |
| Over 5 cents at 168–398 ms | 50 | 50 | 50 |
| Stationary-carrier readings over 5 cents outside the interval, 24,336 tracked | 987 | 962 | 987 |
| Moving readings over 5 cents outside, 72,978 tracked | 6,116 | 6,114 | 6,116 |

The dev14 increase of six steps over 1 cent cleared on the [equal-level reed, cases 624–629](trough/changed.csv). Three steps over 0.1 cent returned among cases 624–626. The increase in instantaneous errors beyond the interval came from the 163.52 Hz reed at both level ratios and two moving 469.63 Hz reed trials. Minimum and late windows here classify steps by the pair midpoint. The longer tail in the per-trial change file follows the end of the programmed turn.

## Recorded cancellations and delayed adjustments

The [864 trials](recorded/comparison.csv) use 16 recordings across eight families. Each is played alone and with two strengths of a transposed, phase-cancelling copy. Paired tail error measures the difference from the same source played alone. Natural pitch fluctuations remain in each reading.

| Metric | dev13 | dev14 | dev15 |
|---|---:|---:|---:|
| Paired stationary steps over 0.1 cent at minima, 378 pairs | 146 | 146 | 146 |
| Over 1 cent at minima | 45 | 45 | 45 |
| Over 5 cents at minima | 15 | 15 | 15 |
| Over 0.1 cent at recovery, 456 pairs | 228 | 228 | 228 |
| Over 0.1 cent late, 858 pairs | 634 | 634 | 634 |
| Paired movement hits among 480 | 352 | 352 | 352 |
| Median paired response, ms | 111.70 | 111.70 | 111.70 |
| Solo hits among 240 | 183 | 184 | 184 |
| Median solo response, ms | 159.79 | 160.42 | 160.42 |
| Mean movement tail error vs solo, 3,534 readings, cents | 4.62641 | 4.62008 | 4.62072 |
| Movement tail over 5 cents vs solo | 848 | 844 | 844 |

Only the Basic chromatic harmonica solo reversal stream changed against dev14. Its arrival remained 219.29 ms, and it was the source of the small movement tail error change relative to both paired copies. The separate Basic entry remained 23.83 ms faster than dev13. This panel times the first in a sequence of three qualifying readings. Split-pair timings use the third.

All [120 late accordion and harp playbacks](late-identity.csv) matched both previous builds.

## Coverage and limits

The [12-panel inventory](inventory.csv) compares the final dev15 archive starting with 41847a29 against both references. Output changed on 170 of 9,694 playbacks against dev13 and 109 against dev14. No tracked-state, target or measured harmonic-channel signatures changed. These checks can rule out changes in those fields on these trials only. The original sweep still contains large errors and the new reversal panel has many misses. The revised engine recovers several step counts without matching the best instantaneous accuracy of dev14 on every interfering tone.
