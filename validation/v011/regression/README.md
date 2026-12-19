# v0.0.11 MONO regression against v0.0.10

[Reproduction and definitions](../../../tests/release11/regression/README.md) · [Direct trials](native-summary.csv) · [Transformed input](probes-summary.csv) · [Onset and partials](onset-and-partials.csv) · [Cases for review](review-changes.csv)

The host comparison pairs each trial and analysis frame against the saved v0.0.10 output. The [reference check](v010-crosscheck.json) replayed 48 direct and 128 transformed trials, matching every archived frame and trial field. The measurements exclude Android capture, UI hold and polling delays. The latest field recordings have separate evaluation windows and a different reference standard.

## Screened instrument recordings

Each suppression profile covers 3,191 direct recordings after 56 previously documented label exclusions. A stable trial needs three consecutive correct frames within the first 500 ms. A correct frame is less than 50 cents from its input target. Missing frame counts include time spent waiting for the first voiced output. Each mode has 67,011 opportunities. The groups overlap.

| Measure | Standard 010 → 011 | Strong 010 → 011 |
| --- | ---: | ---: |
| Stable acquisition | 3,011 → 3,011 | 2,918 → 2,918 |
| Stable without wrong frames | 2,684 → 2,684 | 2,657 → 2,657 |
| No output at all | 81 → 81 | 151 → 151 |
| Output but no correct frame | 68 → 68 | 82 → 82 |
| At least one wrong frame | 405 → 405 | 350 → 350 |
| At least one octave error | 144 → 144 | 115 → 115 |
| Same wrong target for at least three frames | 192 → 192 | 152 → 152 |
| Wrong frames | 1,847 → 1,845 | 1,460 → 1,458 |
| Missing frames | 18,215 → 18,215 | 20,391 → 20,391 |
| Correct frames | 46,949 → 46,951 | 45,160 → 45,162 |
| Median first hit, ms | 119.667 → 119.667 | 119.667 → 119.667 |
| 95th percentile first hit, ms | 215.0 → 215.0 | 238.833 → 238.833 |

On the sustained VSCO2 D3 clarinet, both profiles replaced two fifth-partial estimates near 737 Hz with 147.16 Hz at 453 and 477 ms. Five earlier errors remain. These [four corrections](native-changed-frames.csv) were the only numeric changes across all 136,274 direct frames, including excluded recordings. No previously correct frame turned into a wrong or unavailable reading. No wrong frame turned into a blank.

The following counts use a 50-cent tolerance around the indicated multiple or reciprocal of the nominal input.

| Wrong pitch relative to the input | Standard 010 → 011 | Strong 010 → 011 |
| --- | ---: | ---: |
| ×3 | 278 → 278 | 222 → 222 |
| ×4 | 26 → 26 | 19 → 19 |
| ×5 | 81 → 79 | 63 → 61 |
| ×9 | 1 → 1 | 2 → 2 |
| 1/3 | 32 → 32 | 26 → 26 |
| 1/4 | 3 → 3 | 4 → 4 |
| 1/5 | 15 → 15 | 16 → 16 |

## High register

Each row shows stable acquisitions. The listed subsets overlap. The transformed C6–C8 group uses the original note label.

| Set | Standard 010 → 011 | Strong 010 → 011 |
| --- | ---: | ---: |
| C6–C8 (500) | 456 → 456 | 447 → 447 |
| Piano C6–C8 (185) | 161 → 161 | 161 → 161 |
| F7–C8 (81) | 59 → 59 | 58 → 58 |
| G♯6 (13) | 10 → 10 | 10 → 10 |
| G♯7 (9) | 8 → 8 | 8 → 8 |
| Transformed C6–C8 (986) | 902 → 902 | 889 → 889 |

All frame fields match for the direct and transformed high-register subsets. Both profiles retain 193 wrong frames among 10,500 direct high-register opportunities. The unavailable counts are 2,720 in Standard and 3,005 in Strong. The 384 earlier G♯ alignment trials, 64 handoff trials and 4,288 handoff frames also match exactly. The Gemini C7–C8 knock control acquired 96 of 96 attacks per profile with zero false tracked pitches.

## Transformations and controls

The transformation panel has 5,252 trials and 110,287 frame opportunities per profile. It includes alternative reference frequencies, pitch shifts, different sample rates, manual targets and overlap conditions. On an overlap trial, a wrong frame means the target was missed while another pitch may still be audible.

