# Portable MONO regression results for v0.0.18

[How to replay](../../../tests/release18/controls/README.md) · [Baseline hashes](baseline.csv) · [Paired counts](summary.csv) · [Timing changes](latency.csv) · [Panel coverage](panels.csv) · [Changed values](changed.csv) · [Result hashes](files.csv)

The v0.0.17 native archive starts with `36760993`. All shipping v0.0.18 controls use `5888c3fc`. Before the change, 28 recaptured reference tables and streams reproduced their frozen results exactly. The remaining checks use the archived v0.0.17 outputs and the same known stimuli. Each profile, onset or pitch transformation can reuse the same recording. Results describe this panel and the native MONO engine. The tests exclude device audio, room acoustics and UI timing.

## Acceptance and weak attacks

All 6,439 daily engine rows matched the reference, including 259 passing trials and 56 diagnostic trials without pass thresholds. Both versions passed the 200 weak attacks in that set. Across the 259 thresholded trials, both produced 3,465 correct, 568 unvoiced and 14 wrong samples with no octave substitutions. The 36 treble transitions, 24 limit and isolation checks and eight live changes at the A4 extremes also passed unchanged.

## Development decisions

The [development record](development.csv) separates rejected builds from the final comparison. An early candidate `bedaa358` lost five successful endpoints on the changing MIDI 94 trajectories with ±10 cents of 5 Hz vibrato. There were 9 successes in 30 cases for v0.0.17 and 4 for this candidate. Late center readings more than five cents from the guide increased from 454 to 597. A tighter plateau check in `8cd0d50c` restored the reference result in this subset. The shipping build also maintained all nine original successes.

A separate pilot `e080a479` lost a three-frame settlement in Standard for A3 rising three cents with only 1f and 2f under amplitude modulation. The upper median absolute error from 1,350 to 1,650 ms rose from 0.448 to 1.558 cents. The final build restored 0.448 cents and the original 361.8 ms settlement delay. Strong retained 0.494 cents and 266.5 ms throughout. These cases guided development.

The earlier integrated build `08fe255e` required a root level above 6.5% of the upper line before using the third harmonic as evidence against a decaying track. The final version requires more than 10% for this comparison. This test only applies while checking a competing lower series. The cutoff on a second harmonic is unchanged. All 74 decoded [panel tables and streams](refinement.csv) matched the previous build exactly. These controls do not include the full-bank decay panel that motivated this change.

## Trajectories and unequal beating strings

All 300 moving [shapes](shapes/trials.csv) crossed the first midpoint in each version. Three profile runs of the same overshoot crossed 23.81 ms earlier. No crossing came later. Final three-reading matches held at 150 of 150 without vibrato, 126 of 150 with vibrato, and 150 of 180 intermediate pauses. Both versions produced 524 late samples more than five cents from the final center. This metric uses the trailing 200 ms average of the published pitch.

Unequal stationary pairs kept zero unvoiced readings in 513 minima per mode. The pitch lay more than five cents beyond the physical two-line interval in 22 Standard and 6 Strong observations per version. [Across the entire sustain](beat-holdout/stability.csv), 163 of 6,420 observations lay that far outside the interval and 368 lay over one cent outside. Both builds met these same counts. A failure outside the interval can occur even when neither note moves.

## Additional sparse A3 follow-up

[Paired trials](neighborhood/trials.csv) · [Every published pitch in cents](neighborhood/frames.csv.gz) · [Stimuli and endpoints](../../../tests/release18/controls/neighborhood.py)

The follow-up uses two harmonics, amplitude modulation, six combinations of reference, offset and timing, and two microphone profiles. The ramp starts one second after onset. Each pair hears identical samples. This check was added after selecting the release candidate. The fixed tones and ±1.5 and ±3 cent conditions kept all counts and event timings.

| Sparse ±6 cent moves | v0.0.17 | v0.0.18 | Gains | Losses |
|---|---:|---:|---:|---:|
| Three successive readings within half a cent | 12/24 | 13/24 | 2 | 1 |
| Held within half a cent | 11/24 | 10/24 | 2 | 3 |
| Held within one cent | 13/24 | 13/24 | 0 | 0 |
| Late readings within half a cent | 374/860 | 353/860 | 66 | 87 |

Held means at least 75% of the readings from 200 ms after the end of the ramp. Two half-cent losses in the A4 = 444 Hz downward turns sit very close to the threshold. The median error in each mode rose from around 0.497 to 0.502 cents. The other loss was a downward turn at A4 = 390 Hz in Strong, where median error rose from 0.257 to 0.682 cents. Both gains were upward turns at the same reference. Three shared successes were one hop later. Across all 72 moving trials, neither version lost the pitch or missed by over 50 cents in the late window. The 367 readings with over five cents of error remain a limitation when motion is very small or masked by beating.

