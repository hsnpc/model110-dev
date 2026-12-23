# Instrument Tuner 110 · dev16 validation

[Open the offline trajectories](index.html) · [Reproduce the tests](../../tests/v0.1.1-dev16/README.md) · [Implementation and rejected proposals](../../docs/v0.1.1-dev16/DEVELOPMENT.md) · [Android checks](build/android/README.md)

**Disposition — development build.** The final native core starts with `42106501448b`. It reduces departures on specific plucked and struck notes. The independent 48-file group reproduced the previous failure counts and lost one strict hold. The high tail of start-position variation persists. These results do not establish a general improvement in live-instrument accuracy.

## Original scoring protocol

Each of 96 distinct excerpts from eight families receives one assigned adjustment size, both signs, five paths and three settings. Evaluate native callbacks 100–600 ms after movement ends. Tolerance is the smaller of 1 cent and one quarter of the movement. Three consecutive valid readings inside tolerance confirm arrival. Eligibility requires three consecutive valid follow-up readings. Three consecutive readings outside tolerance after arrival count once per trial. Unresolved means that a run above 1 cent after arrival lacks strict confirmation in the last three readings. A strict hold additionally needs at least 90% of the window inside. The original historical guide and source-derived tolerance are unchanged.

| Historical outcome | dev14 | dev15 | dev16 | Proposed dev16 goal |
| --- | ---: | ---: | ---: | ---: |
| Arrivals | 1,712 | 1,713 | 1,715 | ≥1,713 |
| Eligible for follow-up | 1,630 | 1,631 | 1,632 | ≥1,631 |
| Departures | 246 | 241 | 232 | ≤230 |
| Unresolved after >1 cent | 81 | 72 | 67 | ≤65 |
| Sustained >5 cents | 22 | 19 | 19 | ≤15 |
| Downward unresolved | 42 | 42 | 37 | ≤36 |
| Departures at 0.5 or 1 cent | 128 | 128 | 124 | ≤120 |
| Final confirmations | 1,444 | 1,447 | 1,454 | ≥1,447 |
| Strict holds | 459 | 459 | 460 | ≥459 |
| Valid observations | 50,995 | 50,995 | 50,995 | ≥50,995 |

All nine removed departures and five fewer unresolved trials survive restriction to the 1,631 mutually eligible cases. None were added. The same comparison on the fixed dev15 clock gives 241 to 232 departures. Arrival median and P90 on matched arrivals were unchanged at 261.94 and 437.54 ms. The plan's 436.73 ms uses the older three-build overlap. All arrivals, including new ones, yielded 263.14 and 438.55 ms in dev16. Four unresolved cases in each version lack full endpoint evidence. They remain in the totals.

The movement toward target in the upward arm accounts for four fewer fine departures. Downward departures fell by five, from 116 to 111. Unresolved upward trials stayed at 30. The other half of the historical source split stayed at 140 departures and 30 unresolved. Removing any single recording still leaves at least five fewer departures and two fewer unresolved trials. The 95% recording bootstrap change intervals are −22 to 0 and −14 to 0 trials respectively. The 2,000 resamples preserve dependence across settings and movements from each recording.

[Trial rows](history-legacy.csv.gz) · [All group counts](history-legacy-summary.csv) · [Transitions and cluster intervals](history-legacy-paired.csv) · [Edited movements](history-legacy-changes.csv) · [Stage observations](stages.csv.gz)

## Nine starts with frozen dev15 controls

The 25,920 movements include successes, misses and both signs. Each source also has untreated and amplitude-matched controls. These totals use a different guide from the original panel. Never sum the two panels.

