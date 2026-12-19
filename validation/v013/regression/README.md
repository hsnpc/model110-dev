# v0.0.13 MONO regression against v0.0.12

[Reproduction and definitions](../../../tests/release13/regression/README.md) · [Direct recordings](native-summary.csv) · [Transformed recordings](probes-summary.csv) · [Families](families.csv) · [Timing and partials](onset-and-partials.csv) · [Review list](review-changes.csv)

The native replay pairs matching cases, modes and frame times. A stable acquisition requires three consecutive readings within 50 cents of the guide in the first 500 ms. Clean acquisition requires zero incorrect frames as well. Missing frames include the initial wait. These estimates exclude phone capture, JNI polling and UI hold. The field recordings use separate guides and scoring windows.

## Direct instruments

| 3,191 screened recordings per mode | Standard 012 → 013 | Strong 012 → 013 |
| --- | ---: | ---: |
| Stable acquisition | 3,011 → 3,012 | 2,918 → 2,919 |
| Clean acquisition | 2,684 → 2,685 | 2,657 → 2,658 |
| No output | 81 → 81 | 151 → 151 |
| Voiced without a correct frame | 68 → 66 | 82 → 81 |
| At least one incorrect frame | 405 → 404 | 350 → 349 |
| At least one octave error | 144 → 144 | 115 → 115 |
| Three consecutive wrong frames on one target | 192 → 191 | 152 → 151 |
| Three consecutive frames in one octave error band | 86 → 86 | 69 → 69 |
| Wrong frames | 1,845 → 1,839 | 1,458 → 1,454 |
| Missing frames | 18,215 → 18,215 | 20,391 → 20,391 |
| Correct frames | 46,951 → 46,957 | 45,162 → 45,166 |
| First correct reading, median ms | 119.667 → 119.667 | 119.667 → 119.667 |
| First correct reading, 95th percentile ms | 215.0 → 235.258 | 238.833 → 238.833 |

The original 3,247 recordings include 56 previously flagged guide exclusions. The screened panel has 67,011 frame opportunities per mode. The [change log](native-changed-frames.csv) covers differences across all 3,247 recordings.

Ten of 136,274 direct frames changed, all from wrong to correct. On the VSCO2 bowed double bass B3, four readings near 81 Hz per profile moved to 242–245 Hz. This was the only newly stable direct recording. It still had 17 blank frames out of 21 per profile. On the Iowa bowed double bass F♯3, two Standard readings near 61 Hz moved to 184 Hz. The correction was too brief to qualify as stable. All other direct frames, including the G2 horn that regressed in an earlier candidate, matched the reference.

The [paired timing](paired-timing.csv) shows zero changes in first-hit time or stable acquisition time across all previously successful direct trials. Standard's first-hit 95th percentile rose from 215.0 to 235.258 ms when comparing each version's own successes. The new set contains 3,044 first hits instead of 3,042. On the same 3,042 trials the 95th percentile stayed at 215.0 ms. The third-hit 95th percentile stayed at 286.5 ms in both modes.

## Transformed inputs

| 5,252 renderings per mode | Standard 012 → 013 | Strong 012 → 013 |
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

Every [transformed trial and frame](range/probes/comparison.json) matched the reference, including all 128 overlap mixtures per mode. On these mixtures, 111 Standard and 115 Strong trials acquired the intended note. The [synthetic controls](range/controlled/comparison.json) also matched on all 1,020 trials and 21,420 frames. All 510 controls per mode were clean acquisitions.

## High register

| Stable acquisitions per mode | Standard 012 → 013 | Strong 012 → 013 |
| --- | ---: | ---: |
| C6-C8 (500) | 456 → 456 | 447 → 447 |
| piano C6-C8 (185) | 161 → 161 | 161 → 161 |
| F7-C8 (81) | 59 → 59 | 58 → 58 |
| G#6 (13) | 10 → 10 | 10 → 10 |
| G#7 (9) | 8 → 8 | 8 → 8 |
| C6-C8 nominal (986) | 902 → 902 | 889 → 889 |

The last row uses the source label before rendering. Piano, F7–C8 and G♯ subsets overlap the screened C6–C8 panel.

## New and removed sustained integer-band deviations

The [run counts](integer-runs.csv) use at least three consecutive wrong frames within 50 cents of a single integer multiple or divisor. Orders 2, 3, 4, 5 and 9 are included. A new run can appear after acquisition. The [case list](new-integer-runs.csv) identifies new streaks, including label-excluded cases in a separate category. The table below excludes those labels. Counts are per affected trial and direction.