## Transitions, partials and fades

| Panel | v0.0.17 and v0.0.18 |
|---|---:|
| [Balanced 210 ms note changes](field/balanced/v018.csv) | 604/960 |
| [C7–C8 neighbors](field/neighbors/v018.csv) | 856/1,062 |
| [Treble descents](field/descending/v018.csv) | 108/108 |
| [Recorded octave changes](field/pairs/v018.csv) | 50/80 |
| [Independent upper attacks](field/synthetic/v018.csv) | 24/24 |
| [False upper attacks in the same panel](field/synthetic/v018.csv) | 0/72 |

The first three panels matched on every row, including all profiles. Balanced transitions still have 76 sustained other pitches and one sustained octave. The C7–C8 panel still has 40 sustained other pitches, no sustained octaves and 24 returns to the previous note after acquisition. On recorded octaves, a flute with vibrato took one more hop in Standard and one fewer hop in Strong on a different stimulus. The median delay was unchanged at 139.8 ms. Matched-energy ambiguity remains. Both versions select an upper pitch in 22 of the 36 lower-preference controls.

Across [1,872 fade and release trials](fades/v018-trials.csv), both versions acquired 1,518 early and 1,131 late targets. All third-hit times matched. Of 11,166 independently supported late hops after acquisition, 10,792 were correct and 374 were blank in each version. The full panel includes unsupported regions, low-energy tails and note changes. There, late wrong samples dropped from 808 to 806 through two isolated corrections during a handoff and a restart. The 57 sustained wrong and 50 sustained octave outcomes remained. No output persisted at least 100 ms after a mute or damp command. Neither version produced an out-of-range pitch or off-grid chromatic target.

## Historical synthetic controls

The [546 trials](synthetic/trials.csv) retained 536 early acquisitions. Across 58,422 readings after 650 ms there were two blanks, 192 errors over 50 cents and zero over 200 cents in each release. Stationary single-source minima retained zero blanks and zero errors over five cents in 1,474 readings per mode. Each build had 96 Standard and 97 Strong minima beyond one cent.

Across 416 moving cases there were 338 then 340 three-hop half-cent matches. Both additions occurred on the same A4 pair with an upward 42-cent shift, where a unique target is ambiguous. Restricting the comparison to the 312 single-source turns kept 276 half-cent matches and 290 one-cent matches in each release. The decaying C6 signal with a 42-cent upward ramp crossed its midpoint 143 ms earlier in both modes, from 627.5 to 484.5 ms. No moving case crossed later in this set. The original ring scorer found 4,993 and 4,985 opposite-direction readings out of 105,674 and 105,672 directional opportunities respectively.

The [432 additional sweeps](sweep/sweep-summary.csv) preserved 99 crossings, 87 three-frame matches and 57 occupied endpoints among 108 moving AM trials. Their 2,268 endpoint samples included 1,495 matches and 114 errors over five cents, with no blanks or errors over 50 cents. Dry moving trials retained 96 of 108 occupied endpoints. Average absolute error in those trials rose slightly from 0.10544 to 0.10561 cents. The stationary AM and fixed-pair controls kept 101 and 105 occupied endpoints out of 108 each. The [AM ring panel](sweep/ring-summary.csv) preserved 336 opposite directions among 17,242 directional observations and 248 large phase residuals among 16,756 usable adjacent pairs.

In the sweeps, the midpoint delay increased from 91.0 to 138.6 ms on one waveform repeated under three profiles. This was a 273.26 Hz tone moving down 20 cents over 800 ms under 1.1 Hz AM. The final three-hit time was unchanged. Without AM, three crossings and six final hits occurred one hop earlier. The historical [288 dynamic controls](host/dynamics/trials.csv) kept all 288 acquisitions and all 224 ramp crossings. Four A4 turns from +25 to −5 cents settled 71.5 to 214.5 ms earlier, and none settled later in that panel. The separate 56 recorded dynamics cases retained all 51 measured crossings at the same times.

## Note retention

The [1,028 trials](retention/tables/attacks.csv) kept 535 of 640 main hits, 44 of 56 extra hits and 178 of 332 low-register hits. The main panel lost eleven wrong readings between 100 and 500 ms, from 2,289 to 2,278. Each became correct. There were still 398 blanks. Two synthetic octave swells account for all of this gain. Case d102 lost one upper-octave substitution in each mode at A4 = 465 Hz. Case h103 lost nine in Standard at 490 Hz. Neither input stopped producing sustained octave errors. No first three-hit time changed on the main or extra recordings. The [bass conflict check](retention/tables/paired.csv) found no new wrong or rival locks.

