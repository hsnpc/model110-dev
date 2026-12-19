# MONO field results · recordings 2602 and 2603

**v0.0.12 → v0.0.13** · [Open the interactive comparison](index.html) · [Replay protocol](../../../tests/release13/field/README.md) · [All 58 planned checks](primary/targets.csv) · [Per-hop substitutions](primary/substitutions.csv)

Each version contributed 216 primary traces and 188 stress traces, totalling 397,396 engine updates per version. The primary recordings are two performances under Standard. Strong is an offline replay. Alignments vary the same input and are correlated. In before-and-after columns a single value means both versions gave the same result. Delays are rounded to tenths of a millisecond.

All 58 checks on this pair of recordings reached their thresholds. The largest benefits came from sparse attacks over ringing notes and from the tracking of tuning turns that previously stalled. The Strong profile still missed eight out of nine brief B4 changes at 111.727 s. Some previously recognized attacks were lost, especially in Strong. The descending turn at 213 s retained the previous delay.

## Kalimba 2602

| Full streams | Standard | Strong |
|---|---:|---:|
| Strict attacks | 1,457 → 1,559 / 1,692 | 1,465 → 1,537 / 1,692 |
| Higher-confidence strict attacks | 1,439 → 1,536 / 1,638 | 1,446 → 1,515 / 1,638 |
| Distinct changes | 1,206 → 1,292 / 1,404 | 1,206 → 1,267 / 1,404 |
| Rapid changes | 474 → 525 / 603 | 469 → 506 / 603 |
| Repeated pitches | 251 → 267 / 288 | 259 → 270 / 288 |
| Grace matches | 1,477 → 1,567 / 1,692 | 1,483 → 1,552 / 1,692 |
| Grace misses held on an earlier pitch | 88 → 58 / 1,692 | 104 → 79 / 1,692 |
| Returns to the previous pitch | 2 / 1,692 | 2 → 5 / 1,692 |
| Strict gains / losses | 109 / 7 | 86 / 14 |
| Common hits slower / faster by more than a hop | 4 / 53 | 8 / 45 |
| Common hit median, ms | 124.5 → 122.7 | 126.2 → 124.5 |
| Common hit p90, ms | 215.3 → 202.6 | 241.9 → 228.4 |

Within the same 28,172 strict attack hops per profile, each reading belongs to exactly one of six bins. Results below 240 Hz and above 1,400 Hz are outside the range of all annotated notes. This is a proxy for large register errors. It cannot identify every octave error. [Additional windows](primary/register.csv) include full tails and a 100 ms grace after each strike.

| Strict attack hops | Standard | Strong |
|---|---:|---:|
| Matched guide | 19,005 → 20,432 | 18,807 → 20,005 |
| Prior three labels | 6,124 → 5,542 | 6,674 → 6,205 |
| Other in-register | 181 → 119 | 145 → 177 |
| Below 240 Hz | 582 → 320 | 450 → 348 |
| Above 1,400 Hz | 669 → 501 | 567 → 350 |
| Blank | 1,611 → 1,258 | 1,529 → 1,087 |

### Selected attacks

| Strict matches out of nine | Standard | Strong |
|---|---:|---:|
| 27.907 s · E5 | 5 → 9 | 0 → 9 |
| 28.272 s · G5 | 2 → 9 | 1 → 9 |
| 83.407 s · G4 | 2 → 7 | 3 → 9 |
| 83.682 s · E4 | 2 → 8 | 3 → 9 |
| 95.667 s · A5 | 0 → 9 | 0 → 9 |
| 96.617 s · C6 | 8 → 9 | 9 |
| 111.727 s · B4 | 0 → 8 | 0 → 1 |
| 111.962 s · E5 | 9 | 9 |
| 112.222 s · D5 | 9 | 7 → 9 |
| 112.477 s · G5 | 9 | 9 |
| 112.722 s · F5 | 9 | 9 |
| 27.907 s · E5 after 27.42 s cut | 0 → 9 | 0 → 9 |
| 28.272 s · G5 after 27.42 s cut | 0 → 9 | 0 → 9 |

Review [every attack by alignment](primary/strikes.csv), [label totals](primary/labels.csv) and [grouped results](primary/attacks.csv). Repeated losses are labels that lost a previous strict hit at two or more alignments.

- Standard lost two offsets at 17.087 s on E4.
- Strong had five such labels, 92.797 s C5 (5), 17.087 s E4 (2), 84.777 s C4 (2), 84.967 s C4 (2), 93.447 s F4 (2).

The largest loss in Strong was C5 at 92.797 s, moving from 7 to 3 strict matches. Five alignments lost the pitch and one gained it. In each loss, the preceding G5 took 14 or 15 of the 21 strict hops. Two repeated C4 strikes at 84.777 and 84.967 s fell from 2/9 to 0/9 each in Strong. The previous note or another recent pitch was held instead. At 93.447 s F4 lost one Standard alignment to a complete blank and two Strong alignments to brief correct runs. E4 at 17.087 s lost two starts per mode, with two replacement gains in Standard and one in Strong.

## Selected error windows

