# Dev9 MONO response and beat checks

[Replay instructions](../../../tests/v0.1.1-dev9/safety/README.md) · [Primary outputs](identity.csv) · [Trial scores](summary.csv) · [Control outputs](extra-identity.csv)

## Controlled harmonic disagreement on C6

The comparison contains 594 moving trials from three chromatic harmonica recordings. Each trial changes one harmonic or leaves both intact. The [paired errors](boundary/pairs.csv) use a shared dev8 dry guide and a second guide from the source spectrum. Both follow the imposed sample clock. Treat the two guides as separate measurements of the same performance.

| Measure | Dev8 | Dev9 |
| --- | ---: | ---: |
| Failed to reach −10 cents before the first 140 ms pause ended, dry guide | 90 | 79 |
| Dry-guide errors above 5 cents during that pause, 3,564 readings | 2,139 | 2,128 |
| Dry-guide errors above 5 cents from 250 to 1,100 ms, 21,384 readings | 11,069 | 11,058 |
| Source-spectrum errors above 5 cents over 20,493 readings | 10,052 | 10,041 |
| Corrected steps above 5 cents, 20,790 dry-guide pairs | 1,156 | 1,156 |
| Dry-guide errors above 1 cent after 900 ms, 5,049 readings | 780 | 780 |

Only recording `198e6c53` changed. The descending midpoint arrived one analysis interval earlier (23.81 ms) in 11 trials, with no changes to the return midpoint. Four of those trials retained the original upper partials. The remaining seven shifted the second partial by −0.5, +0.5, +0.9, +0.99, +1, +1.01 or +1.1 cents. The other recordings and all isolated third-partial edits retained their dev8 outputs. Median delays across the 594 trials remained 167.34 ms on descent and 119.52 ms on return. This is a localized recovery.

On both guides all 11 changed trials had lower total absolute error. The [individual changes](boundary/events.csv) include 14 closer and 33 less accurate readings per guide. Following the earlier descent, a few subsequent estimates were farther away by up to 0.308 cents. No one- or five-cent failures were added. The profiles share audio and the two starts intentionally exercise a known problem. The [separate full alignment sweep](../focus/reeds-summary.csv) is a better estimate of how often ordinary recordings benefit.

### Sensitivity to small changes

The [dev8 observer](boundary/offsets-dev8.csv) reproduced all 1,044 streams exactly and logged 266 visits to the partial comparison in 239 streams. The [fit margins](boundary/margins.csv) place 30 visits between 0.99 and 1.01 cents of maximum absolute upper-partial disagreement. Eleven of them met the new joint condition while missing the earlier condition. Their larger discrepancy ranged from 1.00023 to 1.00795 cents. All 11 changed response. The other visits show that shifting a band by a nominal cent need not make its measured phase slope disagree by a cent.

The [neighbor comparison](boundary/neighbors.csv) shows a tradeoff. Among 576 pairs differing only in the imposed upper-partial offset, the number with different descent crossing times rose from 28 to 30. Nine differences appeared and seven disappeared. The largest timing gap remained 47.62 ms. Among the 288 pairs separated by at most 0.10 cents, none had a crossing-time difference in either version. This comparison measures sensitivity between inputs. The corrected step count within a replay is unchanged at the five-cent threshold.

## Controlled motion, beats and strobe channels

All 450 [generated probes](boundary/summary.csv) retained the same output. The controls include vibrato, opposing harmonic motion, an isolated tone and stationary and moving two-tone mixtures. Each group has 90 streams at 44.1 or 48 kHz, with A4 spanning 390–490 Hz and off-grid offsets. On stationary mixtures, one of 3,210 readings was more than five cents outside the two physical components. On rapidly moving mixtures this rose to 2,072 of 3,210 readings. The latter includes tracking delay. The interval criterion accepts any value between components.

All 2,640 historical and 1,152 expanded native controls retained the same output, including the four harmonic strobe channels. The historical check compares 207,120 native callbacks directly. The [strobe summary](beats/strobe.csv) lists the historical phase residuals. Steps subtract the imposed motion of the interval midpoint. Minima windows are subsets.

| Beat or motion control | Adjacent pairs | Over 1 cent, both | Over 5 cents, both |
| --- | ---: | ---: | ---: |
| [Historical](beats/adjacent.csv), 2,640 streams | 160,072 | 29,798 | 9,093 |
| Historical stationary subset, 792 streams | 48,015 | 4,899 | 1,056 |
| [Within 48 ms of a minimum](beats/minima.csv) on 660 stationary mixtures | 11,074 | 835 | 162 |
| [Expanded](summary.csv), 1,152 streams | 107,258 | 21,423 | 10,446 |
| Within 48 ms of a minimum on 432 expanded streams | 16,299 | 2,115 | 567 |

## Recorded adjustments and second turns