## Two-source ambiguity

The [324 two-source trials](duets/trials.csv) separate interval tracking from identification of one line. With two stationary sources, late readings more than half a cent beyond the physical interval fell from 326 to 196 out of 5,292. At minima alone that count fell from 51 to 39 out of 1,863. All 108 stationary pairs reached the interval in both releases. At the same time, trials reaching the upper source specifically within one cent fell from 29 to 26.

When one line moved away, both builds had 105 interval matches, 17 three-reading matches to the moving line and ten held endpoints out of 108. Prior upper-line locks fell from 15 to 13. This reduced the number of qualified midpoint crossings from four to two. Both losses are the same 287.57 Hz and 290.04 Hz pair under Pro Strong and Basic Strong. The new output was about 3.2 cents below the upper line just before the movement, despite remaining inside the interval. The 108 converging pairs kept all 108 late matches. The improvement in stationary interval tracking does not ensure that MONO follows a particular string through an overlap.

## Pitch transformations and range

[Shifted note trials](probes/trials.csv) · [Frame comparison](shifted-frames.csv) · [Status and target changes](shifted-changes.csv)

The frozen plan contains 5,252 transformations from 409 target recordings in eight families, each tested in Standard and Basic Strong. Both versions had 9,360 initial hits, 9,210 three-reading locks, 8,173 clean detections, 714 silent trials and 430 wrong-only trials. Both had 1,473 trials with some wrong pitch and 633 with an octave error. Of the three-hit locks, 1,040 of 1,088 C6–B6 cases and 751 of 884 C7–C8 cases succeeded in each build. The C7–C8 subset still has 101 silent cases and 122 cases containing an octave error. The labels describe the original recordings. Some transformations shift their physical pitches across band boundaries.

Of 220,574 observations in the first 500 ms, 836 changed numerically. One changed classification. In `random_371`, the Standard profile played a VCSL Renaissance organ E4 at A4 = 426 Hz with +134.034 cents of additional shift. At 248.98 ms the measured pitch changed from 1,033.90 Hz to 344.73 Hz, near the 344.83 Hz guide. This shortened the time to the third hit from 320.4 to 296.6 ms. Every other paired lock time matched. The number of wrong samples fell from 9,589 to 9,588, with 66,568 blank samples unchanged. Accounting for the spectral tuning offset of each source produced 9,536 then 9,535 wrong samples.

All 8,282 [resolver contracts](bounds/contracts-v018.csv.gz) passed. Supplied candidate tests check target selection independently of how the engine first finds a note. Four additional bass panels matched the original tables on every record. The guard controls retained 365 of 400 hits, synthetic partners 406 of 500, recorded partners 176 of 252 and shifted partners 155 of 252. Their sustained suspect-low counts were 0, 2, 9 and 7 respectively.

All 256 [fourth-partial handoffs](fourth/v018.csv) and 144 [richer follow-ups](fourth/rich/v018.csv) matched on every scored field. Ambiguous lower-series substitutions remain. For example, under the original mixture dominated by 4f, only 3 of 32 late lower targets were acquired. The separate [overlap panel](overlap/trials.csv) still found 28 of 32 intended successors.

The [extreme range panel](acoustic/v018.csv) combines 510 unique waveforms, 570 waveform and route combinations and four profiles. It shifts ten recorded sounds into C0 through G♯0, modifies their lower partials and adds synthetic edge probes. Every row and output digest matched. Of 2,280 trials, 1,283 reached the target within 500 ms and 1,559 within one second. The latter included 991 of 1,560 speed changes, 65 of 120 duration-preserving shifts and 503 of 600 boundary probes. The panel had 425 fully blank trials, 417 with a sustained wrong pitch and 75 with a sustained octave error. Some probes deliberately exceed the supported range. The [96 low sample rate sweeps](host/low-rates.csv) reproduced every stream. Thirteen still contain 76 estimates in total above the nominal 41% sample rate ceiling.

## Recorded turns

[Source plan](recorded/manifest.csv) · [Scored endpoints](recorded/response.csv) · [Matched frames](recorded-pairs.csv) · [Grouped changes](recorded-summary.csv) · [Frame audit](recorded-integrity.csv)

The original 82 recordings span eight families. Four or five imposed motion paths per recording and two profiles yield 738 comparisons with matched unmodified controls. The historical test compares the shift to the mapped control estimate for the same source, so changes in the original control can affect the score. It requires three consecutive readings within the tighter of one cent or one quarter of the requested move. This metric can credit a temporary match before a later departure.

