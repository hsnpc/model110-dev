# Instrument Tuner 110 · MONO validation · 0.1.1-dev11

[Interactive comparisons](index.html) · [Design](../../docs/v0.1.1-dev11/DEVELOPMENT.md) · [Replay and audit](../../tests/v0.1.1-dev11/README.md) · [Build checks](build/README.md) · [Detection](bank/README.md) · [Repeated turns](transfer/README.md) · [Cancellation](safety/README.md)

**Decision.** The second adjustment on the affected accordion recording recovered beyond dev9 on the paired response measure. The dev10 recoil at the old downward release times disappeared. More general movement tests were unchanged. The target of fewer than 84 departures was missed. Low harp, same-direction movement during cancellation and small stationary fluctuations still need work. This is a development build.

## Test order and interpretation

The paired repeated-turn and ending schedules were added before changing the estimator. The [baseline replays](response/baseline/matched.csv) include 432 movements and 15 continuations on the two recordings that exposed the issue. They were retained for comparison with the [final three builds](response/matched.csv). Rescoring the retained dev9 and dev10 primary captures reproduced the [dev10 results](../v0.1.1-dev10/real/summary.csv), case rows and stream hashes. The final app was tested with separate native harnesses. Later tests included artificial sustained endings, additional stationary neighbors and previously recorded performances. The report identifies historical streams reused by digest. A reference to a stream describes an engine run, not an independent recording.

The comparisons hold the audio, callback alignment and configuration fixed across builds. Movement trials use resampled recordings with a known imposed change. Paired response error measures sensitivity to that change. It does not resolve the true pitch of a detuned unison. Repeated modes and starting positions on one recording are correlated. Do not pool event counts across these sections.

## Response to a second adjustment

In the [original paired panel](response/summary.csv), opposing adjustments have identical histories. Compare the response on a common source clock. Each row uses 54 mirrored pairs with two delays, three modes and nine offsets. Lower mean absolute error in cents is better.

| Source and magnitude | dev9, 0–100 ms | dev10 | dev11 | dev9, 100–240 ms | dev10 | dev11 |
|---|---:|---:|---:|---:|---:|---:|
| Accordion E4, 2 cents | 1.249 | 1.257 | 1.196 | 1.986 | 2.193 | 1.661 |
| Accordion E4, 5 cents | 3.102 | 3.233 | 3.025 | 5.243 | 5.296 | 4.381 |
| Harp G1, 2 cents | 1.253 | 1.253 | 1.248 | 1.930 | 1.930 | 1.930 |
| Harp G1, 10 cents | 6.284 | 6.242 | 6.229 | 9.913 | 9.913 | 9.913 |

The [expanded schedule](transfer/README.md) varies delays, reference grids and endings. Across 216 mirrored accordion pairs the early error was 2.361, 2.556 and 2.211 cents. The late error fell from 4.108 and 4.309 to 2.964 cents, a 31.2% reduction from dev10. Late errors above five cents fell from 191 to 58 out of 918 shared observations. Steps against the imposed direction by more than one cent fell from 145 to 25 out of 3,552 transitions. The other direction and some endings still have large steps.

An alternative comparison against an unchanged dev9 dry guide got worse, from 4.102 to 4.264 cents. The within-build guide and an independent offline spectral estimate both improved. A control reading that changes between builds can bias either guide. These data support recovery of relative response. Absolute pitch accuracy is uncertain. On the harp, common late samples stayed at 5.747 cents. Twelve additional supported pairs all exceeded five cents, raising the inclusive error to 5.834 cents.

On [96 additional disjoint recordings](transfer/series/summary.csv), 1,728 replays across 54 instrument labels and eight families had identical native outputs across all three builds. Of 1,152 movements, 513 reached the confirmed midpoint within 240 ms. Median time among those crossings was 168.54 ms. The late paired error stayed at 3.376 cents. Of 380 eligible arrivals, 33 departed again on this separate schedule. The unchanged [legacy and extra alignment checks](transfer/legacy/coverage.csv) account for another 15,120 streams. Only the 1,296-stream focus schedule showed changes in the 18,144 transfer comparisons. Detection, selected target and harmonic traces matched there.

## How the estimate ended

