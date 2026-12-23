# Dev10 MONO response and beat checks

[Replay and scoring](../../../tests/v0.1.1-dev10/safety/README.md) · [Historical comparisons](summary.csv) · [Additional controls](extra-summary.csv)

## Motion near a fundamental cancellation

The final build reproduced every native callback of the 2,160 new dev9 replays, including 648 stationary trials. Each stationary arm includes controls with motion on one upper partial alone. All settings, detection decisions, pitch readings and [four strobe channels](ring-summary.csv) match. These replays use related waveforms under several settings. Each panel keeps its own denominator.

| Turn midpoint relative to fundamental minimum | Arrivals out of 432 | Median delay | Corrected steps above 1 cent within 48 ms of minimum | Above 5 cents |
| --- | ---: | ---: | ---: | ---: |
| 180 ms before | 402 | 213.33 ms | 136 | 29 |
| At minimum | 418 | 192.06 ms | 586 | 25 |
| 180 ms after | 404 | 184.13 ms | 69 | 21 |
| All common turns | 1,224 | 194.56 ms | 791 | 75 |

The [dev9](trough/dev9-summary.csv) and [dev10](trough/dev10-summary.csv) tables give 5,184 adjacent pairs within 48 ms of the minimum across the moving trials. Movement of the scheduled pitch center is subtracted before counting steps. The stationary trials had 21 steps over five cents in 1,728 such pairs. Fifteen of these came from trials with independent upper motion. This panel tests the fundamental envelope. Higher partials can remain audible.

The 1,296 common turns had 30 blank callbacks, all from weak fundamentals with an independently moving upper partial. Of 72,978 voiced readings, 6,116 lay more than five cents outside the physical component interval. All 642 errors above 50 cents across stationary and moving trials occurred on three-string inputs. Of the 1,258 moving trials that reached three consecutive estimates inside the one-cent allowance, 184 later sustained three readings outside it. This interval criterion is separate from the recorded settling benchmark.

### Discarded candidate

A [screening build](discarded.csv) produced 6,575 corrected steps above one cent during common turns, compared with 6,563 in dev9 and the final build over 71,670 adjacent pairs. Among the 35 pairs touching an altered frame, it added five steps of more than one cent opposite to the completed adjustment. Those five steps disappeared when the temporary four-partial correction was removed and the low-register conditions were narrowed. The same revision forfeited the earlier midpoint crossing on five settings. All release comparisons below use the final build.

## Cancellation across the whole spectrum

The [432 separate replays](deep/comparison.csv) with opposite polarity across all orders retained identical public streams. The scheduled central hop had less than 3.5% of the reference PCM power on 414 trials. Across 936 adjacent pairs near a minimum on the 216 stationary trials, no step exceeded one cent. All 216 common shifts reached the midpoint with a median delay of 176.92 ms. The median was 108.92 ms on plain turns and 248.34 ms when one upper partial also glided independently. The [detailed report](deep/dev10-summary.csv) shows 144 corrected steps over five cents in 936 minimum-window pairs for the moving arm. A 40 ms physical shift can produce large residuals when the tracker lags.

## Historical beat and response controls

The [ordered stream hashes](identity.csv) compare complete native histories. All 207,120 callbacks on 2,640 original beat and tuning streams matched. The [four harmonic rings](beats/strobe.csv) retained the same cyclical phase residuals. Adjacent-pair counts use consecutively voiced calls after subtracting the imposed motion. The stationary minima are subsets of the full beat panel. The table lists final counts.

| Panel | Adjacent pairs | Above 1 cent | Above 5 cents |
| --- | ---: | ---: | ---: |
| [Historical beat and tuning](beats/adjacent.csv) | 160,072 | 29,798 | 9,093 |
| Historical stationary subset, 792 trials | 48,015 | 4,899 | 1,056 |
| [Within 48 ms of a minimum](beats/minima.csv), 660 stationary mixtures | 11,074 | 835 | 162 |
| Expanded controls, 1,152 streams | 107,258 | 21,422 | 10,446 |
| Expanded minima, 432 streams | 16,299 | 2,115 | 567 |

