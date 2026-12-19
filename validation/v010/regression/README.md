# v0.0.10 regression replay against v0.0.9

The final host archive is `fb6dc97d6afe921d8d8b228ca0ff9dcad3375ab5362063545793e31eafb45034`. The baseline is `be22b083bbc3a8fd66cf22ad3b295e24cb6afc7e76f033176351d5df83ef6484`. [A new baseline check](v009-crosscheck.json) reproduced every measured frame and trial field on 48 direct and 128 transformed mode trials. We froze the published inputs, labels and scoring before testing the new core. All results below use the final core. The checks run before Android microphone capture, polling or display. They cannot establish end-to-end Android latency.

[Reproduction and data restoration](../../../tests/release10/regression/README.md) · [Direct summary](native-summary.csv) · [Changed direct frames](native-changed-frames.csv) · [Guard checks](guard-summary.json)

## Screened recordings

Each mode has 3,191 screened direct recordings after the existing 56 exclusions. A stable acquisition requires three consecutive correct outputs within the 500 ms window and an absolute error below 50 cents from the nominal input. Counts overlap. A recording that acquires correctly after one earlier wrong frame contributes to both measures.

| Measure | Standard 009 → 010 | Strong 009 → 010 |
| --- | ---: | ---: |
| Stable acquisition | 3,010 → 3,011 | 2,917 → 2,918 |
| Clean acquisition without any wrong frame | 2,685 → 2,684 | 2,658 → 2,657 |
| No output for entire trial | 81 → 81 | 151 → 151 |
| Wrong-only trial | 69 → 68 | 83 → 82 |
| Any octave error | 144 → 144 | 115 → 115 |
| Any incorrect pitch | 404 → 405 | 349 → 350 |
| Wrong target for three or more consecutive frames | 194 → 192 | 154 → 152 |
| Wrong frames of 67,011 | 1,852 → 1,847 | 1,463 → 1,460 |
| Missing frames of 67,011 | 18,243 → 18,215 | 20,415 → 20,391 |
| Frames near 3× nominal | 284 → 278 | 226 → 222 |
| Frames near ⅓× nominal | 32 → 32 | 26 → 26 |

Neither mode lost a previous stable acquisition or turned a correct direct frame into a wrong or missing one. No wrong direct frame became missing. The number of trial keys with a changed status sequence was 17 in Standard and 14 in Strong. All 6,494 raw trial keys, including excluded labels, were paired on the same inputs and frame times.

The Iowa bass flute F♯4 now acquires in both modes. The earlier two incorrect octave frames remain, followed by nine new correct outputs beginning at 191.167 ms. The oboe F4, violin ensemble F♯4, renaissance organ E4 and tenor recorder E4 provide examples of an early upper partial replaced by a plausible root. The [illustrative windows](illustrative-frames.csv) include the measured spectra and the negative case below.

**A new short error remains.** The VSCO2 G4 sustained trumpet starts with rising pitch. At 72 ms each mode adds a previously absent 378.074 Hz estimate, outside the fixed 50-cent criterion and assigned to F♯4. A centered 50 ms spectral window estimates the first peak near 377.4 Hz at 24.333 ms and 386.9 Hz at 72 ms. Both engines report 389.27 Hz by 143.5 ms. The early reading is consistent with lag on a rising attack. It counts as a new wrong frame and a lost clean trial in each mode. We kept the original labels and threshold.

## High register

All direct C6–C8 status sequences match. Each row counts stable acquisitions. Subsets overlap and must not be added. The piano subset includes Piano, KawaiUpright and FeltUpright. See the [case changes](native-changes.csv) and [raw frame changes](native-changed-frames.csv).

| Subset | Standard 009 → 010 | Strong 009 → 010 |
| --- | ---: | ---: |
| C6–C8 across instruments | 456 → 456 of 500 | 447 → 447 of 500 |
| Piano C6–C8 | 161 → 161 of 185 | 161 → 161 of 185 |
| C6–C♯6 | 79 → 79 of 81 | 77 → 77 of 81 |
| G♯6 | 10 → 10 of 13 | 10 → 10 of 13 |
| G♯7 | 8 → 8 of 9 | 8 → 8 of 9 |
| F7–C8 | 59 → 59 of 81 | 58 → 58 of 81 |

The 128 harmonic-growth cases retain 32/32 successful upper transitions with no false upper in the 96 same-note controls. Of 36 short synthetic strikes 30 acquire in both versions, while all 36 clicks stay silent. The separate loud ninth-partial cases still yield zero acquisitions out of 36. These remain weaknesses in the existing suite.

## Native safeguards and previous motion diagnostics

All 259 guarded daily assertions, 36 transitions, 24 range and configuration checks and eight live reference changes pass. The 56 pre-existing diagnostic trials remain observations. The 232 POLY rows are identical to the baseline, including the public-frame compatibility tests. The 1,432 boundary trials match in every field except wall-clock CPU timing. The 288 dynamic trial records, full dynamic frame payload, 108 phase summaries, 22 gap checks and 56 recorded-turn comparisons are unchanged. The separate, larger [motion suite](../motion/) evaluates tuning turns and sustained beating more broadly.

The 384 alignment and 64 G♯ handoff records are unchanged, including 4,288 handoff frames. These compare to previously measured failure and success cases. Equality does not imply that every input was acquired.

All 20 Gemini suites passed all 250 executed checks, including the host CPU budget check. The run skipped 19 optional private fixtures. The C7–C8 impact sweep inside the Gemini piano repeat suite retained 96/96 in each mode with no wrong tracked frame. This is one assertion in the existing suite. Host runtime varies with shared workload.

## Transformed and controlled inputs

The 10,504 transformation trials and 220,574 frame records were byte-identical after decompression. The [probe summary](probes-summary.csv) retains 4,687/5,252 Standard and 4,421/5,252 Strong acquisitions. For the 986 transformed conditions per mode whose nominal source label is C6–C8, the results stay at 902/986 Standard and 889/986 Strong. Frequency after transformation can differ from that nominal range. All 1,020 synthetic harmonic controls acquired and the 21,420-frame payload matched exactly, including fixed targets. The [input and row integrity check](range/integrity.json) covers all 18,018 early trials with 378,268 frame opportunities.

## Earlier recording collection

The 657 original recordings were replayed at 44.1 and 48 kHz with direct and simulated microphone input under both suppression profiles. The 5,256 trial rows and 370,120 uncompressed frame rows were byte-identical to v0.0.9. The fixed 627-clip late panel retains the original 5,016 paired trials, 105,336 opportunities at 500–1,000 ms and all correct, wrong, missing and octave counts. This collection partly overlaps the screened direct recordings. See the [exact comparison](real/exact.json) and [late-window counts](real/decay.csv).

All 14 [stages](stage-status.csv) exited successfully. The [replay file index](replay-files.json) lists 104 verified files. Seventeen are read from the v0.0.9 results and two carry changed rows against that same release. The remaining 85 are complete. Reconstructing the direct files yields 31 changed trial rows and 62 changed frame rows. The [storage script](../../../tests/release10/regression/storage.py) verifies each logical payload against its recorded digest.