| Measure | Standard 010 → 011 | Strong 010 → 011 |
| --- | ---: | ---: |
| Stable acquisition | 4,687 → 4,687 | 4,421 → 4,421 |
| Stable without wrong frames | 4,149 → 4,150 | 3,920 → 3,921 |
| No output at all | 248 → 248 | 568 → 568 |
| Output but no correct frame | 243 → 243 | 188 → 188 |
| At least one wrong frame | 784 → 783 | 691 → 690 |
| At least one octave error | 320 → 320 | 313 → 313 |
| Same wrong target for at least three frames | 559 → 559 | 452 → 452 |
| Wrong frames | 5,474 → 5,470 | 4,121 → 4,119 |
| Missing frames | 31,189 → 31,189 | 37,107 → 37,107 |
| Correct frames | 73,624 → 73,628 | 69,059 → 69,061 |
| Median first hit, ms | 119.667 → 119.667 | 119.667 → 119.667 |
| 95th percentile first hit, ms | 238.833 → 238.833 | 238.833 → 238.833 |

The [six changed frames](probes-changed-frames.csv) all came from a single C4 trumpet recording. Fifth-partial errors became correct estimates under four renderings. For A4 at 392 Hz and a −100-cent offset at A4 440 Hz the correction occurred in both modes. At 44.1 kHz with A4 at 390 or 440 Hz it occurred only in Standard. These are correlated conditions. No other wrong-to-blank, blank-to-wrong or correct-to-wrong changes occurred. The first hit and third consecutive correct reading came one hop sooner on three Standard and one Strong trial. No paired stable case took longer.

All 1,020 synthetic controls acquired under automatic or matched manual targeting. All 21,420 analysis frames were identical, including exact frequencies. The 1,432 boundary cases match except for elapsed CPU measurements.

## Earlier recording collection

The original 657 clips were replayed at 44.1 and 48 kHz, with direct and attenuated microphone input and both suppression profiles. The [window comparison](real/windows.csv) uses 638 screened recordings for the first 500 ms and 627 for the 500–1,000 ms window. This collection partly overlaps the direct inputs above.

| Window and mode | Frames | Wrong 010 → 011 | Missing 010 → 011 |
| --- | ---: | ---: | ---: |
| 0–500 ms, Standard | 53,592 | 272 → 272 | 15,805 → 15,804 |
| 0–500 ms, Strong | 53,592 | 213 → 213 | 16,342 → 16,341 |
| 500–1000 ms, Standard | 52,668 | 152 → 152 | 6,438 → 6,438 |
| 500–1000 ms, Strong | 52,668 | 127 → 127 | 6,510 → 6,510 |

Only two of 370,120 earlier recording frames changed. In the FreePats Kawai C3 recording at 44.1 kHz direct, both profiles now report 130.14 Hz at 166.667 ms. Both versions already acquired the note. This [additional reading](real/changed-frames.csv) completed the first stable sequence one hop earlier in Standard. The first hit time and later window remain unchanged.

## Compatibility and response

The [guard summary](guard-summary.json) records 259 passed daily checks, 56 diagnostic cases, 36 high transitions, 24 configuration checks and eight live reference changes. The 20 Gemini suites passed all 250 active checks. The 19 optional private checks were skipped. The [POLY comparison](poly/summary.json) matched all 232 existing rows. This confirms compatibility for these inputs.

All 288 prior motion trials and [their frame streams](dynamics/exact.json), 108 phase summaries, 22 gap checks and 56 recorded-turn comparisons match exactly. This includes the existing fine-adjustment and beating controls. In the 128 overtone cases, both versions detect all 32 independent upper attacks without an upper reading on the 96 controls. Both acquire 30 of 36 short synthetic high strikes. All 36 clicks remain silent. Neither version acquired the lower target on any of the 36 dominant ninth-partial cases. That control remains a known weakness.

## Reproducibility

For every direct or transformed input with a changed trial or numeric frame, the [uncached replay](changed-input-replay.json) rendered the recording again from its original waveform. Every field matched the corresponding v0.0.10 or v0.0.11 result for all 20 trials and 420 frames. The [file index](replay-files.json) records the uncompressed content hashes.

The [binary digests](binary-digests.json) identify both native builds. The [range integrity report](range/integrity.json) checks the 3,247 recording hashes, paired input plans, 18,018 trials and 378,268 frame positions. See the [stage statuses](stage-status.csv). The storage format shares payloads with v0.0.9, while the comparison uses v0.0.10 as the reference throughout.
