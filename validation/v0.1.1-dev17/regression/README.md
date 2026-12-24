# dev17 host regression

The comparison is paired to dev16. In coverage.csv, direct counts identify runs on the selected dev17 archive. The other comparisons retain previously checked output evidence under the source conditions documented in the replay instructions. Repeated recordings, shared controls and overlapping protocols prevent addition of these row counts. Trials use file inputs on a Linux host. Absolute pitch accuracy and live microphone latency need separate evidence.

## Natural recordings and multiple starts

Of 69,390 starts on 3,247 excerpts, 366 were recaptured directly. These cover every one of the 178 streams changed from dev15 to dev16, 71 instrument controls and 117 further targeted starts. Full MONO and optical evidence covers 4,841,472 callbacks. Sixteen starts on nine recordings show a new displayed pitch at 24 callbacks. The largest difference is 0.418 cent. Detection, onset, target, tracking status and strobe outputs agree. Nine affected starts belong to piano, four to pitched percussion and three to plucked instruments. The natural Kawai A5 recordings, kw_066_L, meta_050_1, the flagged D3 electric guitar, D4 trombone and chromatic harmonica retain their dev16 outputs.

| Measure | dev16 | dev17 |
| --- | ---: | ---: |
| Nominal locks | 60,126 | 60,126 |
| C6–C8 locks in 10,944 starts | 9,090 | 9,090 |
| Empty starts | 5,880 | 5,880 |
| Starts with a wrong run | 4,906 | 4,906 |
| Starts with an octave run | 2,116 | 2,116 |
| Median / P90 acquisition, ms | 158.73 / 253.97 | 158.73 / 253.97 |
| One-hop retreats over 0.1 cent | 142,688 | 142,681 |
| One-hop retreats over 0.25 cent | 81,779 | 81,776 |
| One-hop retreats over 1 / 3 / 5 cents | 16,500 / 3,153 / 973 | 16,500 / 3,153 / 973 |

The one-hop denominator remains 2,350,058. At 0.1 cent the two-, three- and four-hop counts fall by 12, 13 and 15. At 0.25 cent each falls by two. Opposing travel over three and four hops falls by 18 and 29 at 0.1 cent, and by 7 and 11 at 0.25 cent. At 1, 3 and 5 cents all reported totals are preserved.

There is a cost on plk_han_072_042. At 44.1 kHz with the direct strong profile and leading pads 583 and 700, the nearest-callback display used to follow the signs of the 650 and 750 ms spectral intervals with roughly +0.4 and −0.4 cent of travel. All four intervals become flat under the 0.25-cent criterion. With the 1.5-hop delay there is no directional class change. On plk_cg_055_011 the displayed travel on the 750 ms upward interval moves slightly farther from the spectral estimate at both delays. These natural-tone spectral estimates are sensitive to timbre and guide alignment. See bank/motion.csv and bank/edits.csv.

## Response and off-grid tuning

The paired reversal test retains the same 217 of 288 events by 240 ms, with median 110.08 ms and P90 177.97 ms. Each mirrored condition uses both signs of its reversal and both signs of its hold. Four of the 576 hold streams differ at 43 callbacks on plk_cg_058_014 and plk_han_064_013, with peak change 0.588 cent. No reversal stream differs and all paired scores match. The continuous test preserves the same 513 of 1,152 halfway events by 240 ms, median 168.54 ms and P90 218.92 ms. All matched times agree. No continuous arm was gained or lost.

All 2,688 off-grid comparisons agree with dev16. All 14 traces of the affected Hang recording, plk_han_064_014, were recaptured. The −2-cent automatic attack at A4 490 Hz, −49.7 cents initial offset and 44.1 kHz still misses the strict frozen-guide result. The +2-cent slow midpoint stays at 177.579 ms. On the regular panel the strict count remains 197 of 1,536 for the fixed guide and 198 for the same-version guide.

## Auxiliary controls

A9 reran 2,967 of 24,693 trials. These included 386 onset-window rows, 23 extra-start rows and all 2,558 cases in the seven legacy control panels. All 16 final table digests match dev16. The range check reconstructed both original dev16 tables, checked the presence and status of each scored callback and selected every group with an edited frequency or a tracked first frame. The first 500 ms still show 9,210 stable detections, 714 empty trials, 1,473 trials with a wrong label and 633 with an octave error across 10,504 range cases.

Of the 21,726 retained auxiliary comparisons, 1,599 tail trials used an instrumented dev16 publication site. It reported zero root publications, and the four table hashes still match dev16. The other retained comparisons cover 10,118 range rows, 1,489 extra starts, 2,280 acoustic trials and 6,240 treble-level trials. The 2,558 fresh legacy controls are separate from the private video recordings.

## Interference and field recordings

All 9,694 interference streams in the twelve panels use retained A9 comparisons. The A8 screen recaptured 864 unison streams and verified both ordered input and output digests. Across the 288 fixed-shape unisons there are still 524 late steps above 1 cent and 533 such steps near a dip. These are event counts. A single input can contribute more than one event.

The 93 private recording traces include 81 runs on three primary videos and 12 on older videos. They cover 492,077 callbacks. A8 checked all 15 decoded PCM hashes and directly matched four older standard zero-pad traces. The A8 recording rerun stopped there to prioritize A9. The other 89 A8 traces and all 93 A9 traces use stored output evidence. No private recording or decoded audio is included.

The optional host inventory in field/optional-host-checks.csv is taken from the A8 no-fixtures run. These checks use a separate set of 13 named fixtures across six suites. All 19 checks remain skipped. For 17 checks the 11 documented source IDs and expected PCM hashes have no match among those 15 videos. Two further files, repro_buzz_real.f32 and repro_cs6_real.f32, lack a provenance mapping. Their overlap is unknown. None of the 93 traces is counted as satisfying a skipped host check.

## A8 and A9 comparison

The release candidate is the A9 core with SHA-256 a55163830000e9531473c89f033cd5d3b4f97c6a9f244e8e449b5029d44dd9a2. The screen directory is an intermediate report. Its dev17 columns describe A8. See arm-comparison.csv for digest counts and the separate direct coverage for each archive. Where the inputs were directly tested on both archives, the paired evidence agrees. The A9 replay includes every originally identified dev16 difference in the selected regression inputs. It does not use an A8 peak bound to decide safety. These comparisons address the historical suite only. The additional gap-boundary and injected-bend tests are reported separately.

## Interpretation of retained comparisons

The screen depends on unchanged detector and tracker code, the same root entry conditions and complete historical outputs for each relevant interval. A9 can scale ordinary-path corrections above a 3-cent gap on an extension. A first accepted hop requires a gap below 2 cents. The screen assumes that a dev16 publication capable of starting a different continuation is visible in the emitted pitch. A tiny accepted correction could hypothetically round to the original frequency while saving state. On a later hop, A9 attenuation could bring a formerly rejected correction inside a pitch margin. Stored output hashes alone cannot exclude this case. Treat the retained comparisons as conditional. The test instructions give an independent full replay procedure.