Each row follows the same relative interval in both releases. Recovery counts appear beside suspect counts so a change into silence is visible. During H34, the moving third-partial guide ends at 35.30 s. Later voiced readings outside the suspect band are unclassified.

| Standard interval | Hops | Affected starts | Suspect | Guide | Blank | Longest suspect run |
|---|---:|---:|---:|---:|---:|---:|
| K28 · full | 378 | 2 → 0 | 8 → 0 | 97 → 310 | 136 → 0 | 4 → 0 |
| K28 · aligned | 378 | 3 → 1 | 79 → 5 | 168 → 270 | 50 → 10 | 19 → 5 |
| K28 · fresh | 378 | 9 → 0 | 347 → 0 | 0 → 312 | 31 → 22 | 42 → 0 |
| K83 · full | 151 | 7 → 5 | 110 → 48 | 24 → 94 | 3 → 0 | 17 → 16 |
| H34 · full | 1,084 | 9 → 8 | 292 → 125 | 261 → 373 | 364 | 82 → 22 |
| H34-guide · full | 623 | 9 → 5 | 132 → 20 | 261 → 373 | 155 | 31 → 4 |
| H34-tail · full | 461 | 8 | 160 → 105 | 0 | 209 | 52 → 22 |
| H155 · full | 1,284 | 0 | 2 | 1,231 | 20 | 1 |
| H155 · aligned | 1,284 | 1 → 0 | 9 → 6 | 1,235 → 1,238 | 6 | 5 → 1 |
| H155 · fresh | 1,284 | 6 → 3 | 268 → 31 | 846 → 1,083 | 149 | 73 → 6 |
| H120 · full | 1,061 | 0 | 0 | 1,019 | 29 | 0 |
| K112 · fresh | 158 | 9 | 39 | 82 → 84 | 6 | 5 |
| K112-tail · full | 744 | 0 | 0 | 517 | 200 | 0 |

| Strong interval | Hops | Affected starts | Suspect | Guide | Blank | Longest suspect run |
|---|---:|---:|---:|---:|---:|---:|
| K28 · full | 378 | 3 → 0 | 51 → 0 | 17 → 238 | 178 → 12 | 21 → 0 |
| K28 · aligned | 378 | 3 → 1 | 102 → 5 | 167 → 269 | 28 → 10 | 20 → 5 |
| K28 · fresh | 378 | 9 → 0 | 295 → 0 | 0 → 311 | 83 → 21 | 42 → 0 |
| K83 · full | 151 | 8 → 0 | 108 → 0 | 28 → 133 | 0 | 17 → 0 |
| H34 · full | 1,084 | 8 | 417 → 207 | 237 → 345 | 350 | 82 → 25 |
| H34-guide · full | 623 | 8 → 5 | 126 → 18 | 237 → 345 | 182 | 31 → 3 |
| H34-tail · full | 461 | 8 | 291 → 189 | 0 | 168 | 51 → 25 |
| H155 · full | 1,284 | 0 | 4 | 1,202 | 39 | 1 |
| H155 · aligned | 1,284 | 0 | 4 | 1,252 | 5 | 1 |
| H155 · fresh | 1,284 | 0 | 4 | 1,241 | 6 | 1 |
| H120 · full | 1,061 | 0 | 0 | 1,025 | 36 | 0 |
| K112 · fresh | 158 | 8 | 55 → 47 | 63 → 73 | 9 | 18 → 14 |
| K112-tail · full | 744 | 0 | 0 | 526 | 191 | 0 |

K28 covers 76–143 Hz near a ringing F4, A4 and C5. K83 covers 2,410–2,560 Hz. H34 covers 975–1,080 Hz and H155 covers 121–137 Hz. H120 covers 54–61 Hz and K112 covers 211–228 Hz. An affected start has a run of at least three suspect readings. [All windows](primary/bands.csv) include additional intervals and [per-alignment counts](primary/windows.csv).

### What replaced the suspect readings

- K28 fresh starts recovered both E5 and G5 at all nine offsets in both profiles. Of the 347 / 295 original low-band hops, 287 / 245 became a guide match, 40 / 39 became a previous note and 20 / 11 became blank. Total blanks still fell. The 22 / 21 final blanks within the E5 and G5 windows include acquisition latency.
- For H155 fresh Standard, all 237 removed low hops became guide matches. The longest run fell from 73 to 6 hops. The full recording had no sustained low lock in either version.
- For H34 full replays, the 167 / 210 removed high hops comprised 112 / 108 good early guide matches and 55 / 102 unclassified late-fade readings. The guide ends before the last part of the decay, so those latter readings cannot count as confirmed recoveries.
- For K83, Standard still produced 48 bright readings. The longest run fell by only one hop. Strong removed all 108 suspect readings, with 92 becoming guide matches and 16 previous notes.

## Chromaharp 2603