| Outcome | dev14 | dev15 | dev16 |
| --- | ---: | ---: | ---: |
| Arrivals | 15,526 | 15,540 | 15,558 |
| Follow-up eligible | 14,875 | 14,889 | 14,901 |
| Eligible without departure | 12,588 | 12,595 | 12,666 |
| Departures | 2,287 | 2,294 | 2,235 |
| Unresolved after >1 cent | 994 | 991 | 936 |
| Sustained >5 cents | 225 | 221 | 207 |
| Strict final confirmations | 12,876 | 12,884 | 12,956 |
| Valid observations | 461,686 | 461,686 | 461,686 |

Every dev15 eligible trial remained eligible. All 59 removed departures and 55 removed unresolved trials survive the common-set check. No new departures or unresolved trials occurred on this panel. The decline was concentrated in a classical guitar, a hang drum and an electric guitar. Removal of the largest contributor leaves 24 fewer departures and 20 fewer unresolved cases. All 14 fewer severe runs came from a single recording. The bootstrap intervals include zero. Downward departures fell from 1,188 to 1,133, unresolved from 574 to 519. The upward arm changed from 1,106 to 1,102 departures, and its 417 unresolved cases were unchanged.

Worst-position counts fell from 305 to 296 departures and 139 to 133 unresolved runs. The worst positions differ by metric. Pooled matched median and P90 arrival time remained 260.79 and 452.31 ms. At 19 common times per movement, the RMS spread across starts of 2,112 fully supported conditions had a median of 0.45038 to 0.44995 cent and a P90 of 3.72219 cents in both versions. For 708 fine conditions the median stayed at 0.27684 cent. The median spread after control subtraction was 0.45538 to 0.45438 cent. Thus the average stability change does not resolve the tail.

The independent paired-sign calculation at equal source times gave 206,440 common samples. Mean absolute common displacement fell from 1.2022 to 1.1963 cents. Mean absolute differential response error rose from 2.1287 to 2.1310 cents. Common output shifts and differential response are distinct. Both metrics include repeated settings from the same file.

[Matched traces and scores](phase-15.csv.gz) · [Each position and family](phase-15-summary.csv) · [Paired tests](phase-15-paired.csv) · [Per recording](phase-15-sources.csv) · [Start spread](spread.csv.gz) · [Paired signs](differential.csv.gz) · [Changed samples](frames.csv.gz)

## What the reference measures

The independent harmonic-peak median gives a less favorable result. Departures rose from 334 to 340 and unresolved counts from 265 to 271, with eligible trials decreasing from 662 to 659. The six added departures share one classical guitar. The harmonic reference does not support the last three readings for any of these six. The counts are retained. In total the estimated reference supports 41,368 valid observations, compared with 50,995 under the original guide.

On 167 changed historical readings inside the scoring window, a separate zero-lag measurement of the first partial gave mean absolute errors of 1.412 and 0.505 cent. The second order moved farther from the display. This pattern persists under timestamp shifts of 24, 48, 72 and 96 ms. A resolved first partial and an aggregate of inharmonic lines can disagree. Neither comparison gives live ground truth.

[Alternate reference](history-spec-summary.csv) · [Edited trials](history-spec-changes.csv) · [Individual orders and timestamp sensitivity](partial-reference.csv)

## Offset and gain checks

Four at-risk recordings were shifted by −63, −23, +19 and +31 cents relative to their assigned detuning, at gains of 1, 0.8 and 0.5. In the [1,440 movements](offsets.csv.gz) arrivals increased from 730 to 764, eligible cases from 696 to 730, departures fell from 257 to 179 and unresolved trials from 167 to 89. Strict holds stayed at 165. Nine new departures were all newly eligible −5-cent downward adjustments of a classical guitar shifted by +31 cents in Standard mode. All nine ended without strict confirmation. Their three paths each repeat at three gains.

No stationary control in the 288 dry or matched-dip cases newly departed. All 108 electric guitar replays at +19 cents matched dev15 exactly. The wider prototype lost six matched-dip controls at that offset. The final implementation discarded its five-hop extension, giving up two provisional recoveries in the historical count. The fourth offset source is a D4 button accordion. The D3 electric guitar belongs to the separate instrument bank. The wider prototype had already been checked on the separate confirmation roster. The same roster was replayed after the stationary test prompted the removal.

