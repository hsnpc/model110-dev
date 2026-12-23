# Why dev8 checks agreement across two windows

The first candidate, dev8-rc1, restored the missed harp movement. In the [historical short turns](diagnostic/dev8-rc1-error-summary.csv) it also added two errors above five cents out of 19,115 readings. Both came from one chromatic harmonica clip in two settings. The [first crossing of the midpoint](diagnostic/dev8-rc1-midpoint-changes.csv) moved from 178.81 to 202.62 ms. At 523.81 ms from note onset, the absolute error during the first pause rose from 0.49 to 14.17 cents. One callback later the error had fallen below 0.43 cents. The final dev8 restored the dev7 measurements across the full short panel.

The component check measures the latest phase slope over a full analysis window and a shorter one. On this example the fundamental was steady while the second harmonic deviated by 1.774 cents from the recent fundamental. The third agreed to 0.947 cents. Demanding both within one cent postponed the update until the next reading.

The [recorded local fits](diagnostic/fits.csv) come from the first plateau opportunity on each listed waveform. Signed changes are the differences between consecutive slope estimates in cents. Spread is the absolute value of that change. Levels use the same linear scale as the gate.

| Standard example, leading samples | Full root spread | Recent root spread | Full to recent gap | Recent second to root gap | Recent third to root gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chromatic harmonica, 0 | 0.049 | 0.037 | 0.042 | 1.774 | 0.947 |
| Harp, 583 | 0.567 | 3.137 | 0.385 | 1.211 | 0.239 |
| Ocarina, 467 | 0.460 | 0.455 | 0.667 | 1.009 | 2.638 |

Final dev8 keeps the requirement that both upper partials exceed the amplitude gate. If the two root spreads and their offset gap are each below 0.25 cents, one agreeing upper partial suffices. Otherwise the two upper partials must agree with the recent fundamental within one cent. The subsequent movement and energy checks still apply. The same rule accepts the stationary harmonica root and retains the early rejection on the moving harp and ocarina examples.

## Phase sensitivity of the harmonica example

This is a follow-up on the clip that revealed the issue. It tests 27 leading offsets at 44.1 kHz in three microphone settings. The 81 trials share one recording. Their fixed guide is the dev7 control for the same offset and setting. The imposed motion is a negative 20-cent movement from 250 to 440 ms, a pause to 580 ms, a return to +12 cents by 800 ms and a final pause. The source is VCSL chromatic harmonica C6. See [input and output hashes](diagnostic/harmonica-trials.csv), [changed readings](diagnostic/harmonica-differences.csv) and [totals by setting](diagnostic/harmonica-summary.csv).

| Fixed guide | Dev7 | Dev8-rc1 | Final dev8 |
| --- | ---: | ---: | ---: |
| Median delay to the first movement midpoint, ms | 172.64 | 199.97 | 172.64 |
| First pause, 440–540 ms, 342 readings above 1 cent | 229 | 297 | 229 |
| First pause, 440–540 ms, 342 readings above 5 cents | 224 | 290 | 224 |
| Final pause, 800–900 ms, 339 readings above 1 cent | 275 | 275 | 275 |
| Final pause, 800–900 ms, 339 readings above 5 cents | 259 | 259 | 259 |
| Full movement and pauses, 250–1,100 ms, 2,892 readings above 1 cent | 1,879 | 1,957 | 1,879 |
| Full movement and pauses, 250–1,100 ms, 2,892 readings above 5 cents | 1,576 | 1,651 | 1,576 |
| Missing readings on the full movement and pauses | 0 | 0 | 0 |

The first candidate changed 51 of 81 movement digests and delayed 49 midpoint crossings relative to dev7. The alternate spectrum guide also registered 75 additional errors above five cents on 2,760 supported readings. All 81 final dev8 digests match dev7. This restores the earlier trajectory in the tested alignment family, including its remaining latency. The post-selection experiment cannot establish a gain on other free reeds or on new instruments.

[Reproduction instructions](../../../tests/v0.1.1-dev8/safety/README.md) include the isolated first candidate. The release comparison uses only the final dev8 core.
