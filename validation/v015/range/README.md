# MONO instrument replay, v0.0.14 → v0.0.15

[Procedure](../../../tests/release15/range/README.md) · [Direct recordings](native-summary.csv) · [Transformations](probes-summary.csv) · [Instrument families](families.csv) · [Timing](paired-timing.csv) · [Individual regressions](review-changes.csv)

These comparisons use the v0.0.15 release source, native core `48d8102f…`. Every trial used 44.1 or 48 kHz. This panel does not test low sample rates or Android display latency.

## Overlapping C7–C8 recordings

Each profile has 354 transitions in 60 constructed streams. The 69 underlying recordings also appear in the instrument suite. The arrangements were frozen on v0.0.14 and used again after intermediate builds were revised. They test short transitions with known targets. They cannot estimate error rates in new phone recordings.

An acquisition needs three consecutive readings within 50 cents of the resampled guide before the next strike at 210 ms. Times run from the scheduled onset to the third reading. The median uses only the same transitions acquired on both versions.

| Profile | Acquired | Gained / lost | Common | Earlier / later | Paired median, ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pro Standard | 281 → 289 | 8 / 0 | 281 | 90 / 0 | 135.7 → 119.5 |
| Pro Strong | 262 → 281 | 19 / 0 | 262 | 95 / 0 | 139.4 → 124.0 |
| Basic Strong | 261 → 280 | 19 / 0 | 261 | 94 / 0 | 138.8 → 124.0 |

| Profile | Previous pitch frames | Blank frames | Other voiced frames | Trials with 3+ other frames in a row | New / removed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pro Standard | 1,312 → 1,141 | 163 → 155 | 58 → 50 | 15 → 12 | 0 / 3 |
| Pro Strong | 1,410 → 1,164 | 175 → 171 | 95 → 77 | 20 → 15 | 0 / 5 |
| Basic Strong | 1,419 → 1,173 | 170 → 166 | 90 → 72 | 17 → 13 | 0 / 4 |

Both directions and all three reference settings gained acquisitions in each profile. Piano and harp recordings accounted for all eight new Standard acquisitions. In each Strong profile, 14 gains came from pianos, three from harp and two from bells and glockenspiel. The three profiles share inputs.

The largest change was a faster handoff from the previous pitch. The new build replaced 174 previous-pitch readings with the target in Standard and 246 in each Strong profile. Every previously correct reading remained correct. No new sustained off-target or octave run appeared. The off-target count excludes the previous pitch. It can include notes struck earlier, harmonics or several distinct incorrect pitches.

Three changed Standard frames still missed the target, each at A4 = 440 Hz. A prior pitch replaced a blank on ascending Iowa Piano ff F♯7. Two other voiced readings switched to the prior pitch on descending FeltUpright G♯7 and KawaiUpright F♯7. Neither descending event acquired a stable target on either build. The KawaiUpright switched briefly between the target and the ringing predecessor.

[Frame pairs](neighbors/frame-pairs.csv) · [All groups](neighbors/summary.csv) · [Paired times](neighbors/paired-timing.csv) · [Changed transitions](neighbors/changes.csv) · [Replayed frames](neighbors/flagged-frames.csv)

In the [opposing control](descending/summary.csv), all 108 synthetic high-to-low trials acquired the new lower pitch, including trials with a third harmonic 2.8 times the fundamental. No output latched onto the third harmonic. Both versions had identical status tracks.

## Isolated recordings and transformations

The original instrument benchmark uses a 500 ms window and a nominal target. Clean acquisitions require three matching frames in a row and no incorrect frame. The 3,191 screened recordings exclude 56 previously flagged guides. The 5,252 transformations per mode draw on 409 source clips. Their reference, level, timing, pitch and overlap variants are correlated. Strong here uses the historical −68 dBFS gate. The separate Pro Strong panel uses −66 dBFS with simulated microphone gain.

| Panel and mode | Acquired | Clean | Silent throughout | Any wrong | Any octave |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct Standard | 3,012 → 3,012 | 2,685 → 2,685 | 81 → 81 | 404 → 404 | 144 → 144 |
| Direct Strong | 2,919 → 2,919 | 2,658 → 2,658 | 151 → 151 | 349 → 349 | 115 → 115 |
| Transformed Standard | 4,687 → 4,687 | 4,150 → 4,150 | 248 → 248 | 783 → 783 | 320 → 320 |
| Transformed Strong | 4,421 → 4,421 | 3,921 → 3,921 | 568 → 568 | 690 → 690 | 313 → 313 |
| Synthetic Standard | 510 → 510 | 510 → 510 | 0 → 0 | 0 → 0 | 0 → 0 |
| Synthetic Strong | 510 → 510 | 510 → 510 | 0 → 0 | 0 → 0 | 0 → 0 |

