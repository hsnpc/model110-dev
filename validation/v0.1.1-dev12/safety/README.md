# MONO cancellation and response evidence

[Methods and native replay](../../../tests/v0.1.1-dev12/safety/README.md) · [Data checks](../../../tests/v0.1.1-dev12/safety/verify.py)

## Comparison scope

The [dev10 and dev11 baseline](baseline/inventory.csv) was reconstructed from retained native captures before the final build. Its input and output digests match the archived inventory. The [final inventory](inventory.csv) compares native dev12 against both baselines. It identifies 21,338 trial slots across 22 established panels. Of these, 20,564 compare ordered native output digests, 738 compare saved frame tables and 36 compare score rows. Relative to dev11, 21,199 slots match and 139 differ across 11 panels. The same counts apply relative to dev10. A changed digest identifies a difference in recorded output. It does not identify a pitch failure. The [changed slots](changes.csv) retain all three results. The [binary identities](builds.csv) refer to the linked native library and players.

The safety extension adds 864 multi-register trials, 136 small-turn diagnostics, 864 recording-based interference trials and 120 targeted second-turn cases. These are repeated measurements with shared audio, controls and microphone profiles. They should not be counted as independent recordings. The stationary replay below is already in the historical inventory. The recording-based post-tuning departure benchmark is reported separately.

## Stationary pair at 478.024 Hz

In this [Standard-mode replay](stationary/frames.csv) the components lie at −6.444 and +6.420 cents relative to the nominal center. The dev10 jump stayed suppressed. Dev12 removed the late steps above 0.1 cent on this signal. The remaining late motion was larger than dev10. Near minima the 0.1-cent count fell relative to dev11, but two larger steps increased the local peak and kept the total variation near its dev11 level.

| [Stationary measurements](stationary/micro.csv) | dev10 | dev11 | dev12 |
| --- | ---: | ---: | ---: |
| Absolute step at 370.95 ms, cents | 11.345 | 0.083 | 0.083 |
| Maximum absolute step after 100 ms, cents | 11.345 | 1.312 | 1.312 |
| Steps over 1 cent among 86 adjacent pairs | 5 | 1 | 1 |
| Readings over 5 cents outside the interval | 1 | 0 | 0 |
| Absolute variation after 100 ms, cents | 23.810 | 9.807 | 9.124 |
| Steps over 0.1 cent among 28 pairs near minima | 4 | 15 | 6 |
| Steps over 0.5 cent among those pairs | 0 | 0 | 2 |
| Peak step near a minimum, cents | 0.299 | 0.297 | 0.950 |
| Variation near minima, cents | 1.106 | 3.192 | 3.195 |
| Steps over 0.1 cent among 14 late pairs | 0 | 7 | 0 |
| Late variation, cents | 0.027 | 1.291 | 0.067 |

## Small changes through a late dip

Eight stationary prefixes with late steps over 0.1 cent in dev11 supplied 136 targeted replays including those controls. This panel informed development. All builds retained the same non-pitch channels and tracked every scheduled observation after movement onset. The [paired displacement score](turns/summary.csv) compares equal and opposite ramps. It is sensitive to response lag and can cancel bias common to both directions.

| Two moving lines | Matched pairs | dev10 | dev11 | dev12 |
| --- | ---: | ---: | ---: | ---: |
| Mean absolute error at 0–100 ms, cents | 128 | 1.3667 | 1.3382 | 1.2206 |
| Mean absolute error at 100–240 ms, cents | 192 | 1.3492 | 1.3365 | 0.8764 |
| Mean absolute error at 240–450 ms, cents | 284 | 0.1313 | 0.4339 | 0.0740 |
| Errors over 1 cent at 240–450 ms | 284 | 0 | 55 | 1 |

When only the first line moved, the mean signed displacement at 240–450 ms was 1.982, 1.693 and 2.030 cents respectively. A single correct displacement for the mixture is undefined. The [component bounds](turns/containment.csv) and [timing by direction](turns/windows.csv) expose an important limitation. All excursions over 1 cent were below the lower component and occurred within 240 ms of upward movement. Dev12 had more of these excursions than dev11 in both moving conditions. No dev12 excursions exceeded 5 cents.