## Independent confirmation

The [confirmation roster and detailed report](confirmation/README.md) cover 48 other upstream sources. Both builds had 782 arrivals, 752 eligible trials, 122 departures, 34 unresolved trials and two severe runs in 1,440 movements. One strict hold was lost, 248 to 247, on a −2.4-cent hang drum movement through a dip. Its arrival moved from 201.09 to 320.14 ms. Matched median arrival moved from 240.54 to 241.08 ms. P90 remained 478.27 ms. The 45-file subset with further historical exclusions had unchanged streams. All 480 generated two-turn cases and 24 stationary harmonic controls had unchanged traces. The 120 irregular-block comparisons per version matched exactly.

A 900 or 1,200 ms endpoint is unsupported after the usual stop in these files. The separate earlier stop and retimed sensitivity panels gave identical outcomes on all 960 paired endpoints. No missing tail was filled in.

## Inherited control and at-risk starts

Using the earlier dev13 untreated guide reproduces every archived dev14 and dev15 score and driver hash in the 2,214 retained replays. This group consists of the 246 dev14 historical failures at nine positions. The original position has a different control from the historical scorer.

| Measurement under the dev13 guide | dev14 | dev15 | dev16 |
| --- | ---: | ---: | ---: |
| All 25,920 departures | 2,284 | 2,295 | 2,236 |
| All 25,920 unresolved | 1,000 | 1,001 | 946 |
| Eligible in the 2,214 retained replays | 1,708 | 1,717 | 1,717 |
| Retained departures | 757 | 763 | 718 |
| Retained unresolved | 311 | 311 | 270 |
| Other eight positions, eligible | 1,462 | 1,471 | 1,471 |
| Other eight positions, departures | 513 | 524 | 488 |
| Other eight positions, unresolved | 230 | 239 | 203 |

Both proposed other-position goals were met. The dev15 regressions on the piano D♭2 remain. All nine starts that became eligible and then departed still departed, seven without strict return. The two additional electric-guitar departures at a shared start also persisted. None of these eleven traces changed. Improvements elsewhere account for the lower total.

[All inherited-control trials](phase-13.csv.gz) · [Retained subset and directions](phase-13-summary.csv) · [Paired changes](phase-13-paired.csv) · [Start consistency per recording](phase-13-sources.csv)

## Family comparison

Each family contributes 12 recordings and 3,240 signed movements on the nine-start panel. Counts use the same dev15 controls for all three versions. The number of eligible observations differs substantially among families.

| Family | Eligible dev15 → dev16 | Departures dev14 → dev15 → dev16 | Unresolved dev14 → dev15 → dev16 |
| --- | ---: | ---: | ---: |
| Bowed | 1,378 → 1,378 | 348 → 348 → 348 | 171 → 171 → 171 |
| Brass | 2,099 → 2,099 | 395 → 392 → 392 | 204 → 201 → 201 |
| Free reed | 2,160 → 2,160 | 322 → 323 → 323 | 73 → 73 → 73 |
| Organ | 2,408 → 2,408 | 259 → 259 → 259 | 91 → 91 → 91 |
| Piano | 1,784 → 1,784 | 113 → 124 → 124 | 63 → 69 → 69 |
| Pitched percussion | 750 → 760 | 53 → 53 → 33 | 37 → 37 → 17 |
| Plucked | 1,896 → 1,898 | 332 → 330 → 291 | 131 → 125 → 90 |
| Woodwind | 2,414 → 2,414 | 465 → 465 → 465 | 224 → 224 → 224 |


## Six sizes at the original start

The [17,280 replays](cross-15.csv.gz) cross each file with both signs of 0.5, 1, 3, 5, 10 and 20 cents, five paths and three modes. All 2,880 assigned-size originals also appear in the nine-start panel. The union contains 40,320 distinct motion conditions. The controls are fixed to dev15.