| Subset | Inputs per mode | Standard acquired | Strong acquired |
| --- | ---: | ---: | ---: |
| C6–C8 | 500 | 456 → 456 | 447 → 447 |
| Piano C6–C8 | 185 | 161 → 161 | 161 → 161 |
| G♯6 | 13 | 10 → 10 | 10 → 10 |
| G♯7 | 9 | 8 → 8 | 8 → 8 |
| F7–C8 | 81 | 59 → 59 | 58 → 58 |
| Transformed C6–C8 nominal | 986 | 902 → 902 | 889 → 889 |

| Panel and mode | Wrong frames | Blank frames | Correct frames |
| --- | ---: | ---: | ---: |
| Direct Standard | 1,839 → 1,839 | 18,215 → 18,215 | 46,957 → 46,957 |
| Direct Strong | 1,454 → 1,454 | 20,391 → 20,391 | 45,166 → 45,166 |
| Transformed Standard | 5,470 → 5,470 | 31,189 → 31,189 | 73,628 → 73,628 |
| Transformed Strong | 4,119 → 4,119 | 37,107 → 37,104 | 69,061 → 69,064 |

The 6,494 direct trials and all 136,274 corresponding frame positions matched exactly. Only three of the 220,574 transformed frame positions changed. In Strong trial `tail_330`, a C7 diatonic harmonica at A4 = 463 Hz and +40.335 cents overlapped a G♯7 piano tail. All three changes replaced blanks with correct readings. Time to the third correct reading fell from 124.739 to 53.311 ms. Both versions acquired this note within 500 ms. The stable total therefore stayed the same.

The [synthetic control](controlled-summary.csv) preserved all 1,020 trials and 21,420 frame positions.

See [direct frame changes](native-changed-frames.csv), [transformed frame changes](probes-changed-frames.csv), [the run summary](integer-runs.csv) and [new sustained partials](new-integer-runs.csv). No new sustained integer-band error appeared in these panels. A sustained partial needs three consecutive incorrect frames within 50 cents of the same integer multiple or divisor. The tested orders are 2, 3, 4, 5 and 9.

## Pro Strong with simulated microphone gain

These 948 inputs reuse a subset of the preceding recordings and transformations. The [summary](pro-mic/summary.csv) counts both status-string changes and full-stream hash differences. Only the same harmonica and piano overlap changed. Its three-frame acquisition also accelerated from 124.739 to 53.311 ms. This repeats the earlier observation under another profile.

| Pro Strong subset | Trials | Acquired | Clean | Any octave | Changed tracks |
| --- | ---: | ---: | ---: | ---: | ---: |
| C6–C8 | 500 | 472 → 472 | 446 → 446 | 14 → 14 | 0 |
| Below C6 | 320 | 275 → 275 | 248 → 248 | 18 → 18 | 0 |
| Overlap | 128 | 118 → 118 | 17 → 17 | 25 → 25 | 1 |

## Two rates and longer tails

The earlier panel of 657 recordings includes 638 screened clips for the first 500 ms and 627 for the following 500 ms. Each clip was replayed at 44.1 and 48 kHz, both directly and with simulated MIC gain. The library overlaps the larger instrument panel.

| Window and mode | Frames | Wrong | Missing |
| --- | ---: | ---: | ---: |
| 0–500 ms, Standard | 53,592 | 266 → 266 | 15,804 → 15,804 |
| 0–500 ms, Strong | 53,592 | 205 → 205 | 16,341 → 16,341 |
| 500–1000 ms, Standard | 52,668 | 152 → 152 | 6,438 → 6,438 |
| 500–1000 ms, Strong | 52,668 | 127 → 127 | 6,510 → 6,510 |

All 5,256 trials and 370,120 exported frame positions matched exactly. The alignment and handoff results also matched, including all 4,288 handoff frames. See [all legacy differences](real/all-changed-frames.csv), [the two windows](real/windows.csv), [alignment and handoff](real/changes.csv) and [stream hashes](real/exact.json). The 384 alignment trials vary onset by 0–21 ms. The 64 handoff trials test piano transitions under different overlap levels.

## Other controls and provenance

All 1,432 [boundary cases](edges/summary.csv) yielded the same results after excluding host CPU timing. Each of the 108 [transient tracks](strikes.csv) matched. Both builds acquired 30 of 36 struck tones. None of 36 brief clicks produced a pitch. All 36 intentionally difficult ninth-partial controls still produced an incorrect reading, and none produced three consecutive incorrect readings. This remains a weakness for brief flashes.

The [integrity report](range/integrity.json) checks 3,247 recording hashes and 18,018 paired range trials over 378,268 frame positions. [Reference checks](v014-crosscheck.json) re-rendered 48 direct and 128 transformed trials on v0.0.14 and matched every archived trial and frame field. All changed direct or transformed inputs were [replayed without the cache](changed-input-replay.json) on both builds. [Build identities](binary-digests.json) tie the drivers to their native archives. [POLY parity](poly/summary.json) checks compatibility on 232 fixed rows. It does not measure polyphonic recognition quality.

The [archive index](replay-files.json) stores hashes for full files and records any unchanged or line-based references to v0.0.9. Keep the older validation folders to restore the larger tables.