| Observation | Denominator | dev10 | dev11 | dev12 |
| --- | ---: | ---: | ---: | ---: |
| Fixed, late steps over 0.1 cent | 112 pairs | 0 | 57 | 0 |
| Both moving, more than 1 cent outside | 1,408 readings | 117 | 52 | 93 |
| First moving, more than 1 cent outside | 1,408 readings | 121 | 63 | 100 |
| Both moving, more than 5 cents outside | 1,408 readings | 2 | 0 | 0 |
| First moving, more than 5 cents outside | 1,408 readings | 1 | 0 | 0 |
| Both moving, late steps over 1 cent | 896 pairs | 16 | 2 | 5 |
| First moving, late steps over 1 cent | 896 pairs | 24 | 20 | 15 |

The stationary subset reuses signals from the broader neighboring sweep. Its fixed results are not independent replications. The [dev10](turns/dev10-frames.csv), [dev11](turns/dev11-frames.csv) and [dev12](turns/dev12-frames.csv) frame tables include the actual component limits.

## Late cancellations on recordings

All 120 [accordion and harp controls](late/summary.csv) matched dev11 output, with [74 differing from dev10](late/pairs.csv). During imposed motion with added interference, step errors over 5 cents near a dip numbered 9, 0 and 0 in the three versions among 252 adjacent voiced pairs. Tail errors above 5 cents relative to the stopped reference numbered 90, 78 and 78 among 360 supported readings. All versions lost 150 scheduled readings on the harp when the dip coincided with the second turn. These missing observations are excluded from the supported pitch errors.

## Expanded historical controls

Four of 1,152 [ordered streams](expanded.csv) changed from dev11. The [affected rows](expanded-changes.csv) include the 478.024 Hz stationary Standard case above and all three settings of one 236.035 Hz signal with both voices moving by −10 cents. In that moving example, residual variation near minima rose by approximately 0.333 cent per setting. Whole-signal variation fell by less than 0.003 cent per setting. The stationary example accumulated 1.807 cents of total distance outside the component interval across 86 readings in dev12, up from zero in dev11, with every single distance below 1 cent.

All 1,152 detection and target sequences and all captured harmonic traces match across the three builds. The near-minimum subset contains 432 trials with 44 missing readings out of 16,413. All three builds had 2,115 residual steps above 1 cent and 567 above 5 cents among 16,299 eligible pairs. Total residual variation on those pairs was 14,556.722, 14,558.808 and 14,559.809 cents respectively. This aggregate includes moving voices. It measures steps after removing the midpoint of the instantaneous pitch interval.

## Original 2,640 beat controls

All [2,640 scored trials, 660 stationary records and 10,560 strobe rows](beat-tables.csv) match across builds. In the underlying 207,120 observations, [19 pitch readings](beat-frames.csv) changed relative to dev11 on 12 streams. These occur on 37.584 Hz and 102.987 Hz pairs in all three settings. The largest difference was 1.101 cents. Every other captured channel stayed identical.

In the [12 changed streams](beat-effects.csv), raw steps above 1 cent increased from 172 to 179 of 444 pairs between 610 and 1,510 ms. Steps above 5 cents stayed at 10. Total absolute variation fell from 507.462 to 504.286 cents. The 36 pairs entirely within 48 ms of the scheduled cancellation were identical. The additional score includes real motion, so threshold crossings are a diagnostic of output movement. Each build's [pitch trajectory](beat-trajectories.csv) is retained from 200 ms onward.

## Direction changes on recordings

Nineteen of 6,354 stream digests changed. Across the 4,956 moving trials scored against the matching control, [arrival, settlement latency, 1-cent hold and backstep counts](reversal-summary.csv) stayed unchanged. The 5-cent hold count went from 1,706 in dev10 and dev11 to 1,709 in dev12. All three gains came from the same electric bass G♯1 recording under the three settings, on a slow downward reversal of 10 cents.

The [individual changes](reversal-changes.csv) show a lower median tail error on the C2 felt upright in Standard and Basic. On the soft electric guitar B3 slow downward reversal of 5 cents the median error increased from 1.259 to 1.791 cents in Basic and from 1.255 to 1.714 cents in Pro Strong against the corresponding stationary replay. Against the independent spectral guide, it decreased from 2.577 to 2.437 and 2.577 to 2.441 cents respectively. The disagreement limits conclusions about the physical pitch of that recording.

