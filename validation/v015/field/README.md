# v0.0.15 MONO field comparisons

[Reproduce or verify](../../../tests/release15/field/README.md) · [Paired protection criteria](tables/protections.csv) · [Native trace inventory](streams.csv)

These five earlier recordings were replayed in automatic chromatic MONO MIC, A4 = 440 Hz, at 48 kHz. 67 of 67 field protection checks passed. Each strike and turn appears in nine correlated alignments. The original input gain, room and instrument are specific to these recordings. This test covers native output, without the Android display or hardware audio path.

Numbers show v0.0.14 followed by v0.0.15 where they differ. A single value means the paired totals were equal. Review gained and lost trials separately. The Standard −68 row is an experimental control.

## 2607 kalimba and 2608 chromaharp

| MIC setting | Clear hits / 630 | Gains / losses | All starts / 70 | Prior returns | Blank windows | Paired median / p90, ms |
|---|---:|---:|---:|---:|---:|---:|
| Pro Standard −66 | 607 | 0 / 0 | 62 | 4 | 4 | 118.833 / 157.733 |
| Pro Strong −66 | 607 | 0 / 0 | 62 | 6 | 3 | 119.5 / 163.4 |
| Basic Strong −68 | 607 | 0 / 0 | 62 | 7 | 3 | 119.333 / 163.4 |
| Standard −68 | 608 | 0 / 0 | 63 | 4 | 4 | 118.833 / 157.717 |

[Attacks](tables/attacks.csv) · [Per-strike outcomes](tables/labels.csv) · [Register flags](tables/register.csv)

A clear hit ends with the third consecutive reading within 50 cents of the guide, before the next attack or 500 ms. The 70 reviewed changes exclude uncertain labels and repeated notes. A failure can include a held previous pitch or late reading.

| MIC setting | Timely / 225 | Crossings / 225 | Early | Late | Reversals | Paired p90, ms |
|---|---:|---:|---:|---:|---:|---:|
| Pro Standard −66 | 167 | 207 | 3 | 37 | 6 | 699.233 |
| Pro Strong −66 | 157 | 207 | 6 | 44 | 7 | 737.6 |
| Basic Strong −68 | 161 | 209 | 6 | 42 | 6 | 733.633 |
| Standard −68 | 165 | 206 | 3 | 38 | 6 | 753.833 |

[Tuning](tables/tuning.csv) · [Suspect and guide bands](tables/bands.csv) · [Harmonic consistency](tables/strobe.csv)

A timely turn needs a sustained midpoint crossing from zero to under 500 ms after the acoustic guide. The following H134 check covers 134.23 to 138.75 seconds. Its guide is inferred and the higher line can be a real partial. Counts below are frames, with one frame per 23.83 ms.

| MIC setting | 980–1,030 Hz / 1,706 | Guide 160–171 Hz | Blanks | Longest suspect run | Suspect at H14 | Suspect at H44 |
|---|---:|---:|---:|---:|---:|---:|
| Pro Standard −66 | 93 | 1413 | 149 | 57 | 128 | 51 |
| Pro Strong −66 | 19 | 1681 | 3 | 6 | 0 | 49 |
| Basic Strong −68 | 19 | 1681 | 3 | 6 | 44 | 50 |
| Standard −68 | 139 | 1408 | 108 | 58 | 88 | 52 |

## Earlier performances

| Take | MIC setting | Strict hits | Gained / lost | Sustained octave flags | Sustained divisor flags |
|---|---|---:|---:|---:|---:|
| 2602 | standard | 1559/1692 | 0 / 0 | 6 | 8 |
| 2602 | strong | 1537/1692 | 0 / 0 | 9 | 5 |
| 2599 | standard | 1245/1314 | 0 / 0 | 0 | 4 |
| 2599 | strong | 1240/1314 | 0 / 0 | 0 | 0 |

On the 2603 chromaharp, timely crossings out of 306 were 289 in Standard and 286 in Basic Strong. Earlier recordings use Standard −66 and Basic Strong −68. See [legacy kalimba](tables/legacy_register.csv), [chromaharp turns](tables/legacy_tuning.csv) and [window outcomes](tables/legacy_windows.csv).

