# Kalimba and chromaharp field comparison

[Offline viewer](index.html) · [Replay method](../../../tests/release14/field/README.md) · [Targets](primary/targets.csv) · [Results verification](verify.log)

Values read **v0.0.13 → v0.0.14**. A single value indicates unchanged counts or equal rounded values. The two private recordings were captured on a phone running v0.0.13. The recorded suppression and gate settings remain unconfirmed. Each profile replays the same decoded performance at nine alignments. The offsets test sensitivity to timing. They are correlated. All 72 baseline captures reproduce the six fields from the prior diagnostic drivers byte for byte. No device display or microphone latency is included.

**All three app settings reached 607/630 clear kalimba changes.** Both difficult strikes were acquired at all nine offsets. The 25 chromaharp turn scores were stable, and two local harmonic errors decreased. Several previously clean starts acquired new low or high runs. For the most informative failure, inspect strike 77 at 45.893 s in Pro Standard, pad 512.

[Build digests](builds.csv) · [Historical six-field output hashes](original-outputs.csv) · [Full replay manifest](v014-primary.csv) · [Stress replay manifest](v014-stress.csv)

## Kalimba 2607

A strict hit requires three consecutive outputs within 50 cents of the measured guide before the next attack or 500 ms. The 70 clear changes exclude repeats and uncertain labels. The total column covers all 78 labeled strikes. Gain and loss are paired on the same clear attack and offset. The last four columns show strict hits per nine offsets.

| Profile and gate, dBFS | All / 702 | Clear / 630 | Gained / lost | C4 at 22.233 s | D4 at 26.518 s | C6 at 46.713 s | E6 at 47.213 s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pro Standard −66 | 626 → 661 | 573 → 607 | 37 / 3 | 0 → 9 | 0 → 9 | 6 → 9 | 9 |
| Pro Strong −66 | 640 → 661 | 587 → 607 | 21 / 1 | 6 → 9 | 0 → 9 | 5 → 8 | 8 → 9 |
| Basic Strong −68 | 639 → 661 | 586 → 607 | 22 / 1 | 5 → 9 | 0 → 9 | 5 → 8 | 8 → 9 |
| Standard −68 control | 625 → 662 | 572 → 608 | 39 / 3 | 0 → 9 | 0 → 9 | 5 → 9 | 8 → 9 |

The following counts cover 11,361 hops per profile on clear changes. Wrong voiced readings include the previous note. A return requires three readings of that previous note after a strict hit. The p90 delay uses the third qualifying update on common hits.

| Profile | Guide | Wrong voiced | Of which previous | Blanks | Returns | Paired p90, ms |
|---|---:|---:|---:|---:|---:|---:|
| Pro Standard −66 | 8,420 → 8,889 | 2,290 → 2,080 | 1,486 → 1,428 | 651 → 392 | 7 → 4 | 156.1 → 158.4 |
| Pro Strong −66 | 8,721 → 8,956 | 2,165 → 2,086 | 1,482 → 1,428 | 475 → 319 | 5 → 6 | 162.4 → 164.0 |
| Basic Strong −68 | 8,681 → 8,931 | 2,190 → 2,105 | 1,490 → 1,436 | 490 → 325 | 6 → 7 | 162.5 → 164.1 |
| Standard −68 control | 8,391 → 8,895 | 2,307 → 2,064 | 1,469 → 1,411 | 663 → 402 | 7 → 4 | 156.9 → 158.3 |

### Registers and brief flashes

One- and two-hop flashes and longer runs count low readings below 240 Hz and high readings above 1,400 Hz within each strike window. For the added and removed columns, require a run of three or more hops within 50 cents from hop to hop. A start can have both a new low flag and a removed high flag. Octave and divisor flags compare to the current guide and exclude the previous note. Real ringing partials can produce these flags. Confirm suspected hallucinations by examining the acoustic context.

| Profile | One hop | Two hops | Longer runs | Outside added / removed | Octave added / removed | Third or fourth added / removed |
|---|---:|---:|---:|---:|---:|---:|
| Pro Standard −66 | 23 → 25 | 51 → 57 | 84 → 67 | 16 / 31 | 0 / 3 | 1 / 1 |
| Pro Strong −66 | 21 → 28 | 61 → 60 | 63 → 64 | 10 / 10 | 0 / 0 | 0 / 0 |
| Basic Strong −68 | 21 → 28 | 61 → 60 | 65 | 10 / 11 | 0 / 0 | 0 / 0 |
| Standard −68 control | 23 → 25 | 51 → 58 | 88 → 68 | 15 / 32 | 0 / 3 | 1 / 1 |