The [fixed-boundary table](response/returns.csv) compares the same input time across builds. The [retirement probe](response/release-summary.csv) follows actual publication state and checks that its public prefix matches the ordinary executable. A numeric return requires the same tracked target on both callbacks. A new attack, switched target or loss of tracking can end support without that opportunity.

| Observation | dev9 | dev10 | dev11 |
|---|---:|---:|---:|
| Opposing steps above 1 cent at 36 old downward accordion returns | 0 | 36 | 0 |
| Steps above 5 cents at those returns | 0 | 6 | 0 |
| Largest step there, cents | 0.375 | 5.313 | 0.950 |
| Steps above 5 cents in nine accordion tail runs | 0 | 8 | 0 |
| Steps above 5 cents on 108 upward accordion runs including release | 17 | 17 | 17 |
| Expanded moving accordion endings above 5 cents, 1,271 transitions | 41 | 53 | 32 |
| Expanded control accordion endings above 5 cents | 4 | 73 | 4 |

The first two rows include only the old dev10 return positions. Dev11 continued to provide an estimate up to loss of tracking or a note change in those 36 runs. The largest cumulative excursion over five hops still reached 4.75 cents. The eight observable old returns on the nine tails also became endings without a same-target return. The full extended clips show no delayed large downward jumps after 240 ms. On the larger moving panel 24 large steps disappeared but three new ones appeared. A clip ending is a separate event from retiring an internal estimate.

The [additional stress test](response/extended-summary.csv) kept the 36 affected accordion inputs playing for another 1.25 seconds with two artificial continuations each. There were 270, 270 and 244 steps over five cents in the added portions. No new large step was introduced. Of 72 observed dev11 exits, **35 still had steps over five cents**, all downward and already above five cents at the same callback in dev10. Loop seams and the fitted harmonic continuation introduce their own motion. The stress test cannot establish how a natural sustain would behave.

At two distinct [low harp tail boundaries](response/edges.csv) the largest step decreased from 13.385 to 11.385 cents, still above 7.050 in dev9. The following step increased from 2.591 to 4.591 cents. The five-hop maximum excursion remained 15.892 cents. Spreading the step across callbacks did not correct the total error.

## Settling after one adjustment

The [long-turn panel](real/three-way.csv) uses 96 recordings, five paths and three modes. Within 100–600 ms after the programmed stop, the reference is the historical unturned trace at the same source time plus the imposed move. Tolerance is the smaller of one cent and a quarter of the adjustment. Three consecutive readings in tolerance confirm arrival. Three subsequent consecutive valid readings are required to score departure. Three successive readings outside tolerance count as a departure. Missing readings interrupt runs.

| Fixed guide | dev9 | dev10 | dev11 |
|---|---:|---:|---:|
| Confirmed arrivals / 1,440 | 856 | 856 | 856 |
| Median arrival among hits, ms | 266.66 | 266.66 | 266.66 |
| Eligible for a departure | 811 | 811 | 811 |
| Departures | 88 | 84 | 84 |
| Sustained excursions above 1 cent | 36 | 32 | 32 |
| Sustained excursions above 5 cents | 5 | 5 | 5 |
| Excursions above 1 cent without a settled ending | 23 | 19 | 19 |
| Last three readings in tolerance | 750 | 753 | 753 |
| Full hold | 244 | 247 | 247 |
| Individual readings over 5 cents / 25,504 | 3,633 | 3,629 | 3,627 |

The [84 remaining entries](real/remaining.csv) are byte-for-byte identical to dev10. They represent 45 movements on 25 recordings. Of these entries, 48 later recovered and 36 remained unsettled at the end. The counts by family are 27 woodwind, 19 free reed, 16 brass, 10 bowed, seven plucked, three organ, two piano and zero pitched percussion. Pitched percussion has only 33 eligible arrivals. The five severe cases are two violin and three alto recorder trials.

Only [two readings](real/changed-since-dev10.csv) differ from dev10 on 2,772 primary streams including generated inputs and controls. Neither changes a departure. At [324 additional alignments](real/offset-summary.csv) departures were 99/193, 92/196 and 92/196. Two Standard low harp arrivals became [23.83 ms later](real/offset-differences.csv). An [offline trial](real/alternatives.csv) reduced departures on a 120-trace subset to 82 while losing two full holds and increasing total error. More aggressive alternatives lost arrivals or endings. None were shipped.

