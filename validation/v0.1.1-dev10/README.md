# Instrument Tuner 110 · MONO comparison for 0.1.1-dev10

[Explore the 120 traces](index.html) · [Engineering record](../../docs/v0.1.1-dev10/DEVELOPMENT.md) · [Replay guide](../../tests/v0.1.1-dev10/README.md) · [Build checks](build/README.md)

**Four of 88 earlier departures disappeared.** Three modes of the same accordion turn and one Standard harp turn account for the difference. No new departure occurred on the primary clock. All 856 first-arrival timestamps matched, including the 45 too late or too sparsely supported to evaluate a subsequent departure. Five severe cases remain. The independent transfer panel showed no gain. Some follow-up measurements showed a local loss of stability during a second adjustment.

## Settling after a turn

The [primary panel](real/summary.csv) includes 96 recordings from eight families. Each has a slow, quick, paused, reversed and amplitude-modulated turn in Pro Standard, Pro Strong and Basic. This gives 480 audio trajectories and 1,440 observations. The programmed movement is 0.5–20 cents in either direction. Reference settings span 390–490 Hz. Detuning ranges from −56.4 to +56.4 cents. The input recordings have natural drift. Two controls on each recording and 36 generated sources bring the [whole panel](real/streams.csv) to 2,772 streams.

| Fixed historical guide | dev9 | dev10 |
|---|---:|---:|
| Arrived | 856 | 856 |
| Eligible for a further departure | 811 | 811 |
| Departed after arriving | 88 | 84 |
| Departure rate among eligible cases | 10.85% | 10.36% |
| Three consecutive errors above 1 cent after arrival | 36 | 32 |
| Three consecutive errors above 5 cents after arrival | 5 | 5 |
| Above 1 cent and still outside the final criterion | 23 | 19 |
| Last three samples in tolerance | 750 | 753 |
| At least 90% inside and final three inside | 244 | 247 |
| Unavailable readings following arrival | 19 | 19 |
| First arrival, median | 266.66 ms | 266.66 ms |

A 4.55% relative drop in counted departures corresponds to 0.49 percentage point of the eligible set. These are paired observations with repeated audio. They are unsuitable for estimating the population failure rate. There were 584 cases without three consecutive readings in the narrow band. Many of those cases produced useful pitch values. Failure to settle in this metric is distinct from failure to identify a note.

**Scoring.** The main clock is 100–600 ms after the programmed end of the turn. A historical unturned recording is read at the same source time, with the programmed movement added. The tolerance is the smaller of one cent and one quarter of the movement. Three consecutive matched readings in tolerance confirm arrival. Three further consecutive valid readings establish eligibility. A run of three matched readings outside tolerance after arrival is a departure. Missing samples break a run. Separate tables count missing data. None of the eligibility, arrival or valid-sample counts fell. The [fixed positions](real/fixed-time.csv), [12 end times](real/endpoints.csv) from 450 to 640 ms and [alternative thresholds](real/sensitivity.csv) retain the original failures. All 12 end times show four fewer departures. Requiring four or five consecutive outside samples instead of three removes the harp gain.

| Family | Trials | Eligible | dev9 departures | dev10 departures |
|---|---:|---:|---:|---:|
| Bowed | 180 | 69 | 10 | 10 |
| Brass | 180 | 110 | 16 | 16 |
| Free reed | 180 | 113 | 22 | 19 |
| Organ | 180 | 128 | 3 | 3 |
| Piano | 180 | 114 | 2 | 2 |
| Pitched percussion | 180 | 33 | 0 | 0 |
| Plucked | 180 | 103 | 8 | 7 |
| Woodwind | 180 | 141 | 27 | 27 |

See the [family](real/by-family.csv), [mode](real/by-mode.csv), [motion](real/by-path.csv) and [source](real/by-recording.csv) tables. Pitched percussion has relatively few eligible trials. The zero here does not imply perfect detection. The [ledger](real/departure-ledger.csv) retains all 88 earlier departures. Of the [84 residual cases](real/remaining.csv), 48 regain the final three readings and 36 do not. They cover 45 distinct movements from 25 recordings. The five over five cents belong to a violin with vibrato and an alto recorder, replicated across modes. See [severity by family](real/residual-families.csv).