| Panel and profile | Trials | New lower | Removed lower | New upper | Removed upper | New on previously clean |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Native standard | 3191 | 0 | 1 | 0 | 0 | 0 |
| Native strong | 3191 | 0 | 1 | 0 | 0 | 0 |
| Probes standard | 5252 | 0 | 0 | 0 | 0 | 0 |
| Probes strong | 5252 | 0 | 0 | 0 | 0 | 0 |
| Controlled standard | 510 | 0 | 0 | 0 | 0 | 0 |
| Controlled strong | 510 | 0 | 0 | 0 | 0 | 0 |

No direct, transformed or synthetic trial acquired a new sustained integer-band error. The number of direct frames near one third of the guide fell from 32 to 26 in Standard and from 26 to 22 in Strong. Octave error counts were unchanged in both modes. The two recordings with improved frames account for all direct changes, so evidence for this correction is limited.

## Earlier 657-clip panel

The original recordings were replayed at 44.1 and 48 kHz, each in direct and simulated MIC conditions with 42 dB attenuation. The early window covers 638 screened clips and the later window 627 clips. This collection overlaps the direct instruments.

| Window and mode | Frames | Wrong 012 → 013 | Missing 012 → 013 |
| --- | ---: | ---: | ---: |
| 0–500 ms, Standard | 53,592 | 272 → 266 | 15,804 → 15,804 |
| 0–500 ms, Strong | 53,592 | 213 → 205 | 16,341 → 16,341 |
| 500–1000 ms, Standard | 52,668 | 152 → 152 | 6,438 → 6,438 |
| 500–1000 ms, Strong | 52,668 | 127 → 127 | 6,510 → 6,510 |

See the [paired windows](real/windows.csv), [all legacy frame changes](real/all-changed-frames.csv) and [alignment and handoff comparisons](real/changes.csv).

One recording accounted for all 14 changes across 370,120 frame positions. At 44.1 kHz, both builds initially read the soft MetaPiano felt upright D♯4 near 103 Hz. The candidate recovered on the third voiced frame at 190.476 ms and reached three correct frames at 238.095 ms. Direct and attenuated MIC input each gained three correct frames in Standard and four in Strong. Both modes retained two initial wrong frames and at least 15 blanks out of 21. At 48 kHz both builds already acquired this note. An [isolated replay](real/isolated-replay.json) of all eight combinations on each build reproduced the original trials and every frame. No other legacy recording or later window changed. The [384 alignment trials, 64 handoffs and 4,288 handoff frames](real/exact.json) matched exactly.

## Retained controls and timing

The [guard summary](guard-summary.json) covers 259 daily requirements, 56 diagnostic cases, 36 upper-register transitions, 24 range and configuration checks and eight live reference changes. [POLY parity](poly/summary.json) compares 232 compatibility rows. The [Gemini records](host/suites/results.json) distinguish 249 functional checks and one host timing budget. The [19 disabled checks](skipped-checks.csv) require 11 historical recordings and two optional harp recordings unavailable for this release. Both builds use the same fixture settings. Host timing depends on concurrent work and does not measure battery use or Android scheduling.

The candidate passed 259 daily requirements and 250 active Gemini checks. The remaining 56 daily cases were diagnostic. See the [changed fields](guard-changes.csv) and the [legacy motion streams](dynamics/exact.json). The current field and tuning studies report their own results separately.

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

The audit re-rendered both changed direct recordings from source audio on both builds in both profiles. All 84 frames per build matched. No transformed recording needed an individual recheck.

The host recorded idle=0.65%, bassMid(0% wake)=8.92%, mixed=8.92%, continuousTreble(100% wake)=9.99%. The respective thresholds are 2.50%, 12.50%, 13.50% and 15.50%. The test divides measured wall time by simulated audio duration. Scheduling delays contribute to this number. The release-specific cost study measures a separate workload.

Both builds produced identical frame streams on the legacy synthetic and recorded tuning tests. At 48 kHz and A4 = 440 Hz, each profile acquired all 120 motion trials and produced zero wrong frames. Standard had 53 blank frames and Strong had 12 out of 13,800 per mode. Peak stationary errors in the beat valley condition stayed at 1.022 cents in Standard and 1.387 cents in Strong.

## Build and data checks

The [reference cross-check](v012-crosscheck.json) matches the archived v0.0.12 outputs on 48 direct and 128 transformed trials, including every frame. The [integrity report](range/integrity.json) verifies all 3,247 recording hashes and the 18,018 paired range trials across 378,268 frame positions, including 1,020 synthetic controls. See [binary hashes](binary-digests.json), [stage statuses](stage-status.csv), [uncached rechecks](changed-input-replay.json) and [archive index](replay-files.json).