[All strikes](primary/strikes.csv) · [Per-note totals](primary/labels.csv) · [Clear and repeat groups](primary/attacks.csv) · [Register flags](primary/register.csv) · [Paired pitch sequences](primary/register_detail.csv)

Lost clear starts on full replays are listed below by attack time and padding in samples.

- **Pro Standard −66**  C5 at 33.788 s (256), G4 at 39.853 s (256), G4 at 23.433 s (512).
- **Pro Strong −66**  G4 at 32.328 s (1024).
- **Basic Strong −68**  G4 at 32.328 s (1024).
- **Standard −68 control**  C5 at 33.788 s (256), G4 at 39.853 s (256), G4 at 23.433 s (512).

Three additional checks show why a strict hit rate alone can hide a regression.

- Pro Standard, pad 512, F5 at 45.893 s changed from 16 blank hops to 16 near 98 Hz. Neither version reached the F5 guide. The later K47 window omits this earlier error.
- Pro Standard, pad 256, G4 at 39.853 s lost a prior hit. The new output alternates between blank and about 130 Hz, a third of the guide. Across K39, suspect readings decreased from 29 to 10 but blanks increased from 14 to 35. Inspect both categories.
- Both Strong settings, pad 1,024, G4 at 32.328 s went from a hit to six readings around 164 Hz, thirteen around 2,512 Hz and two around 391 Hz. The last two fall short of the three-hop rule.

## Chromaharp 2608

The comparison covers 25 selected peg movements × nine starts. Timely means a midpoint delay from 0 to under 500 ms. The p90 is paired across common crossings. A crossing can still reverse or stop short of the intended endpoint.

| Profile | Timely / 225 | Late | Early | Missing | Reversed | Paired p90, ms | Median absolute endpoint estimate, cents |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pro Standard −66 | 167 | 37 | 3 | 18 | 6 | 699.2 | 2.69 |
| Pro Strong −66 | 157 | 44 | 6 | 18 | 7 | 737.6 | 2.63 |
| Basic Strong −68 | 161 | 42 | 6 | 16 | 6 | 733.6 | 2.64 |
| Standard −68 control | 165 | 38 | 3 | 19 | 6 | 753.8 | 2.68 |

[Turn details](primary/motions.csv) · [Per-turn summary](primary/turns.csv) · [Tuning totals](primary/tuning.csv)

## Diagnostic windows

The table counts suspect readings in the [labeled windows](../../../tests/release14/field/windows.csv) of full replays. The K26 band is the earlier tone. K50 overlaps several notes and is uncertain. H132 and H134 overlap. The last column counts all hops evaluated per profile in that window.

| Window and suspect range | Pro Standard −66 | Pro Strong −66 | Basic Strong −68 | Standard −68 control | Hops |
|---|---:|---:|---:|---:|---:|
| K22 · 1,600–1,700 Hz | 107 → 11 | 48 → 15 | 54 → 14 | 107 → 11 | 133 |
| K26 · 420–450 Hz | 104 → 27 | 105 → 27 | 105 → 27 | 104 → 27 | 117 |
| K39 · 122–138 Hz | 29 → 10 | 2 | 2 | 29 → 10 | 570 |
| K47 · 75–112 Hz | 0 | 0 | 0 | 0 | 377 |
| K50 · 122–138 Hz | 141 → 19 | 133 → 2 | 89 → 2 | 141 → 19 | 363 |
| H14 · 975–1,100 Hz | 128 | 0 | 44 | 88 | 1413 |
| H44 · 1,070–1,130 Hz | 78 → 51 | 64 → 49 | 65 → 50 | 79 → 52 | 487 |
| H114 · 61–71 Hz | 1 | 0 | 0 | 1 | 465 |
| H132 · 78–87 Hz | 0 | 0 | 0 | 0 | 1375 |
| H134 · 980–1,030 Hz | 183 → 93 | 63 → 19 | 63 → 19 | 206 → 139 | 1706 |