| Outcome | dev14 | dev15 | dev16 |
| --- | ---: | ---: | ---: |
| Arrived | 10,468 | 10,470 | 10,486 |
| Eligible | 10,031 | 10,033 | 10,039 |
| Departures | 1,648 | 1,636 | 1,610 |
| Unresolved after >1 cent | 684 | 668 | 637 |
| Sustained >5 cents | 147 | 143 | 141 |
| Final confirmations | 8,645 | 8,655 | 8,693 |
| Strict holds | 3,290 | 3,295 | 3,289 |
| Fine-turn departures | 744 | 738 | 743 |
| Fine-turn unresolved | 103 | 93 | 93 |
| Fine-turn holds | 885 | 889 | 881 |

Six follow-ups were lost and twelve gained. No arrival was lost. Of the 10,027 common eligible trials, 36 lost a departure and six gained one. All 32 resolved failures were on that common support. Four new departures entered with new eligibility. One of these was a severe unresolved −3 cent hang drum trial with a pause in Standard. On the clock fixed after dev15 arrival, the count fell from 1,636 to 1,614. Median and P90 arrival times for matched arrivals stayed at 252.86 and 451.27 ms.

The downward arm improved from 778 to 754 departures and from 336 to 305 unresolved cases. The fine subset of 5,760 trials lost four departures while adding nine. All nine new cases come from one classical guitar. Six were shared eligible −0.5 or −1 cent reversals or pauses, the other three newly eligible ±1 cent turns. The same recording lost eight strict holds. The six follow-up losses were also on this recording. This is the main trade-off in the expanded movement tests. In the nine-start panel with assigned sizes only, fine departures fell from 1,059 to 1,055 and unresolved cases stayed at 80. Neither test shows a broad improvement for small adjustments.

[Size, direction and family](cross-15-summary.csv) · [Gains and losses](cross-15-paired.csv) · [Affected inputs](cross-15-changes.csv) · [Every movement transition by panel](transitions.csv)

The [3,024 additional trials](extra.csv.gz) cover both signs and all three settings at the other eight positions for 63 additional source, path and size combinations. Inclusion required an output change at the original start. Sizes already tested at nine positions were excluded. This is a selected diagnostic subset of six files. Its rates do not estimate prevalence in the population.

| Other eight starts on selected combinations | dev15 | dev16 |
| --- | ---: | ---: |
| Arrivals | 1,314 | 1,439 |
| Eligible | 1,314 | 1,391 |
| Departures | 298 | 183 |
| Unresolved after >1 cent | 277 | 73 |
| Runs above 5 cents | 64 | 41 |
| Strict holds | 402 | 359 |
| Fine departures in 1,056 trials | 13 | 103 |
| Fine unresolved | 0 | 0 |
| Fine holds | 159 | 115 |

On common eligible follow-ups there were 222 fewer previously observed departures and 40 new departures, all of the latter on fine movements. Of the 90 new fine failures, 50 were newly eligible. A single classical guitar contributed 89 of 90. The median peak after arrival was 0.499 cent, 46 peaks were at most 0.5 cent, 88 at most 1 cent and the maximum was 1.065 cents. None had sustained unresolved excursions above 1 cent. The nine added fine departures at the original start had peaks between 0.545 and 0.879 cent. A small excursion matters at the strict 0.125 and 0.25 cent bands.

The 17 new unresolved cases were all newly eligible downward movements, 14 on the hang drum and three on the classical guitar. Restricting to the 1,274 mutually eligible cases reduced unresolved trials from 277 to 56. All [166 adverse rows](adverse.csv) in the size and selected follow-up panels were directly replayed, including lost eligibility, final confirmation and hold cases. Both input and native driver hashes were required to match. [Selected combination summaries](extra-summary.csv) keep the populations separate.

## No imposed pitch change

