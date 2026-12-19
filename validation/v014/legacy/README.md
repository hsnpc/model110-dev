# Legacy field recordings and controls · v0.0.14

[Reproduce the checks](../../../tests/release14/legacy/README.md) · [All field runs](tables/streams.csv) · [Register audit](tables/register.csv) · [Changed strike outcomes](tables/changes.csv)

v0.0.13 → v0.0.14. Single values in the tables denote unchanged counts. Standard uses −66 dB and Strong uses the historical Basic MIC setting of −68 dB. Each alignment reuses the same performance. Full starts, crops and gain variants measure sensitivity to context.

## Earlier performances

| Measure | Standard | Strong |
|---|---:|---:|
| 2602 kalimba strict hits of 1,692 | 1,559 | 1,537 |
| 2602 fast changes of 603 | 525 | 506 |
| 2602 strict blank hops of 28,172 | 1,258 | 1,087 |
| 2599 kalimba strict hits of 1,314 | 1,245 | 1,240 |
| 2599 fast changes of 441 | 385 | 376 |
| 2599 bright suspect hops of 615 | 33 | 36 |
| 2594 piano strict hits of 1,908 | 984 | 1,096 |
| 2594 with grace of 1,908 | 1,520 | 1,567 |
| 2594 chromatic C6–C8 with grace of 450 | 331 | 358 |
| Louder C8 repetitions of 36 | 34 | 34 |
| Weaker C8 repetitions of 27 | 16 | 0 |
| 2603 chromaharp midpoint crossings of 306 | 300 | 304 |
| 2603 crossings from 0 to under 500 ms | 289 | 286 |
| 2603 returns across midpoint | 2 | 2 |
| 2592/2593 primary chromaharp suspect hops of 1,908 | 8 | 118 → 117 |
| 2592/2593 primary guide hops | 1,734 | 1,770 → 1,771 |

[2602 timing](tables/field_attacks.csv) · [2603 turns](tables/field_tuning.csv) · [Crops](tables/field_windows.csv) · [Gain stress](tables/stress_windows.csv) · [2599](tables/kalimba_full_summary.csv) · [Piano](tables/piano.csv) · [Earlier chromaharps](tables/harp.csv)

The 480 replay pairs contain 802,854 analysis hops. Complete six-column native CSVs matched in 449 streams. Pitch values changed in 31 streams on 4,836 hops. Of those, 78 gained a voiced output and 0 became blank. Where both builds produced a pitch, 107 pairs differed by more than five cents and 90 by more than fifty cents. An output difference alone does not identify a wrong note.

## Register audit

The nine primary starts of the two kalimba performances and the piano yielded 9,828 attack windows. Strict hits, sustained octave flags and sustained divisor flags matched trial by trial across both modes. The sustained flags identify three-hop frequency patterns after allowing for the three prior notes. A matching attack can also contain a later error.

| Sustained flags | Standard | Strong |
|---|---:|---:|
| 2602 octaves | 6 | 9 |
| 2602 third or fourth divisors | 8 | 5 |
| 2599 octaves | 0 | 0 |
| 2599 third or fourth divisors | 4 | 0 |
| 2594 octaves | 20 | 13 |
| 2594 third or fourth divisors | 12 | 12 |

## Separate controls

[Independent attacks](controls/tables/main/groups.csv) · [Additional recordings](controls/tables/extra/groups.csv) · [Bass and upper attacks](controls/tables/summary.csv) · [Octave conflicts](controls/tables/octave.csv)

| Correct outcomes | Standard | Strong |
|---|---:|---:|
| Recorded changes of 128 | 110 → 109 | 108 → 107 |
| Synthetic changes of 104 | 74 | 73 |
| Retention of 88 | 85 | 85 |
| Supplementary changes of 28 | 22 | 22 |

### Delayed flute octave

[Octave timings](controls/tables/octave_timing.csv) · [Changed trials](controls/tables/main/review.csv)

The same flute mixture, d044, accounted for both lost hits among the 696 main and supplementary trials. This case combines two separate recorded flute samples, measured at 515.50 and 1,045.03 Hz, with the higher note entering 530 ms after the lower one. Both modes remained on the previous pitch for 20 of the 21 hops inside the 500 ms window. The remaining hop matched the new note. No hop was blank or at an unrelated pitch.

