# MONO tuning response and beat stability

[Replay instructions](../../../tests/v0.1.1-dev7/safety/README.md) · [Core and stream identities](identity.csv) · [Generated panels](summary.csv)

## Beating and independent harmonic tracks

The same 880 deterministic inputs were rendered in three microphone settings on each engine. For all 2,640 streams the input, output and packed frame digests matched. The fresh dev6 data also matched the previous report. The 207,120 callback records include microphone startup and silence. The comparisons retain missing readings and check all four independent strobe channels.

| Trial selection | Pairs of measured callbacks | Steps over 1 cent, both builds | Steps over 5 cents, both builds |
| --- | ---: | ---: | ---: |
| [Historical, all trajectories](beats/adjacent.csv) | 160,072 | 29,798 | 9,093 |
| Historical, 792 stationary trials | 48,015 | 4,899 | 1,056 |
| [Stationary mixtures within 48 ms of a measured minimum](beats/minima.csv) | 11,074 | 835 | 162 |
| Expanded, 1,152 trajectories | 107,258 | 21,423 | 10,446 |
| Expanded, 432 trials with troughs | 16,299 | 2,115 | 567 |

The two full sets include controlled pitch movements on synthetic oscillators. The step score subtracts the corresponding motion of the reference midpoint where specified by the generator. The minima check finds the local minima of the fundamental envelope on 660 stationary mixtures. Its 24, 48 and 72 ms half-widths overlap. In the expanded set all 1,152 output digests matched, including the detection, target and harmonic-channel digests. Of these trials, 744 stayed within one cent of the allowed interval throughout the 100–600 ms window after the turn. Step counts can include motion between two simultaneously sounding components.

## Changes of direction on real recordings

The [three-version comparison](reversals/dev5-dev6-dev7.csv) covers 4,956 pitch trajectories across eight instrument families. Its fixed reference follows the same source recording on an unaltered path, mapped onto the sample clock of each imposed motion. Matched modes, repeated alignments, paths and control recordings share sources. Counts describe individual trials and readings. See the [historical scoring rules](../../../tests/v0.1.1-dev2/reversals/README.md) for the individual cohorts and support rules.

| Fixed reference | dev5 | dev6 | dev7 |
| --- | ---: | ---: | ---: |
| Over 5 cents in first 100 ms after final stop, of 15,270 eligible readings | 10,472 | 10,473 | 10,472 |
| Half of each movement reached on all legs | 698 | 700 | 700 |
| Three consecutive readings within strict tolerance after the stop | 1,947 | 1,948 | 1,948 |
| Median time to third reading on the same 1,947 arrivals, ms | 232.896 | 232.896 | 232.896 |
| Later loss on those same arrivals | 151 | 151 | 151 |
| Later loss on all arrivals for each build | 151 | 152 | 152 |
| Final uninterrupted run within strict tolerance | 1,739 | 1,739 | 1,739 |
| Hold within 5 cents | 1,706 | 1,706 | 1,706 |
| Hold within strict tolerance | 438 | 438 | 438 |

The extra arrival since dev5 later left the strict band. Unrestricted arrival medians were 232.896, 232.448 and 232.448 ms. Strict tolerance is a quarter of the final displacement capped at one cent. These losses belong to the reversal protocol, which uses a different source roster and endpoint from the main settling measurement.

A [replay of all differences](reversals/frames.csv) found three changed streams among 6,354 including controls. Four pitch changes appeared on two unaltered alto ocarina controls and two on the same soprano saxophone reversal. All captured non-pitch fields matched. The fixed, own-control and spectrum guides agreed on the one fewer early reading beyond 5 cents. The [time windows](reversals/windows.csv) show no changes during motion. Across the last moving leg, 14,558 of 25,558 supported readings were outside 5 cents under the fixed guide and 15,005 of 23,019 under the spectrum guide in both builds. These results establish a narrow recovery on one recording.

### Why the final build checks a shorter window

An early implementation accepted a stable estimate at the end of the preceding leg while the harp was changing direction. The final rule requires a second estimate over the most recent half of the window to agree within 0.75 cents. A [three-arm replay](reversals/half-window.csv) checked the six initially affected streams and verified the exact [native output hashes](reversals/half-window-streams.csv). Times are relative to the end of motion. Values are absolute errors in cents against the shared fixed reference.

| Recording and offset | dev6 | Preliminary | Final dev7 |
| --- | ---: | ---: | ---: |
| Harp, −181 ms | 0.63 | 5.28 | 0.63 |
| Harp, −157 ms | 6.82 | 6.42 | 6.82 |
| Harp, −133 ms | 3.94 | 7.29 | 3.94 |
| Soprano saxophone, +81 ms | 10.61 | 0.74 | 0.74 |
| Soprano saxophone, +105 ms | 4.51 | 0.57 | 0.57 |

The added check prevents both new excursions beyond 5 cents on the harp. It also removes the preliminary gain on the intermediate harp reading and four early handchime readings. Those streams return to the dev6 pitch trajectory. The saxophone improvement survives at both offsets.

### Sensitivity to callback alignment