The [5,184 controls](untreated.csv.gz) include the untreated recordings and matching amplitude dips, at nine starts and all settings. A classical guitar changed in 27 streams and a hang drum in 12. The largest display change was 0.953 cent. Across 93,428 common supported readings in the 585–1,085 ms window, both versions recorded 5,883 steps above 1 cent and 373, 87 and 25 brief reversals above 1, 3 and 5 cents. Total travel increased by 27.40 cents. On the 319 changed readings across the recordings, mean absolute distance to the first partial at zero lag increased from 0.425 to 0.480 cent. This is a cost of the correction when a genuine adjustment has not been imposed. These recordings still contain natural frequency variation.

On the independent [216 low-register controls](controls/bass.csv), [144 companion-tone controls](controls/swells.csv) and [216 chromatic harmonica interruptions](controls/harmonica.csv), dev16 matched dev15. The latter includes the Basic same-direction continuation, three interruption times, matched holds, opposite directions, amplitude dips, silence and fresh attacks. The original 29 retreats above 3 cents and 21 of 144 halfway confirmations remain.

## Verification of the final revision

The [prototype comparison](screen/README.md) records the removal of a five-hop continuation. A preceding clamp correction can be shared with dev15. A successful renewal can only replace an untouched carrier. It makes a new step of more than 1.35 cents by construction, clearly visible in a full output digest comparison. A failed renewal test cannot uncover a root adjustment when removed. Starting the root blend requires the opposite sign of the velocity product. Continuing the root path requires a root publication on the preceding hop. That hop instead emitted the clamp correction or a renewal. Neither adjustment enters the internal carrier. These conditions permit reuse only when the entire output stream matched dev15.

All 2,880 historical movements were rendered directly with the final production core. On the 23,040 additional starts, 14,400 additional sizes and 5,184 controls, previously identical full streams were reused. All 148, 155 and 39 differing streams were run again. Of these, 148, 153 and 39 remained different. The [starts](build/narrow-starts.csv), [sizes](build/narrow-sizes.csv) and [controls](build/narrow-controls.csv) logs show the counts by recording. The replay script supplied here always runs the complete panels on the requested source.

A second direct check covered all such inputs on the six affected sources, plus six inputs per panel on each of the remaining 90 sources. All 4,284 driver digests matched the selected run. [Starts](build/recheck-starts.csv.gz) · [Sizes](build/recheck-sizes.csv.gz) · [Unadjusted inputs](build/recheck-controls.csv.gz)

The [address and undefined behavior checks](build/sanitize.log) passed 36 base runs with 2,736 published frames. The [additional six-route check](build/sanitized-paths.csv) covered 108 runs with 6,978 callbacks. Split input and reset reproduced complete microphone results. The pickup, locked-target and preset routes were identical to dev15. The 18 historical changes were tested over all six routes.

## Detection, response and interference

The [regression report](regression/README.md) includes baseline reconstruction, final-core rechecks, sample identities, and the individual worse cases. The tables below compare the native dev15 and dev16 implementations. A lock count measures a qualifying event, so a trial can also contain a wrong run.

| Measurement | dev15 | dev16 |
| --- | ---: | ---: |
| Nominal locks in 69,390 starts | 60,126 | 60,126 |
| Starts without output | 5,880 | 5,880 |
| Incorrect runs | 4,906 | 4,906 |
| Octave runs | 2,116 | 2,116 |
| C6–C8 nominal locks in 10,944 starts | 9,090 | 9,090 |
| Median and P90 acquisition, ms | 158.73 / 253.97 | 158.73 / 253.97 |
| Reversal confirmations by 240 ms in 288 trials | 217 | 217 |
| Median and P90 reversal time, ms | 110.08 / 177.97 | 110.08 / 177.97 |
| Continuous halfway events by 240 ms in 1,152 trials | 513 | 513 |
| Median and P90 continuous time, ms | 168.54 / 218.92 | 168.54 / 218.92 |
| One-hop excursions over 1 / 3 / 5 cents | 16,500 / 3,153 / 973 | 16,500 / 3,153 / 973 |