[Window summaries](primary/bands.csv) · [Per-offset readings](primary/windows.csv) · [Changes to reference, silence or other pitches](primary/substitutions.csv)

At H134 the 160–171 Hz reference count rose from 1,322 to 1,413 in Pro Standard and from 1,637 to 1,681 in either Strong profile. Blanks held at 149 and 3, respectively. The longest Pro Standard suspect run remained 57 hops despite fewer affected starts. The 82 Hz indication seen on the phone remains an open case. H132 produced no such readings on any full host replay.

### Starting partway through a recording

The following Pro Standard counts use the same nine nominal pads on full, fresh and aligned cuts. Each value counts starts with at least three consecutive suspect readings. Alignment matches gain and analysis phase while removing the original lead-in.

| Window | Full / 9 | Fresh / 9 | Aligned / 9 |
|---|---:|---:|---:|
| K22 | 9 → 0 | 4 | 7 |
| K26 | 9 | 9 → 8 | 9 |
| K39 | 1 | 6 → 5 | 6 → 5 |
| K47 | 0 | 2 → 0 | 0 |
| K50 | 8 → 1 | 4 → 1 | 5 → 1 |
| H14 | 7 | 9 | 4 |
| H44 | 9 → 6 | 9 | 9 |
| H114 | 0 | 1 | 0 |
| H132 | 0 | 0 | 0 |
| H134 | 8 → 2 | 8 → 0 | 8 → 1 |

The Standard C4 result depends on retained history. Starting around 20 seconds into the clip, both builds acquire C4 in all nine fresh and aligned cuts while the counts of sustained upper readings remain unchanged. D4 still improves from zero to nine matches in both cut types.

[All cut and gain checks](stress/bands.csv) · [Cut strikes](stress/attacks.csv) · [Cut turns](stress/tuning.csv) · [Cut substitutions](stress/substitutions.csv)

## Emitted strobe components

Each cell refers to the first harmonic and the main emitted pitch across nine full replays. The opposite-direction flag requires both estimates more than three cents from the target on opposite sides. Gap counts measure disagreement over ten cents. The [four-order table](primary/strobe.csv) and [individual starts](primary/harmonics.csv) also retain 2f, 3f and 4f, where inharmonicity can affect pitch differences. This test cannot establish displayed animation behavior.

| Profile and recording | Both present | Opposite signs | Gap over 10 cents | Longest opposite run, hops |
|---|---:|---:|---:|---:|
| Pro Standard −66 · 2607 | 17,542 → 17,911 | 45 → 41 | 308 → 285 | 5 → 2 |
| Pro Strong −66 · 2607 | 17,780 → 18,133 | 42 → 36 | 292 → 275 | 2 |
| Basic Strong −68 · 2607 | 17,759 → 18,127 | 42 → 36 | 292 → 274 | 2 |
| Pro Standard −66 · 2608 | 53,296 → 53,293 | 732 → 736 | 3,095 → 3,101 | 16 |
| Pro Strong −66 · 2608 | 53,442 | 667 | 3,113 → 3,115 | 15 |
| Basic Strong −68 · 2608 | 53,566 | 662 | 3,130 → 3,132 | 15 |

In Pro Standard, the first-band disagreement count fell on the kalimba and rose slightly on the chromaharp. The longest first-band opposite-direction run on the chromaharp held at 16 hops. These counts are for emitted frequencies, including times when the reference itself is ambiguous.

## Acceptance checks

The three app profiles met **33 of 39** field targets. The sensitivity control has no separate threshold. A flag counts against the corresponding target even if more flags were removed elsewhere.

| Unmet target | Profile | Reference | Candidate | Goal |
|---|---:|---:|---:|---:|
| New divisor flags | Pro Standard −66 | 0 | 1 | <= 0 |
| New outside flags | Pro Standard −66 | 0 | 16 | <= 0 |
| Returns | Pro Strong −66 | 5 | 6 | <= 5 |
| New outside flags | Pro Strong −66 | 0 | 10 | <= 0 |
| Returns | Basic Strong −68 | 6 | 7 | <= 6 |
| New outside flags | Basic Strong −68 | 0 | 10 | <= 0 |

[Recalculate the tables](../../../tests/release14/field/README.md) · [Full stream differences](primary/differences.csv) · [Stress stream differences](stress/differences.csv) · [Viewer checks](view-check.log)