| Three-reading event | v0.0.17 | v0.0.18 | Gains | Losses | Earlier | Later |
|---|---:|---:|---:|---:|---:|---:|
| Midpoint | 499 | 510 | 11 | 0 | 14 | 5 |
| Scaled endpoint | 384 | 394 | 11 | 1 | 17 | 11 |

The median delay across successful trials remained 162.62 ms at the midpoint and 223.81 ms at the endpoint. The median paired delay change was zero at each event. The median of per-trial late absolute errors fell from 0.659 to 0.587 cents across 619 trials with at least three common samples. Twenty-seven improved by more than half a cent and nine worsened by more than half a cent.

The lost endpoint was a 20-cent drop on a C6 trumpet with vibrato in Strong. Both builds crossed the midpoint at 266.67 ms. The earlier build entered the endpoint tolerance at 313.33 ms. Median late error over the available pairs rose from 1.74 to 2.45 cents. In the full panel, 1,248 wrong readings and 212 octave errors among 23,616 post-start readings were unchanged at the frame level. Blanks rose from 2,720 to 2,722. Both extra blanks were on the same late 20-cent C6 psaltery rise, one in each mode. Both profiles now reached the endpoint at 210 ms. Their median late error improved from about 19.43 to 0.44 cents.

### Additional endpoint checks after selection

[Endpoint rows](recorded-endpoints.csv) · [Counts by profile, family, path and band](recorded-endpoint-counts.csv)

This follow-up uses each trial's original late window of eight to twenty readings. It counts missing and unusable pairs against occupancy. The terminal condition requires the last three readings to meet the same scaled tolerance.

| Measure | v0.0.17 | v0.0.18 | Gains | Losses |
|---|---:|---:|---:|---:|
| In tolerance out of 11,480 observations | 4,579 | 4,696 | 158 | 41 |
| At least 75% of the late window | 231 | 236 | 7 | 2 |
| Final three | 167 | 165 | 1 | 3 |
| At least 90% plus final three | 86 | 82 | 0 | 4 |

Three of the four stricter losses were two harmonicas under three settings. A single reading per trial moved from 0.997–0.998 to 1.002–1.009 cents of error. The fourth was a +12-cent hand chime reversal in Standard. At 129 and 152 ms after the end of the ramp, relative error increased from 0.42 and 0.46 cents to 6.21 and 1.55 cents. All six remaining late observations met the tolerance. All four losses retained accurate terminal readings.

The separate final-three comparison gained one G5 piano trial and lost two profiles of an A♭6 violin and one Standard D♭7 flute. On the flute, the last two warped readings changed by less than 0.07 cents each. The mapped unmodified control moved by 6.45 and 7.12 cents. There was no independent spectral guide at those two instants. The relative discrepancy alone cannot establish the physical error.

A second check adds the programmed movement to the measured source line wherever independently available. Within those 7,956 late observations, matches within one cent rose from 2,689 to 2,730 and those within five cents rose from 5,169 to 5,215. Blanks rose from 601 to 602. The guide can be biased by vibrato or inharmonicity. These checks apply different criteria to the same samples. They do not add independent recordings to the test set.

## Background sound and host timing

All 116 [background and tone trials](ambient/trials.csv) matched, including 2,324 background-only observations without voiced output. Both builds recognized 76 of 84 tones over background sound. Only the pickup profile completed the extra descending transition.

The [separate timing probe](timing/median.csv) records thread CPU and elapsed time as percentages of the sound duration. Each row shows the median of three runs in each order on the same Linux host.

| Input | v0.0.17 first | v0.0.18 second | v0.0.18 first | v0.0.17 second |
|---|---:|---:|---:|---:|
| Idle | 0.96% / 1.09% | 0.68% / 0.69% | 0.98% / 2.12% | 0.96% / 1.07% |
| Low and middle | 10.93% / 12.22% | 10.89% / 13.08% | 11.56% / 26.05% | 10.67% / 12.19% |
| Mixed | 10.20% / 12.35% | 11.01% / 15.07% | 10.85% / 22.48% | 11.02% / 24.61% |
| Continuous treble | 13.30% / 14.89% | 12.12% / 25.98% | 9.82% / 11.03% | 13.39% / 30.35% |

Each cell shows thread CPU / elapsed time. Host contention can change both figures. This panel does not establish a speed difference or predict Android battery use.

In the [historical suite](host/host/suites/results.json), 250 of 250 active checks passed. The run skipped 19 optional field checks. The original 48 kHz elapsed-time measurement was `idle=0.84%, bassMid(0% wake)=9.85%, mixed=10.79%, continuousTreble(100% wake)=13.97%`. The limits are 2.50%, 12.50%, 13.50% and 15.50% in that order.