The [acquisition bank](regression/bank/comparison.csv) contains 3,247 excerpts with 71 instrument labels and 4,841,472 callbacks. No detection, onset, target, track or optical ring differences occurred. Displayed pitch changed on 505 callbacks in 178 starts from 33 clips. The largest difference was 2.0924 cents on an A5 piano note. The D3 electric-guitar excursion and D4 trombone plateau conflict persist. The [reversal](regression/transfer/reversal.json) and [continuous](regression/transfer/series.json) confirmations occurred on identical trials with unchanged timing.

The one-hop comparison uses 2,350,058 supported windows. There were 177 additional brief retreats above 0.1 cent and 107 above 0.25 cent. The [longer span checks](regression/bank/span.csv) found one, four and two additional retreats above 1 cent over two, three and four hops respectively. Opposing travel above 1 cent rose by 15 at three hops and 46 at four. These differences and the sensitivity of the natural motion comparison to alignment preclude a general claim of improved instantaneous stability.

The [auxiliary comparison](regression/auxiliary/controls.csv) retained the dev15 classifications in 24,693 additional trials. On [9,694 interference streams](regression/safety/summary.csv), output was identical. The fixed unison subset still contains 524 late steps over one cent. All 864 unison streams were checked directly with the delivered core. The remaining matching streams are covered by the revision comparison above.

In the [off-grid panel](regression/offgrid/fixed-changes.csv), 4 of 2,688 streams changed on a single hang drum. At A4 = 490 Hz and an initial −49.7-cent detuning the −2-cent attack in Standard lost a strict hold with the fixed control. In this group, strict passes fell from 198 to 197 of 1,536. The 1 and 5 cent holds were preserved. The +2-cent slow turn gained a halfway event at 177.58 ms. A build-specific untreated control gives unchanged aggregate outcomes.

[Three recent recordings](regression/field/primary.csv) supplied 81 traces and 405,906 callbacks. [Twelve earlier recordings](regression/field/older.csv) supplied 12 traces and 86,171 callbacks. All 93 outputs matched. Only identifiers, digests and metrics are included. These are offline replays of field audio.

## Host and Android verification

All 36 treble transitions matched the portable observer. Native MONO limits, POLY isolation and guide tone checks passed. The daily MONO panel contained 315 trials, with 259 guarded and 56 diagnostic. The [initial concurrent host run](build/concurrent.log) exceeded the wall-clock occupancy limit in the 48 kHz sidecar test while the large replay workers were active. The same native library and limits were tested again with one suite worker as the other workloads finished. The [repeat](build/host.log) passed all 20 suites and 250 checks. Nineteen optional fixture checks were skipped. The field comparison above is separate. [Occupancy](build/occupancy.log) on the repeat was 0.48% idle, 6.34% bass and midrange, 6.65% mixed and 6.99% treble.

In a separate [six-run comparison](build/timing.csv) of the two cores, the largest median thread-time increase was 0.160 percentage points on turn input, 3.681% to 3.841%. The other positive changes were 0.067 and 0.019 points for modulation and treble. These are short host benchmarks. See the [individual timings](build/benchmark.csv) for the ranges.

The [Android record](build/android/README.md) covers the debug APK, unsigned release APK and release app bundle. Native libraries for arm64-v8a, armeabi-v7a and x86_64 passed packaging and alignment checks. Version code 19 was preserved. The [artifact digests](build/deliverables.sha256) cover the app sources, debug APK and offline viewer. Chromium verified the [offline viewer](build/viewer.log) at seven widths and all 2,880 original conditions on both reference options.

This remains an experimental development build. The early reference-specific gains justify further testing of MONO settling. The small-turn losses, residual start sensitivity, conflicting references and flat independent results argue against promoting the change to a release. There was no physical device or live microphone test. No production signing or store submission was performed.