| 34 turns × 9 starts | Standard | Strong |
|---|---:|---:|
| Crossed | 285 → 300 | 292 → 304 |
| Within 500 ms | 266 → 289 | 265 → 286 |
| At least 500 ms late | 19 → 11 | 27 → 18 |
| At least 500 ms late with alternate component | 14 → 6 | 23 → 13 |
| Before guide crossing | 0 | 0 |
| Returned across midpoint | 2 | 1 → 2 |
| Median delay, ms | 198.5 → 199.9 | 201.8 → 201.8 |
| p90 delay, ms | 395.1 → 385.8 | 495.3 → 417.9 |
| Worst delay, ms | 1,101.8 → 996.2 | 896.5 → 638.7 |
| Paired median, ms | 198.5 → 194 | 201.8 → 199.8 |
| Paired p90, ms | 395.1 → 384.3 | 495.3 → 414.7 |
| Paired worst, ms | 1,101.8 → 633 | 896.5 → 633 |
| Crossing gains / losses | 15 / 0 | 12 / 0 |

### Selected turns

| Acoustic midpoint | Standard within 500 ms | Strong within 500 ms | Standard median, ms | Strong median, ms |
|---|---:|---:|---:|---:|
| 61.063 s | 7 → 9 | 4 → 9 | 216 | 864.8 → 337.7 |
| 87.513 s | 4 → 9 | 5 → 8 | 521.6 → 321.7 | 239.5 → 250.2 |
| 105.013 s | 5 → 9 | 5 → 9 | 227.8 → 222.5 | 148.5 |
| 166.859 s | 6 → 9 | 6 → 9 | 282 | 329.7 → 305.8 |
| 167.959 s | 1 → 7 | 1 → 6 | 331.3 → 273 | 379 → 273 |
| 173.509 s | 9 | 9 | 374.3 | 390.3 |
| 196.784 s | 1 | 3 | 527.5 | 514.2 |
| 212.909 s | 7 | 2 | 137.8 | 527 |

Each timing result compares the published pitch to the acoustic midpoint. It cannot establish handset latency or physical peg position. [All turns](primary/turns.csv) · [Paired delays](primary/motions.csv) · [Timing summary](primary/tuning.csv)

For the 372 to 378 Hz turn around 168 s, both versions had one common successful alignment per profile. The candidate recovered all eight previously missed crossings in each mode. Two Standard and three Strong crossings still took at least 500 ms. One Strong reading sequence crossed and then briefly returned behind the midpoint. The worst recovered Standard crossing took 996 ms. Compare common-hit percentiles with all-hit percentiles to account for slower newly acquired cases. At 213 s, delays of 500 ms or longer persisted on 2/9 Standard and 7/9 Strong alignments.

## Additional offsets and input levels

| Two extra full alignments | Standard | Strong |
|---|---:|---:|
| Strict attacks | 320 → 342 / 376 | 328 → 343 / 376 |
| Rapid changes | 104 → 114 / 134 | 105 → 110 / 134 |
| Crossed | 66 → 67 / 68 | 66 → 68 / 68 |
| Within 500 ms | 63 → 65 / 68 | 58 → 63 / 68 |

Six trims per selected crop and five alignments give 30 starts per mode per row. Only the +12 dB K28 crop contains input samples beyond unit magnitude, with 1,265 samples per trace. These are pre-gain values. [Each level](stress/bands.csv) · [Capture manifest](v013-stress.csv)

| Suspect hops across trims | Standard | Strong |
|---|---:|---:|
| K28 | 1,044 → 0 / 1,260 | 925 → 2 / 1,260 |
| H34 | 1,686 → 879 / 3,606 | 2,176 → 1,177 / 3,606 |
| H155 | 8 / 4,278 | 56 → 52 / 4,278 |

The two extra offsets reduced out-of-register strict readings overall, from 274 to 221 in Standard and from 258 to 196 in Strong. Standard still produced slightly more low readings, 94 to 98. Strong recorded four returns to the preceding note compared with two before. The 152 s harp crop also shows that gain matters. Low readings were already rare across its six trims in the baseline, despite the frequent error at nominal level.

## Planned checks

| Checks met | Standard | Strong |
|---|---:|---:|
| Protected results | 10/10 | 10/10 |
| A · New attacks | 8/8 | 8/8 |
| B · Divided low estimates | 3/3 | 3/3 |
| C · Bright partials | 5/5 | 5/5 |
| D · Tuning delay | 3/3 | 3/3 |

The 58 Hz phone hold, the long phone gap around 112.6 s and the mismatch between the numeric value and outer strobe around 174 s require device-side evidence. The field driver cannot establish that these phone observations have been resolved.

The [responsive viewer checks](view-check.log) covered four viewports and 94 selections at each width. Both release trace archives and all 25 score tables passed verification.

All 404 candidate inputs were replayed using the final release driver. Its SHA-256 is recorded in the [primary manifest](v013-primary.csv) and [stress manifest](v013-stress.csv). The final piano guard left all 397,396 field updates unchanged from the immediately preceding candidate.

The original 36 full baseline CSVs were imported with verified driver identity, exact sample clocks and byte-preserving reconstruction of the native rows. Additional v0.0.12 cut and stress cases used the archived driver. Nominal crop scores were compared against the earlier diagnostic traces wherever available. The independent verifier reproduced the acoustic guides from both source videos. No source audio is distributed.
