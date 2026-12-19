# v0.0.14 MONO regression against v0.0.13

[Reproduction and definitions](../../../tests/release14/regression/README.md) · [Direct recordings](native-summary.csv) · [Transformed recordings](probes-summary.csv) · [Families](families.csv) · [Timing and partials](onset-and-partials.csv) · [Review list](review-changes.csv)

The native replay pairs matching cases, modes and frame times. A stable acquisition requires three consecutive readings within 50 cents of the guide in the first 500 ms. Clean acquisition requires zero incorrect frames as well. Missing frames include the initial wait. These estimates exclude phone capture, JNI polling and UI hold. The field recordings use separate guides and scoring windows.

## Direct instruments

| 3,191 screened recordings per mode | Standard 013 → 014 | Strong 013 → 014 |
| --- | ---: | ---: |
| Stable acquisition | 3,012 → 3,012 | 2,919 → 2,919 |
| Clean acquisition | 2,685 → 2,685 | 2,658 → 2,658 |
| No output | 81 → 81 | 151 → 151 |
| Voiced without a correct frame | 66 → 66 | 81 → 81 |
| At least one incorrect frame | 404 → 404 | 349 → 349 |
| At least one octave error | 144 → 144 | 115 → 115 |
| Three consecutive wrong frames on one target | 191 → 191 | 151 → 151 |
| Three consecutive frames in one octave error band | 86 → 86 | 69 → 69 |
| Wrong frames | 1,839 → 1,839 | 1,454 → 1,454 |
| Missing frames | 18,215 → 18,215 | 20,391 → 20,391 |
| Correct frames | 46,957 → 46,957 | 45,166 → 45,166 |
| First correct reading, median ms | 119.667 → 119.667 | 119.667 → 119.667 |
| First correct reading, 95th percentile ms | 235.258 → 235.258 | 238.833 → 238.833 |

The original 3,247 recordings include 56 previously flagged guide exclusions. The screened panel has 67,011 frame opportunities per mode. [Direct changes](native-changed-frames.csv) include all 3,247 recordings.

The direct trials and all 136,274 paired frame positions matched exactly.

## Transformed inputs

| 5,252 renderings per mode | Standard 013 → 014 | Strong 013 → 014 |
| --- | ---: | ---: |
| Stable acquisition | 4,687 → 4,687 | 4,421 → 4,421 |
| Clean acquisition | 4,150 → 4,150 | 3,921 → 3,921 |
| No output | 248 → 248 | 568 → 568 |
| Voiced without a correct frame | 243 → 243 | 188 → 188 |
| At least one incorrect frame | 783 → 783 | 690 → 690 |
| At least one octave error | 320 → 320 | 313 → 313 |
| Three consecutive wrong frames on one target | 559 → 559 | 452 → 452 |
| Three consecutive frames in one octave error band | 257 → 257 | 240 → 240 |
| Wrong frames | 5,470 → 5,470 | 4,119 → 4,119 |
| Missing frames | 31,189 → 31,189 | 37,107 → 37,107 |
| Correct frames | 73,628 → 73,628 | 69,061 → 69,061 |
| First correct reading, median ms | 119.667 → 119.667 | 119.667 → 119.667 |
| First correct reading, 95th percentile ms | 238.833 → 238.833 | 238.833 → 238.833 |

The 5,252 renderings cover 409 distinct source IDs and 110,287 frame opportunities per mode. Their repeated pitch, level, onset, overlap and reference variants are correlated. On mixtures, the output can belong to a different audible note. See [transformed changes](probes-changed-frames.csv).

The transformed trials and all 220,574 paired frame positions matched exactly.

## High register

| Stable acquisitions per mode | Standard 013 → 014 | Strong 013 → 014 |
| --- | ---: | ---: |
| C6-C8 (500) | 456 → 456 | 447 → 447 |
| piano C6-C8 (185) | 161 → 161 | 161 → 161 |
| F7-C8 (81) | 59 → 59 | 58 → 58 |
| G#6 (13) | 10 → 10 | 10 → 10 |
| G#7 (9) | 8 → 8 | 8 → 8 |
| C6-C8 nominal (986) | 902 → 902 | 889 → 889 |

The last row uses the source label before rendering. Piano, F7–C8 and G♯ subsets overlap the screened C6–C8 panel.

The synthetic control trials and all 21,420 paired frame positions matched exactly.

The [paired timing](paired-timing.csv) table isolates changes in first-hit and third-hit times among trials that succeeded on both builds.

## New and removed sustained integer-band deviations

The [run counts](integer-runs.csv) use at least three consecutive wrong frames within 50 cents of a single integer multiple or divisor. Orders 2, 3, 4, 5 and 9 are included. A new run can appear after acquisition. The [case list](new-integer-runs.csv) identifies new streaks, including label-excluded cases in a separate category. The table below excludes those labels. Counts are per affected trial and direction.

| Panel and profile | Trials | New lower | Removed lower | New upper | Removed upper | New on previously clean |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Native standard | 3191 | 0 | 0 | 0 | 0 | 0 |
| Native strong | 3191 | 0 | 0 | 0 | 0 | 0 |
| Probes standard | 5252 | 0 | 0 | 0 | 0 | 0 |
| Probes strong | 5252 | 0 | 0 | 0 | 0 | 0 |
| Controlled standard | 510 | 0 | 0 | 0 | 0 | 0 |
| Controlled strong | 510 | 0 | 0 | 0 | 0 | 0 |