The [historical reversals](reversals/summary.csv) include 4,956 moved trajectories and 1,398 related controls. Across eight instrument families all 4,956 moving streams matched. Two [unturned control readings](reversals/changed.csv) differed at 644 ms on the same C♯5 ocarina recording. Their deviations from the nominal grid changed from +1.584 to +0.397 cents in Pro Standard and from +2.182 to +0.682 cents in Basic Strong. Distance to the grid alone does not establish acoustic accuracy. On 15,270 usable readings from the first 100 ms after motion, 10,472 exceeded five cents. The [time windows](reversals/windows.csv) also show source-spectrum scores and results during the moving segments.

| Measure | Historical reversals | [Short turns](short/summary.csv) |
| --- | ---: | ---: |
| Moved trajectories | 4,956 | 738 |
| Three consecutive readings in strict tolerance | 1,948 | 400 |
| Median delay to the third reading in ms | 232.448 | 218.1 |
| Subsequent losses | 152 | 42 |
| Strict holds | 438 | 91 |
| Holds within five cents | 1,706 | 220 |

The short-turn comparison covers 82 recordings, Pro Standard and Basic Strong. All 738 [response measurements](short/response.csv) matched at the driver's reported precision. The 516 supported three-frame midpoint crossings retained a median delay of 162.62 ms and 90th percentile of 309.29 ms. The [fixed guide](short/error-summary.csv) gave 11,542 errors above one cent and 6,995 above five cents in 19,115 readings. The spectral guide gave 6,736 above five cents in 15,677 supported readings. Each panel has its own scoring window and support rules. Their losses are separate from the main post-tuning departure count.

Eight of 23,616 [pitch readings](short/pitch-changes.csv) differed. For each of two modes on the same bowed bass F1 recording, one reading on the −0.5-cent adjustment was about 0.179 cents farther from both guides and one on the late adjustment was about 0.159 cents closer. On one bassoon recording, two readings on wide turns were about 0.184 cents closer to the dry guide and about 0.170 cents farther from the spectral guide. Two more bassoon changes lacked paired guide support. None altered the fixed one- or five-cent counts. Mean absolute error fell from 7.444224 to 7.444207 cents with the fixed guide and rose from 8.317329 to 8.317353 with the spectral guide. Fourteen interpolated dry-guide values also differed when each build supplied its own reference. The two [late maximum errors](short/trial-changes.csv) on the wide bass F1 adjustment fell by about 0.0685 cents under that comparison.

The 992 timing trials use the historical dev4 correction expiry. On the 384 repeat turns, both versions reached three consecutive readings within one cent. Median delay was 70.67 ms and 22 later fell outside for three consecutive readings. From 100 to 2,100 ms after the turn, 349 stayed continuously within one cent. There were no missing readings in the 33,948 scheduled observations of these turns.

## Additional start positions and pauses

The [27-start comparison](focus/dev9-groups.csv) uses harp, handchimes and soprano saxophone with the dev6 dry guide. All 729 dev8 streams were reproduced. Each instrument contributes 162 moved and 81 unturned streams. The [event list](focus/events.csv) includes differences from dev6. The `new` field flags changes from dev8.

| Instrument | Over 5 cents while returning, 1,500 readings | Over 5 cents during first 100 ms afterward, 678 readings | Strict holds |
| --- | ---: | ---: | ---: |
| Harp | 1,213 | 678 | 0 |
| Handchimes | 1,248 | 485 | 134 |
| Soprano saxophone | 1,251 | 556 | 141 |

The [24 additional recordings](gaps/dev9-summary.csv) span eight families. All 432 moved and 216 dry outputs matched. The time-mapped dev8 dry guide yielded 1,099 early errors over five cents in 1,280 readings, 125 strict arrivals and 49 strict holds. A spectral guide gave 782 early errors in 1,052 readings, 104 strict arrivals and 48 strict holds. The dry and spectral guides represent different estimates of the underlying note.

## Other controls

The [additional output digests](extra-identity.csv) matched on 4,845 streams across eleven panels. The [scores](extra-summary.csv) include phase cancellation, two-component dips, small changes, drift, two sets of stress signals, response after modulation, adjacent beat spacing, sustained notes and frequency sweeps. The 36 slow modulation checks also retained their scores. These panels reuse some schedules and recordings.

The [continuity test](continuity/summary.csv) includes 612 streams. The 609 measured first responses retained a 14.667 ms median. The [144 interruption and 36 reset checks](continuity/controls.csv) matched. In the 192 two-component dips, two of 780 readings near a dip were more than five cents outside the sounding interval. In the 147 cancellation trials, 990 of 18,669 voiced readings exceeded the same allowance and 393 steps exceeded five cents.

All results are host replays. The recordings were transformed to impose motion. Naturally varying intonation and weak partials limit the precision of both the dry and spectrum guides. Agreement on this set does not establish equivalence on a phone microphone in a room.