## Capture integrity

A local rebuild of v0.0.14 reproduced all 14 [original-start native hashes](control/streams.csv) across the five recordings and their applicable settings. That separate control uses the old engine on both sides. The release driver uses core 48d8102f, including both the renewal ceiling check and the stricter stable lower-line veto. The full comparison pairs each v0.0.15 trial with the archived v0.0.14 output for the exact same audio, offset and settings. Older results store pitch across hops and the six-column CSV hash. The current recordings retain ten native fields including four harmonics.

| Recording | Replays | Hops | Matching native CSVs | Changed rows in retained fields |
|---|---:|---:|---:|---:|
| 2599 | 18 | 73,058 | 18 | 0 |
| 2602 | 18 | 87,560 | 18 | 0 |
| 2603 | 18 | 179,026 | 16 | 63 |
| 2607 | 36 | 89,112 | 36 | 0 |
| 2608 | 36 | 297,216 | 20 | 162 |

## Output changes by size

[Pitch shift counts](review/pitch_shifts.csv) cover 725,972 paired output hops. Of 92 main pitch differences, 54 were below 1 cent, 0 were between 1 and 50 cents inclusive, 38 exceeded 50 cents, 0 became voiced and 0 became blank. These differences include unlabelled parts of the recordings.

**Strict kalimba detections and chromaharp turn results held steady.** All three kalimba recordings reproduced the previous native CSVs at every alignment. Two targeted checks below show why the new treble switch includes a veto for strong lower peaks. Short high readings still occur in both releases.

The [changed pitch readings](review/pitch_changes.csv) on chromaharp 2608 include shifts between about 2.22 and 2.31 kHz around 147.9 seconds, outside the annotated turns. A single control hop in H14 moved from about 3.6 to 2.58 kHz, both outside its suspect and guide bands. On 2603 Standard around 45.02 to 45.17 seconds, two starts moved from about 3.33 kHz to 2.28 kHz for 7 and 4 hops respectively. Neither high frequency has an assigned guide there. No annotated chromaharp turn score changed.

The [additional register check](review/out_of_register.csv) compares all labelled kalimba strikes, including repeats and uncertain guides. High and low are above 1,400 Hz and below 240 Hz respectively. Windows with a run have at least three consecutive readings on that side, within 50 cents of the preceding reading. The strong setting on older takes is Basic Strong. All per-window frame counts and run flags agree across both releases.

| Take | MIC setting | High frames | High runs added / removed | Low frames | Low runs added / removed | Blank frames |
|---|---|---:|---:|---:|---:|---:|
| 2599 | standard | 518 | 0 / 0 | 1 | 0 / 0 | 463 |
| 2599 | strong | 438 | 0 / 0 | 11 | 0 / 0 | 666 |
| 2602 | standard | 501 | 0 / 0 | 320 | 0 / 0 | 1258 |
| 2602 | strong | 350 | 0 / 0 | 348 | 0 / 0 | 1087 |
| 2607 | standard | 508 | 0 / 0 | 121 | 0 / 0 | 489 |
| 2607 | prostrong | 546 | 0 / 0 | 92 | 0 / 0 | 454 |
| 2607 | basic | 559 | 0 / 0 | 92 | 0 / 0 | 460 |
| 2607 | control | 509 | 0 / 0 | 121 | 0 / 0 | 499 |

## Harmonic readouts

This check combines 2607 and 2608. Each comparison requires a tracked partial and a positive main pitch and target. Opposite directions exceed three cents on opposite sides of the target. A large gap exceeds ten cents after division by harmonic order. The all-orders rows count valid pairs across orders 1 to 4. They can count multiple pairs per hop. [Per-order details](tables/strobe.csv) include the longest runs.