## Additional two- and three-voice tests

The [864 new streams](unisons/summary.csv) include 288 stationary, 288 single-line turns and 288 common turns. Both moving schedules have identical outputs across builds. The only changes are in the three settings on one equal-level 23.74 Hz stationary three-line signal. Across stationary signals, late raw steps above 0.1 cent fell from 2,063 to 2,060 among 5,451 pairs. Target and detection sequences and harmonic traces stayed identical.

| Shape | Full missing / scheduled | Near-minimum pairs | Raw steps over 0.1 cent | Raw steps over 5 cents |
| --- | ---: | ---: | ---: | ---: |
| Stationary | 55 / 17,280 | 4,751 | 1,895 | 134 |
| First line moves | 55 / 17,280 | 4,811 | 2,252 | 160 |
| Every line moves | 55 / 17,280 | 4,745 | 2,081 | 132 |

These figures match in all builds. Of the 55 gaps per shape, 51 were at 23.74 Hz. Raw moving steps include commanded motion. With all lines moving, the 900–1,100 ms paired mean absolute error was 2.493 cents among 2,413 supported observations. The [per-stream table](unisons/dev12.csv) retains large displacements, gaps and shallow minima.

## Interference added to instrument recordings

Among [864 recording-based controls](recorded/comparison.csv) across eight instrument families, one output stream changed from the two earlier builds. In Standard mode, the 185.386 Hz chromatic harmonica trial with an added 0.94-weight copy and a 10-cent upward turn had a slightly larger tail discrepancy against the matching solo. Its sum of absolute discrepancies rose from 29.788 to 30.047 cents over nine eligible observations. The threshold counts and timing stayed identical. The [dev11 trial table](recorded/dev11.csv) and [dev12 table](recorded/dev12.csv) preserve both results.

Across versions, 352 of 480 moving trials with added interference reached the signed midpoint for three consecutive observations. Median arrival among those 352 was 111.70 ms. The 480 trials had 60 missing readings out of 1,920 near the dip and 63 adjusted steps above 5 cents among 1,890 near-dip pairs. The 96 stationary trials with added interference had 12 missing readings out of 384 and 15 such steps among 378 pairs. The 288 dry controls had identical streams.

## Additional historical checks

The [738 short-turn trials](short-tables.csv) had identical trial metrics and response timing. Among their 23,616 saved frame rows, [two bassoon readings](short-changes.csv) moved by about −0.66 cent during a reversal. The 1,044 partial-disagreement boundary outputs matched. The 612 continuity checks had 24 changed outputs. Their scored post-transition counts, first-reading times, interruption and reset control rows stayed unchanged.

The 1,728 cancellation probes had 11 changed streams, all on moving trials. The 432 stationary controls matched. Across this panel, full-window residual steps above 5 cents fell from 1,087 to 1,084, and tail discrepancies above 1 cent against the paired control fell from 7,614 to 7,608. Near the dip there were 96 residual steps above 5 cents in all builds. In the separate 432 deep-cancellation probes, five streams changed. The count of departures after locking fell from 27 to 25. Both gains came from a 140.702 Hz pair at a 0.95 amplitude ratio, with a 40 ms upward turn of 3 cents in Basic and Pro Strong. The deep panel uses a physical component interval and does not share a denominator with the recording-based post-tuning departure benchmark.

## Further measurement comparisons

The [field totals](measurements.csv) and [individual differences](measurement-changes.csv) classify changes on 17 panels using their original scores. The 729 focused harp and handchime controls had 48 changed streams. The 486 moving trials had the same arrivals, timings, lost arrivals and hold scores. Their absolute motion error sum decreased by 0.462 cent. The preceding window's absolute error sum decreased by 4.203 cents. Individual trials moved in both directions.

The 1,377 modulation sweeps changed on nine inputs. Their aggregate absolute error decreased by 3.210 cents across all observations. The stress set changed on three inputs with a 2.037-cent decrease in total absolute error. Changes on two of 992 limit probes left all scored observations unchanged. The blind set, confirmation curves, interruption gaps, valley checks, neighboring beat controls, drift checks, cancellation checks, second-step controls and all 112 extended-note trials matched in full. The 36 slow-turn score rows also matched.