## Before and after correction

The [baseline](baseline/summary.csv) was recovered on the original input clock and compared to the dev9 archive. The [observer](real/stage-summary.csv) measures 88 departures plus 32 held controls. The 5,128 [dev9](baseline/observer.csv.gz) and [dev10](real/observer.csv.gz) rows agree in every logged field except the reported pitch. All 88 departures are already present before the last correction in dev9. Of the 32 controls, two would depart on the uncorrected carrier. The [per-stage table](real/stage-cases.csv) separates an earlier stage never arriving from actually holding after arrival. This is an observation of a running filter. It cannot predict the feedback of a replacement filter.

The [56 changed readings](real/frames.csv) all move closer to the fixed guide. On the [source spectrum guide](real/frame-summary.csv), 47 get closer, six get farther and three have no supported reference. Using each engine's own dry guide gives 87 → 83 departures. With the independent spectral curve, only 318 cases qualify for evaluation and departures remain 156 → 156. The historical guide is a reproducible measurement of relative movement, not an absolute pitch label.

The [audio-only analysis](real/acoustic-summary.csv) fits the fundamental for the accordion and takes the median of orders 2–4 for the low harp. It uses six trailing window lengths from 100 to 250 ms. The mean error over changed readings falls on all six windows. At 250 ms only 26 of 56 individual readings get closer. Independent estimates may correspond to a different component of the same sound. The [residual evidence](real/remaining-summary.csv) changes classification with time alignment on 43 of 84 cases. Another 18 lack sufficient support.

### Starting position and response

- The [offset test](real/offset-summary.csv) moves 12 critical trajectories through nine starting positions and three modes. The 324 comparisons include 36 original positions. Arrival count rises from 204 to 207 and eligibility from 193 to 196. Departures drop from 99 to 92 with none added, including 76 → 73 on the 288 additional positions. The 204 shared arrival times match. The independent spectrum guide supports just 27 eligible cases and shows 18 departures in both builds.
- The [response table](response/primary-summary.csv) compares dev8, dev9 and dev10. There are 91 → 88 → 84 departures. The mean absolute error over 0–100 ms is unchanged at 5.526 cents. It changes from 3.722 to 3.721 cents over 100–250 ms and from 2.151 to 2.140 cents over 250–600 ms between dev9 and dev10. The [two-direction bass checks](response/alignment-summary.csv) match across 378 inputs.
- All 243 [harmonica focus](focus/reeds-summary.csv) trajectories agree with dev9, including 27 start offsets per recording and mode. The additional [378 harmonica streams](response/other-reeds-summary.csv) also match.

### What a second adjustment reveals

The [first follow-up](response/second-summary.csv) uses 135 streams on the five recordings affected by the rejected candidate. For crossings present in both builds, no midpoint is earlier or later. Coverage depends on the reference. With a frozen dev9 control, continued turns have 13 → 19 midpoint crossings, while the smaller reverse turns have 4 → 63 readings above five cents. Comparing each build to its own control gives 13 → 13 crossings for continued turns and 4 → 4 large errors for small reverse turns. The [audio analysis](response/second-audio-summary.csv) shows disagreement between the accordion's harmonic orders.

The [second follow-up](response/paired-summary.csv) compares upward and downward movements at the same source position, independent of a pitch guide supplied by either build. There are 432 input streams and 216 opposite-direction pairs. The error is half the difference between the residuals after subtracting each programmed movement. The late window covers 100–240 ms from the start of the second adjustment. A smaller error means more faithful separation of opposite movements. A shared bias cancels in this metric.

| Recording and size | Pairs | dev9 late MAE | dev10 late MAE | Better | Worse |
|---|---:|---:|---:|---:|---:|
| Harp ±2 cents | 54 | 1.930 | 1.930 | 0 | 0 |
| Harp ±10 cents | 54 | 9.913 | 9.913 | 0 | 0 |
| Accordion ±2 cents | 54 | 1.986 | 2.193 | 3 | 15 |
| Accordion ±5 cents | 54 | 5.243 | 5.296 | 0 | 18 |