One of the 1,152 expanded streams changed. At [347.14 ms](expanded-events.csv), 97.62 ms away from the nearest minimum, an estimate on a stationary two-component signal at 478.024 Hz moved from −9.855 to −2.569 cents in Pro Standard. This returned it to the interval from −6.444 to +6.420 cents. The next estimate stayed at −13.914 cents. The larger of the two adjacent steps increased from 7.371 to 11.345 cents. The number above five cents stayed unchanged, and the overall expanded count above one cent fell from 21,423 to 21,422. The four rings and all detection labels matched. The larger single jump remains a stability issue outside the immediate cancellation window.

### Second turns

The historical reversal and short-turn comparisons reproduced every scored pitch and all timing results. The [historical reversal schedule](reversals/summary.csv) pairs 4,956 movements and 1,398 references. The fixed guide covers 3,970 movements. There were 1,948 arrivals at a median delay of 232.45 ms, 438 strict holds and 1,706 holds within five cents. In the [first 100 ms after the end of the movement](reversals/windows.csv), 10,472 of 15,270 supported readings missed the five-cent allowance.

[Short turns](short/response.csv) cover 738 movements on 82 source recordings. There were 516 three-frame midpoint crossings and 400 scaled arrivals. Median midpoint delay was 162.62 ms and the 90th percentile was 309.29 ms. The [fixed guide](short/error-summary.csv) gave 6,995 errors above five cents on 19,115 readings. The source spectrum gave 6,736 such errors on 15,677 supported readings.

All 384 repeat adjustments in the 992 expiration-timing probes reached three consecutive readings within one cent at a median delay of 70.67 ms. Twenty-two later left that interval for three consecutive readings. There were no missing observations among 33,948 scheduled readings. The expiry clock is frozen to the earlier dev4 schedule.

### Direction reversal, timing offsets and sensitivity

The [594 harmonica perturbations](boundary/summary.csv) used 18 combinations of three original recordings, two alignments and three settings. On the unturned reference, 79 of 594 did not cross the descending midpoint before the return began. The median descending delay was 167.34 ms, with 11,058 errors above five cents in 21,384 readings. The [dev9 observer](boundary/offsets-dev9.csv) reproduced all 1,044 original streams, including 450 generated controls. It logged 266 visits to the harmonic comparison over 239 trials. The [576 neighboring inputs](boundary/neighbors.csv) quantify small changes in individual partials.

Every input in the sensitivity, direction and alignment checks reproduced the dev9 output. The [27-start panel](focus/dev10-groups.csv) includes 729 replays from harp, handchimes and soprano saxophone at three settings. On the dry guide there were 1,213, 1,248 and 1,251 errors above five cents respectively in 1,500 moving readings per instrument. The [pause comparison](gaps/dev10-summary.csv) used 24 additional recordings across eight families. The 432 movements with altered pauses produced 125 arrivals and 49 strict holds under the dry guide, and 104 arrivals and 48 strict holds under the spectrum guide.

### Continuity and supplemental controls

The secondary controls matched across every saved stream digest and per-metric check. The [supplemental inventories](extra-identity.csv) include 612 continuity streams and a further 4,233 generated replays. Another 36 slow turns use per-metric comparisons. The long-note schedule matched on all 112 trials. The 20,664 quiet readings from 600 ms to five seconds after the initial stop had no missing detections or excursions above a cent. The 609 measured [first responses](continuity/summary.csv) had a median of 14.667 ms. [Interruption and reset](continuity/controls.csv) cover 144 and 36 cases. In the 192 two-component dips, two of 780 readings near the minimum missed the interval by more than five cents. In the 147 cancellation trials, 990 of 18,669 voiced readings exceeded that allowance.

All response times use native host callbacks. Instrument recordings retain natural pitch movement and may include uncertain reference trajectories. Replays do not establish the latency, heat or microphone response of a specific Android device.