| Mode | First guide reading in ms | Third consecutive reading in ms | Extra delay in ms |
|---|---:|---:|---:|
| Standard | 342.744 → 485.601 | 390.363 → 533.220 | 142.857 |
| Strong | 295.125 → 485.601 | 342.744 → 533.220 | 190.476 |

The 533 ms confirmations are visible in the rest of the capture. Both remain misses under the original 500 ms rule. Across all 232 main change trials per mode, completions by 250 ms stayed at 156 in Standard and 153 in Strong. The six published native columns were identical for the other 694 trials, including all 56 supplementary trials.

### Bass and upper notes

Of the 332 paired tests, six MIC trials changed, all staggered 2f and 3f arrivals. The same three inputs improved in both modes. Standard acquired the new line 47.6 to 71.5 ms earlier and stayed at 10 hits out of 16. Strong recovered three missed notes, improving from 2 to 5 out of 16. The 88 pickup trials were unchanged.

Weak bass fundamentals were detected in all 16 MIC cases per mode. Missing roots with only orders 4, 5 and 6 still scored 0 of 16 in each mode. The true upper pluck over a ringing string scored 0 of 14, compared with 6 of 14 after the old string was damped. The separate set of 96 octave tests had identical pitch classes throughout. Each of the 24 genuine upper attacks and 24 restrikes behaved correctly. All 24 second-harmonic surges and all 24 modulated partials still produced a sustained octave error.

## Field details

At the E4 attack at 101.587 s in 2602 the first strict acquisition advanced by one analysis hop (23.8 ms) at offsets 768 and 2,048 in Standard and 768 in Strong. The three starts already met their deadlines. Across all 90 complete and cropped 2602 runs, the only changes above 50 cents were those three readings.

An earlier experiment kept refreshing the candidate for the previous note whenever the pair of ringing tones persisted. The 2602 C4 held through a long decay, and at offset 1,792 a later C5 was reported one octave low. Bounding protection to 24 voiced hops restored the original six-column native output across that whole Standard replay. Only the final build contributes to the release totals.

All 18 piano replays retained identical native CSV data across 77,440 analysis hops. The weak C8 repetitions remain a limitation, especially in Strong mode.

In 2599, the Standard C6 at 14.386 s was one hop earlier at offset 2,048. In Strong, B4 at 71.317 s advanced one hop at offsets 0, 768, 1,024 and 2,048. The next G4 at 71.656 s slipped one hop on offset 0, remaining within its strict window.

Before the final revision, a candidate with broad protection for high partial orders lost Standard B4 at 87.677 s and introduced a three-hop divisor flag at offset 0. Separate testing of a broader bright-mode cap also showed a missed Strong E4 at 67.022 s at offset 1,792. Restricting the pair test to orders 2–4 and requiring the simultaneous upper mode to remain at least as loud as the root for the repeated score cap restored both attacks.

For the 2603 chromaharp, full-run midpoint timings were unchanged. The medians stayed at 199.9 ms and 201.8 ms, with 90th percentiles of 385.8 ms and 417.9 ms in Standard and Strong. Both profiles retained two reversals. The midpoint test is insensitive to very small pitch deviations or harmonic-band disagreement.

The Strong gain stress on the 2602 K28 crop recovered G5 and B5 at the 1,536-sample offset under both −24 and −18 dB. At each gain, successful strict attacks rose from 18 to 20 of 20. The narrower K28 inspection window had 34 → 13 blanks, 153 → 172 guide hops and 22 → 24 previous-note hops out of 210. These four score gains came from two strikes on the same performance.

In the earlier 2593 turn, Strong at offset 1,536 switched from 948.74 to 235.61 Hz at 102.158 s, recovering one guide reading. The first confirmed match was unchanged.

The 2592 third-harmonic decay is a separate retrospective check from 136.20 to 138.90 s. Within this window, readings around 1,140 Hz switched to about 380 Hz on 18 Standard and 52 Strong hops. Suspect hops fell from 163 to 145 and from 115 to 63 respectively, out of 1,020 in each mode. Starts with a sustained suspect run fell from 4 to 2 and from 7 to 3. Five later changes near 139.35 s are outside the window and receive no credit.