| MIC setting | Order | Valid pairs | Opposite directions | Large gaps |
|---|---|---:|---:|---:|
| standard | 1 | 71,204 | 777 | 3,386 |
| standard | 1–4 | 251,390 → 251,389 | 10,838 | 40,561 |
| prostrong | 1 | 71,575 | 703 | 3,390 |
| prostrong | 1–4 | 248,757 | 10,003 | 40,492 |
| basic | 1 | 71,693 | 698 | 3,406 |
| basic | 1–4 | 248,870 | 9,916 | 40,354 |
| control | 1 | 71,127 | 788 | 3,406 |
| control | 1–4 | 251,256 → 251,255 | 10,848 | 40,537 |

## Short extracts and level changes

A separate [138-trial panel](cuts/streams.csv) uses 42 fresh cuts, 42 phase-aligned cuts and 54 gain changes at −18, −9 and +6 dB. All use Standard and Basic at three offsets. All 138 native traces matched the archived v0.0.14 CSVs across 46,712 hops and all ten fields. These repeated extracts overlap the primary performances.

[Clear strikes](cuts/tables/attacks.csv) and [timely turns](cuts/tables/tuning.csv) are pooled below by protocol and mode. H128 has no annotated tuning turn within the cut, so the gain variants use the [suspect bands](cuts/tables/bands.csv) check instead.

| Protocol | Setting | Strict hits / trials | Gains / losses | Timely turns / trials | Suspect H134 frames |
|---|---|---:|---:|---:|---:|
| fresh | standard | 62 / 78 | 0 / 0 | 8 / 9 | 1 |
| fresh | basic | 61 / 78 | 0 / 0 | 4 / 9 | 6 |
| aligned | standard | 64 / 78 | 0 / 0 | 7 / 9 | 3 |
| aligned | basic | 73 / 78 | 0 / 0 | 6 / 9 | 5 |
| trim | standard | 131 / 153 | 0 / 0 | — | 45 |
| trim | basic | 131 / 153 | 0 / 0 | — | 2 |

## Omission of the lower-line veto

An experimental driver removed only the new rejection of a strong, coherent lower line in the 150–880 Hz range when the treble branch considers a rising high component. The guard also checks amplitude, sharpness and signal-to-noise ratio. Kalimba tines can excite a strong upper mode whose frequency is not an integer multiple of the note.

The [matched release captures](review/matched_omission.csv) cover K20 and K37 fresh starts under Standard and Basic Strong at pads 0, 1,024 and 2,048. These cases use the same underlying performances and alignments as the short-panel subset. [Direct omission comparison](review/omission/attacks.csv) compares unmodified v0.0.15 in the release columns with the omission in the omitted columns. The [source capture](no-tine/streams.csv) also records each experimental output digest against v0.0.14.

All 12 ordinary trials matched the v0.0.14 traces. The omission changed five hops in five trials. Across the two regions and both modes, strict hits on clear changes remained 86/102 with no gains or losses. [Matched trajectories](review/omission/register_detail_changed.csv) explain why a simple count of sustained flags could mislead.

* G4 at 38.248 s gained a single approximately 2,506 Hz reading in place of a blank at Standard offsets 1,024 and 2,048 and Basic offset 1,024. The correct G4 then began at the same time in both versions.
* A4 at 23.778 s began with three high readings in both versions at Standard offsets 0 and 1,024. The omission changed one of them from about 2,511 Hz to 2,813 Hz. The continuity rule dropped two high flags even though all six high readings remained.

The veto prevented three short high flashes in these extracts. The probe offers no evidence that it improves the strict hit rate or eliminates all inharmonic errors.

## Stable lower peaks

The second [controlled comparison](review/stable_veto.csv) keeps the veto and sets its lower-to-upper amplitude threshold to 2.0 for every peak. The release uses 1.5 only when the lower peak has SNR at least 10 and coherence at least 0.80. Both drivers are built from the same source with that single switch.

At G4 in kalimba 2607, strike 44 at 23.433 seconds with 1,792 samples of leading silence, the fixed threshold added one high reading in both Strong settings. A two-hop high run near 2,510 Hz grew to three hops, about 48 to 72 ms. The shipping threshold retained the two-hop v0.0.14 result and the same 168.83 ms strict acquisition time. The two settings share one performance and alignment. This offset was selected during development, so the comparison is a targeted regression check.
