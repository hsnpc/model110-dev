# v0.0.12 MONO regression against v0.0.11

[Reproduction and definitions](../../../tests/release12/regression/README.md) · [Direct recordings](native-summary.csv) · [Transformed recordings](probes-summary.csv) · [Families](families.csv) · [Timing and partials](onset-and-partials.csv) · [Review list](review-changes.csv)

The native replay pairs matching cases, modes and frame times. A stable acquisition requires three consecutive readings within 50 cents of the guide in the first 500 ms. Clean acquisition requires zero incorrect frames as well. Missing frames include the initial wait. These estimates exclude phone capture, JNI polling and UI hold. The field recordings use separate guides and scoring windows.

All 6,494 direct trial rows and 136,274 direct frame rows match exactly, including the reported frequencies and chosen targets. Both suppression settings retained every previous stable and clean acquisition. This covers the eight instrument families in the screened comparison. The three prototype risks in the [quick replay](../../../tests/release12/regression/preview.py) included a D3 viola losing its stable acquisition, an E6 kalimba switching to a lower line during decay and a G2 cello sustaining an octave error. The release reproduces the reference traces for all three recordings. The original errors on the bowed notes remain.

## Direct instruments

| 3,191 screened recordings per mode | Standard 011 → 012 | Strong 011 → 012 |
| --- | ---: | ---: |
| Stable acquisition | 3,011 → 3,011 | 2,918 → 2,918 |
| Clean acquisition | 2,684 → 2,684 | 2,657 → 2,657 |
| No output | 81 → 81 | 151 → 151 |
| Voiced without a correct frame | 68 → 68 | 82 → 82 |
| At least one incorrect frame | 405 → 405 | 350 → 350 |
| At least one octave error | 144 → 144 | 115 → 115 |
| Three consecutive wrong frames on one target | 192 → 192 | 152 → 152 |
| Three consecutive frames in one octave error band | 86 → 86 | 69 → 69 |
| Wrong frames | 1,845 → 1,845 | 1,458 → 1,458 |
| Missing frames | 18,215 → 18,215 | 20,391 → 20,391 |
| Correct frames | 46,951 → 46,951 | 45,162 → 45,162 |
| First correct reading, median ms | 119.667 → 119.667 | 119.667 → 119.667 |
| First correct reading, 95th percentile ms | 215.0 → 215.0 | 238.833 → 238.833 |

The original 3,247 recordings include 56 previously flagged guide exclusions. The screened panel has 67,011 frame opportunities per mode. [Direct changes](native-changed-frames.csv) include all 3,247 recordings.

## Transformed inputs

| 5,252 renderings per mode | Standard 011 → 012 | Strong 011 → 012 |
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

The [transformed comparison](range/probes/comparison.json) is exact across 10,504 trial rows and 220,574 frame rows. This includes 128 tail mixtures in both modes. None of the eight instrument families lost a stable acquisition or acquired later, including the 986 nominal C6–C8 renderings. These combinations serve as regression controls. The separate attack study measures new note handoffs.

## High register

| Stable acquisitions per mode | Standard 011 → 012 | Strong 011 → 012 |
| --- | ---: | ---: |
| C6-C8 (500) | 456 → 456 | 447 → 447 |
| piano C6-C8 (185) | 161 → 161 | 161 → 161 |
| F7-C8 (81) | 59 → 59 | 58 → 58 |
| G#6 (13) | 10 → 10 | 10 → 10 |
| G#7 (9) | 8 → 8 | 8 → 8 |
| C6-C8 nominal (986) | 902 → 902 | 889 → 889 |

The last row uses the source label before rendering. Piano, F7–C8 and G♯ subsets overlap the screened C6–C8 panel.

## Earlier 657-clip panel

The original recordings were replayed at 44.1 and 48 kHz, each in direct and attenuated MIC conditions. The early window covers 638 screened clips and the later window 627 clips. This collection overlaps the direct instruments.

| Window and mode | Frames | Wrong 011 → 012 | Missing 011 → 012 |
| --- | ---: | ---: | ---: |
| 0–500 ms, Standard | 53,592 | 272 → 272 | 15,804 → 15,804 |
| 0–500 ms, Strong | 53,592 | 213 → 213 | 16,341 → 16,341 |
| 500–1000 ms, Standard | 52,668 | 152 → 152 | 6,438 → 6,438 |
| 500–1000 ms, Strong | 52,668 | 127 → 127 | 6,510 → 6,510 |

See the [paired windows](real/windows.csv), [all legacy frame changes](real/all-changed-frames.csv) and [alignment and handoff comparisons](real/changes.csv).

All 5,256 legacy trial rows and 370,120 analysis frames match. The 384 G♯ alignment trials and 64 G♯ handoff trials also match, including all 4,288 handoff frames.

## Retained controls and timing

The [guard summary](guard-summary.json) covers 259 daily requirements, 56 diagnostic cases, 36 upper-register transitions, 24 range and configuration checks and eight live reference changes. [POLY parity](poly/summary.json) compares 232 compatibility rows. The [Gemini records](host/suites/results.json) distinguish 249 functional checks and one host timing budget. The [19 disabled checks](skipped-checks.csv) require 11 historical recordings and two optional harp recordings unavailable for this release. Both builds use the same fixture settings. Host timing depends on concurrent work and does not measure battery use or Android scheduling.

All 259 required daily trials, 36 treble transitions, 24 configuration checks and eight live reference trials passed. The 56 daily diagnostic cases had identical outputs. All 20 Gemini suites passed 250 active checks, including the timing budget. The portable JNI check passed and all 232 POLY rows matched.

The 1,432 boundary trials match when elapsed host time is excluded. The 1,020 matched manual or automatic synthetic controls and 21,420 frames match exactly. Both builds acquire 32 of 32 genuine upper attacks with no false upper report in 96 controls. On the short treble tests, both acquire 30 of 36 strikes and leave 36 clicks silent. Neither build acquires the lower guide on the 36 dominant ninth-partial trials.

The 288 established motion trials, 108 phase summaries, 22 gap checks and 56 recorded turns match exactly. The [motion frame streams](dynamics/exact.json) match as well. These are the earlier guard tests, with distinct input sets from the release-specific motion and field evaluations. The [review list](review-changes.csv) is empty.

## Build and data checks

The [reference cross-check](v011-crosscheck.json) matches the archived v0.0.11 outputs on 48 direct and 128 transformed trials, including every frame. The [integrity report](range/integrity.json) verifies all 3,247 recording hashes and the 18,018 paired range trials across 378,268 frame positions, including 1,020 synthetic controls. No changed direct or transformed recording required a second uncached replay. See [binary hashes](binary-digests.json), [stage statuses](stage-status.csv), [uncached rechecks](changed-input-replay.json) and [archive index](replay-files.json).