The accordion's reduced departure count comes with a cost in some repeat adjustments. The harp's ten-cent reverse response is weak in both builds. The selected cases are diagnostic and overlap the primary material. They show why a stable first arrival alone cannot establish that an engine follows a tuning peg well.

### Releasing an estimate

The [first four callbacks after a correction](real/handoffs.csv) reveal two low harp examples with a larger step at exit. The slow harp example moves closer at 314.9 ms and still misses the terminal criterion. It breaks a three-reading run. The original accordion capture ends while the alternate estimate remains active.

The [15 prefix-verified continuations](response/extensions.csv) follow the same edited streams with more audio and then silence, a short fade or a new tone. Eight of nine accordion continuations have an observable return to the original estimate on the old target, with a 5.44–5.96 cent pitch step. One silence case loses the old target without a measurable exit. Three altered readings occur after the source ends, all before 30 ms and all still on the previous target. The tracked states, target choices and strobe channels agree with dev9 throughout. [All 20 split and reset checks](real/reset.csv) reproduce the clean output.

## Independent and control panels

- [Transfer](transfer/README.md) covers 14,472 matched inputs and a separate 648-position follow-up. All callback bytes agree with dev9. The new 96-recording signed study is disjoint from the main 96 upstream sources. The 1,728 movements and 288 controls show no change in the 192 departures among 944 eligible movements. The 864 signed pairs have a mean absolute error of 3.870 cents over supported source times and 1.638 cents late. Measurements include the instrumental pitch variations of the original audio.
- [Beat and response tests](safety/README.md) include 2,640 historical beat streams and 2,160 new cancellation probes. These streams match dev9. A separate stationary two-tone probe changes [one callback](safety/expanded-events.csv) 97.62 ms from the nearest trough. That reading moves inside the two-component pitch range. The largest adjacent step around it grows from 7.37 to 11.34 cents. The trough counts are unchanged.
- [Synthetic controls](controls/control-audit.csv) include 546 motion and 360 shape trials. All 73,710 motion samples, 2,184 ring rows and 37,080 shape callbacks match. The [216 bass tests](controls/bass.csv), [360 weak-root tests](controls/weak-summary.csv), [144 swells](controls/swells.csv), [mixtures](controls/mixtures.csv), [fixed pairs](controls/sweep-pairs.csv) and [2,688 off-grid runs](offgrid/paired.csv) also match.
- [Three private captures](controls/field.csv) supply 81 replay streams and 405,906 callbacks. All stream hashes match dev9. The [51 historical protections](controls/field-protections.csv) pass. This is regression evidence from the available recordings. The 13 missing legacy fixture files are separate.

## Recognition across the recording bank

The [bank study](bank/README.md) separates 32,470 ordinary starts, 12,160 offset trials and 24,760 balanced trials. The 3,247 excerpts share 2,577 upstream hashes. All 71 instrument groups and eight families are included. Basic, Pro Strong and Pro Standard, direct and simulated microphone input, and 44.1 and 48 kHz are represented. All 4,841,472 MONO callbacks across those starts matched, including 3,416,735 readings in the scoring windows. The additional [24,693 controls](bank/controls.csv) include range and sensitivity checks.

| Outcome | All starts in each build | C6–C8 in each build |
|---|---:|---:|
| Paired starts | 69,390 | 10,944 |
| Correct lock | 60,126 | 9,090 |
| No tracked pitch | 5,880 | 1,427 |
| Wrong run | 4,906 | 558 |
| Octave run | 2,116 | 198 |

Lock requires three consecutive estimates within 50 cents of the nominal label. An empty start has no tracked sample in the scoring interval. Wrong-note and octave runs also require three consecutive readings. Categories overlap and labels can be imperfect. The unchanged totals do not imply that missed notes or octave errors have been eliminated.

The [ocarina panel](bank/ocarina-summary.csv) retains 26 excursions above one cent and none above three cents across 2,988 triples. All 864 [muted trumpet](bank/muted-summary.csv) streams match. The [rejected candidate](initial/README.md) provides a separate comparison, including adverse effects that motivated removing the attack change.