## Pro Strong with simulated microphone gain

The preceding historical panels use the MIC engine profile with direct samples, Standard at −66 dBFS and Strong at −68 dBFS. This additional panel uses Pro Strong at −66 dBFS with the 256-sample gain simulation on both builds. Its denominators and gain differ from the direct comparison above. The 320 lower and middle examples consist of 40 screened recordings per instrument family. These trials reuse the original sources.

| Panel | Trials | Stable 013 → 014 | Clean 013 → 014 | Any octave 013 → 014 | Changed native streams |
| --- | ---: | ---: | ---: | ---: | ---: |
| C6–C8 | 500 | 472 → 472 | 446 → 446 | 14 → 14 | 0 |
| Below C6 | 320 | 275 → 275 | 248 → 248 | 18 → 18 | 0 |
| Overlapping tails | 128 | 118 → 118 | 17 → 17 | 25 → 25 | 0 |

See the [summary](pro-mic/summary.csv), [reference captures](pro-mic/v013.csv) and [candidate captures](pro-mic/v014.csv). Native stream hashes include all exported fields before and after onset. Overlap errors can include the actual ringing predecessor.

## Earlier 657-clip panel

The original recordings were replayed at 44.1 and 48 kHz, each in direct and simulated MIC conditions with 42 dB attenuation. The early window covers 638 screened clips and the later window 627 clips. This collection overlaps the direct instruments.

| Window and mode | Frames | Wrong 013 → 014 | Missing 013 → 014 |
| --- | ---: | ---: | ---: |
| 0–500 ms, Standard | 53,592 | 266 → 266 | 15,804 → 15,804 |
| 0–500 ms, Strong | 53,592 | 205 → 205 | 16,341 → 16,341 |
| 500–1000 ms, Standard | 52,668 | 152 → 152 | 6,438 → 6,438 |
| 500–1000 ms, Strong | 52,668 | 127 → 127 | 6,510 → 6,510 |

See the [paired windows](real/windows.csv), [all legacy frame changes](real/all-changed-frames.csv) and [alignment and handoff comparisons](real/changes.csv).

The two-rate recording replay used 11 [disjoint groups](real/measurement-slices.json) from the same driver. The first group contains the complete leading batches of a longer run. Each group includes both rates, paths and modes. The merge checked all original clip IDs, trial keys, frame clocks and sample indices before comparison.

The 5,256 two-rate trials, all 370,120 frame positions, 384 alignment trials, 64 handoffs and 4,288 handoff frames matched exactly. See [stream comparisons](real/exact.json).

## Retained controls and timing

The [guard summary](guard-summary.json) covers 259 daily requirements, 56 diagnostic cases, 36 upper-register transitions, 24 range and configuration checks and eight live reference changes. [POLY parity](poly/summary.json) compares 232 compatibility rows. The [Gemini records](host/suites/results.json) distinguish 249 functional checks and one host timing budget. The [19 disabled checks](skipped-checks.csv) require 11 historical recordings and two optional harp recordings unavailable for this release. Both builds use the same fixture settings. Host timing depends on concurrent work and does not measure battery use or Android scheduling.

The candidate passed 259 daily requirements and 250 active Gemini checks. The remaining 56 daily cases were diagnostic. See the [changed fields](guard-changes.csv) and the [legacy motion streams](dynamics/exact.json). The original motion suite has distinct inputs from the field and tuning tests.

| Paired checks | Rows | Rows with changes |
| --- | ---: | ---: |
| host/trials | 315 | 0 |
| host/frames | 6439 | 0 |
| host/limits | 24 | 0 |
| host/transitions | 36 | 0 |
| live-reference | 8 | 0 |
| dynamics/trials | 288 | 0 |
| dynamics/phase | 108 | 0 |
| dynamics/gaps | 22 | 0 |
| dynamics/recorded | 56 | 0 |
| edges | 1432 | 0 |
| overtones | 128 | 0 |
| strikes | 108 | 0 |

Boundary comparisons exclude host elapsed time. The strike count compares tracked status strings. POLY compatibility checked 232 rows and passed.

Every measured direct and transformed frame matched, so no changed input required an individual replay.

The Gemini host check measured idle=1.01%, bassMid(0% wake)=10.25%, mixed=11.13%, continuousTreble(100% wake)=12.29%. The occupancy thresholds were 2.50%, 12.50%, 13.50% and 15.50% respectively. This is elapsed time divided by simulated audio duration and includes host scheduling delays.

The first full run exceeded the bass and midrange time limit during concurrent workloads. Both runs used the same core archive and passed every functional check. The original result is retained below.

- [First concurrent pass](host/initial-concurrent/suites/results.json) measured idle=1.17%, bassMid(0% wake)=13.44%, mixed=11.48%, continuousTreble(100% wake)=13.05%.

The earlier synthetic and recorded tuning frame streams matched exactly. The release-specific tuning and strobe checks are reported separately.

## Build and data checks

The [reference cross-check](v013-crosscheck.json) matches the archived v0.0.13 outputs on 48 direct and 128 transformed trials, including every frame. The [integrity report](range/integrity.json) verifies all 3,247 recording hashes and the 18,018 paired range trials across 378,268 frame positions, including 1,020 synthetic controls. See [binary hashes](binary-digests.json), [stage statuses](stage-status.csv), [uncached rechecks](changed-input-replay.json) and [archive index](replay-files.json).