## Checks for unintended changes

### Cancellation and fine stability

The [22 earlier panels](safety/inventory.csv) comprise 21,338 trial slots, including 20,564 stream comparisons, 738 callback tables and 36 score checks. One changed. The 2,640 legacy beat trials, 2,160 fundamental and full-spectrum cancellation cases and 6,354 reversal trials retained their native outputs. The [864 new interference and control runs](safety/recorded/comparison.csv) on all eight families were also unchanged.

The changed example was a stationary pair centered at 478.024 Hz. At 370.95 ms its absolute step was 4.060, 11.345 and 0.083 cent. The extra [270 neighboring conditions](controls/neighbor-summary.csv) include that example. Twelve changed from dev10. Big jumps declined, but fine stability regressed.

| Stationary pair neighborhood | dev9 | dev10 | dev11 |
|---|---:|---:|---:|
| Steps over 5 cents at minima / 7,630 | 0 | 1 | 0 |
| Steps over 1 cent at minima | 48 | 57 | 46 |
| Steps over 0.1 cent at minima | 1,420 | 1,419 | 1,497 |
| Late steps over 0.1 cent / 3,720 | 0 | 0 | 57 |
| Maximum late step in cents | 0.077 | 0.077 | 0.200 |

The [additional 120 replays](safety/README.md) on the two affected recordings use controlled cancellations and dry references. Over 252 moving transitions near a dip, step errors above five cents were 0, 9 and 0. Tail errors above five cents on the accordion fell from 27 to 6 out of 108 readings on reversals, but rose from 42 to 51 out of 108 on same-direction turns. Fifteen harp trials lost 150 readings in each build. Harmonic traces and detection matched. Movement of numeric pitch can still be visible even when the harmonic traces match.

### Other recordings and controls

In the [81 field replays](controls/field.csv) on three recordings, all 405,906 callbacks matched by stream hash. All [51 previous protections](controls/field-protections.csv) passed. A further [12 older recordings](controls/older.csv) covered 2,053.888 seconds and 86,171 callbacks in Standard mode from one start position. These include concert harp, chromaharp, digital piano, electric guitar with and without amplification and kalimba. All three builds produced identical outputs on these files. The replays measure differences on recorded audio. They do not grade the displayed video or establish the absolute pitch of the original instrument. No private media is included.

The [2,688 off-grid inputs](offgrid/paired.csv), [216 bass trials](controls/bass.csv), [144 swell trials](controls/swells.csv), [360 weak attacks](controls/weak.csv), [synthetic and envelope checks](controls/control-audit.csv), [mixtures](controls/mixtures.csv) and [sweeps](controls/sweep-pairs.csv) had no output changes.

### Detection and coverage

The [recording bank](bank/README.md) covers 3,247 excerpts from 2,577 files in 71 instrument groups and eight families. Across 69,390 starts, all 4,841,472 native MONO callbacks matched the earlier builds by stream hash. The [family and instrument breakdown](bank/three-versions.csv) retains every group. A lock requires three consecutive readings within 50 cents of the catalog note. Empty means no reading in the scoring interval. A start may contain both a lock and a wrong run, and an octave run is also a wrong run.

| Main bank, all three builds | All | C6–C8 |
|---|---:|---:|
| Starts | 69,390 | 10,944 |
| Correct lock | 60,126 | 9,090 |
| Empty | 5,880 | 1,427 |
| Wrong run | 4,906 | 558 |
| Octave run | 2,116 | 198 |

Median lock time across the bank remained 158.7 ms. All 24,693 auxiliary controls agreed. On a further 324 ocarina and 864 muted trumpet starts the four harmonic traces also matched. These results preserve existing misses and octave errors. Catalog labels, nonstandard tuning, natural drift and short sustain limit interpretation. The full bank covers native MONO results. The focused harmonic checks and the [host tests](build/README.md) have separate scopes.

Start with the [offline viewer](index.html) to inspect all 84 remaining departures, 120 selected handoff examples and the stationary pair. Each trace uses its own time origin. The [development record](../../docs/v0.1.1-dev11/DEVELOPMENT.md) describes what changed and why the more aggressive alternatives were rejected.