The [follow-up](reversals/nearby-summary.csv) varies the callback alignment and direction of the same harp and handchime recordings across all three settings. It contains 108 trajectories, including 40 already covered by the original protocol and 68 additional ones. These recordings were selected after the preliminary run. Of the 68 additional trajectories, one Standard-mode harp reversal produced [two less accurate readings](reversals/nearby-frames.csv) with 583 leading samples at 44.1 kHz. At 194 and 170 ms before the stop, the absolute errors rose from 1.08 to 3.75 cents and from 3.77 to 6.14 cents. Counts outside 5 cents for these 68 final moving legs increased from 512 to 513 of 628 paired readings. The independent spectrum guide also registered one more excursion. All post-stop readings, arrivals and holds were unchanged. The alignment issue therefore remains relevant despite the gain on the historical panel.

## Continuity

The [612 native streams](continuity/summary.csv), [144 interruption and 36 reset checks](continuity/controls.csv) all matched the dev6 digests. On 609 measurable trials the median first response remained 14.667 ms. The three wrong post-event readings and 544 missing readings across the full panel include silence and note-change controls.

## Repeated adjustments and partial cancellation

In the [992 expiry and timing trials](summary.csv), all native output digests matched. The 384 second turns move by 0.25, 2 or 20 cents in either direction and begin 1 ms before or 1, 25 or 210 ms after the measured historical expiry. Each movement lasts 95 ms. Both engines produced 384 arrivals with a median 70.669 ms from the end of that movement to the third consecutive reading within one cent. Twenty-two later had three consecutive readings outside the band. In the 100–2,100 ms interval, 349 stayed continuously within one cent. No readings were missing among 33,948 scheduled observations following those second turns.

In the 147 cancellation trials the two complete engines produced identical traces. The 49 waveform variants use three microphone settings. Of 18,669 voiced readings, 990 exceeded the component interval by over 5 cents. There were 393 adjacent step errors above 5 cents. Both builds held 108 trials within one cent and 140 within 5 cents throughout the two-second window.

[Removing the cancellation check](cancel-disabled.csv) in an isolated build changed one of 147 traces. On the original Standard trial, exceeding the allowed pitch interval by over 5 cents rose from five readings to six. Steps above 5 cents increased from four to six. Large steps against the moving midpoint fell from four to three. Both builds held within one cent after the movement.

The two generated stress panels each include 540 trials across ten scenes with regular and irregular vibrato, single and shared motion, opposing waves, cancellation, fading and reversal. All native traces matched dev6, including the separate seed set. Error relative to the allowed component interval can increase even when an engine tracks a stable pitch in a two-component mixture.

| Setting | Measured readings | Steps above 5 cents | Readings outside by over 5 cents | 1-cent holds for 2 s | 5-cent holds for 2 s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original stress set | 69,608 | 2,602 | 8,221 | 360 | 421 |
| Separate seeds | 68,848 | 3,811 | 8,600 | 378 | 446 |

## Short and extended turns

In the [738 short trajectories](short/summary.csv) on 82 recordings, 400 arrivals had a median time of 218.1 ms in each build. Later losses stayed at 42, strict holds at 91, 1-cent holds at 110 and 5-cent holds at 220. Missing, wrong-note and octave counts matched.

Early differences remained visible in the [23,616 callbacks](short/channels.csv). Applying each archived version's published deltas to the original sequence yielded the dev6 pitch values at five decimal places. Fourteen readings changed on bowed psaltery, chromatic harmonica and bass clarinet. All moved closer to both dry guides. Of [19,115 paired readings](short/error-summary.csv), errors beyond 5 cents dropped from 7,001 to 6,995 and those beyond 1 cent from 11,552 to 11,542. The independent spectrum guide covered 15,677 of those readings. Against it, twelve improved and two were farther away by 0.0104 cents. The count outside 5 cents decreased from 6,742 to 6,736. These are early or intermediate corrections and leave the original endpoint scores unchanged.

The [extended note test](long-note-summary.csv) waits five seconds before a second turn, silence or a new note. All 112 native stream hashes matched, including 94 uninterrupted late holds. A mute counts as successful when no note is emitted. The switch control accounts for 13 of the 18 late failures. The other five follow an 8-cent change.

## Modulation and trough controls

The following panels retained the same native stream hashes. Time to arrival for the first two measures uses the first frame in a qualifying run of three. The expiry panel above measures the third frame.

| Control | Trials | Observations on both builds |
| --- | ---: | --- |
| Confirmation after modulation | 729 | 727 arrivals, 700 holds within 1 cent and 726 within 5 cents |
| [Small changes after modulation](step-summary.csv) | 324 | 324 arrivals, 312 holds within 1 cent and 324 within 5 cents |
| Slow drift including zero motion | 80 | 80 holds within 1 cent and 56 within 0.25 cents on the late interval |
| Two-component valley | 192 | Two of 780 readings within 48 ms of the dip fell over 5 cents outside the components. No readings were missing. |
| Alternate beat geometry | 192 | Within 48 ms of minima, 155 steps exceeded 1 cent and 38 exceeded 5 cents. |

In the valley test, 171 trials stayed within one cent of the component interval through the endpoint. Only seven stayed within one cent of the primary throughout that interval. The interval score allows tracking the second component during a beat. It provides limited evidence about tracking the intended string.

The 1,377 [swept trajectories](summary.csv) across twelve scenes also retained identical native hashes. This panel includes 81 repeats using the same PCM at three independent user references of 390, 441.13 and 490 Hz. The [slow-modulation summary](slow-summary.csv) stayed unchanged across 1,980 readings on 36 streams. Its changed and dropped fields use the original historical reference, shared by both arms.
