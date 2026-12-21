# Tuning response and beat interference

[Methods and reproduction](../../../tests/release16/motion/README.md) · [Baseline](v015/summary.json) · [Candidate](v016/summary.json) · [Historical frame differences](legacy-changes.json)

The reference rerun reproduced all four historical frame digests. The new tests contributed 1,548 additional profile and condition combinations per version. Audio variants and profile replays reuse the same sources. All timing refers to native output on a Linux host. No handset capture or display delay is measured.

## Historical controls

| Measure | v0.0.15 | v0.0.16 |
|---|---:|---:|
| Three-reading crossing / 738 recorded movements | 499 | 499 |
| Crossing median / p90 in ms | 162.62 / 337.14 | 162.62 / 337.14 |
| Scaled settlements / 738 | 384 | 384 |
| Newer note acquired / 32 overlaps | 28 | 28 |
| Blank at fixed amplitude minima / 1,474 per mode | 0 / 0 | 0 / 0 |
| Over 1 cent at fixed minima / 1,474 per mode | 96 / 97 | 96 / 97 |
| Over 5 cents at fixed minima / 1,474 per mode | 0 / 0 | 0 / 0 |
| Outside two-source interval by over 0.5 cents / 513 per mode | 51 / 35 | 51 / 35 |
| Greatest two-source excursion in cents | 16.962644 / 18.833694 | 16.962644 / 18.833694 |

Mode pairs are Standard and Strong. Frame comparisons include 546 synthetic trials, 60 unequal pairs, 738 changes on 82 recordings, and 32 overlaps. Of 109,522 numerical rows across those tests, 126 changed. The two-source errors still matter because mixed phase can yield readings outside the source interval.

## Real recordings with deep amplitude dips

| Measure | v0.0.15 | v0.0.16 |
|---|---:|---:|
| Midpoint crossings / 576 | 242 | 242 |
| Early crossings | 2 | 2 |
| Crossing median / p90 in ms | 152.381 / 271.429 | 152.381 / 271.429 |
| Settlement / 576 | 96 | 96 |
| Post-ramp-start blanks / 13,968 frames | 2778 | 2778 |
| Off-guide frames after ramp start | 682 | 682 |
| Octave flags after ramp start | 574 | 574 |
| Static AM blanks at minima / 1,224 | 248 | 248 |
| Static AM over 5 cents versus dry / paired minima | 85 / 902 | 85 / 902 |

Each of eight families contributes six recordings outside the original 82. Each recording has a dry and a stationary amplitude-modulated control at a noninteger cent offset. Four pitch changes cross or start near pronounced dips. The modulated control is aligned to the rendered source time. Reference quality and short, decaying tails limit measurement. Baseline failures include 106 crossings and 159 settlements with no qualifying run on the mapped control. These remain in the denominators. [Coverage by family and register](v016/composite-opportunity.csv) · [Full scores](v016/composite-summary.csv)

## One moving string and one fixed string

| Measure | v0.0.15 | v0.0.16 |
|---|---:|---:|
| Closed to unison within 1 cent / 108 | 108 | 108 |
| Opening pairs with late interval recovery / 108 | 105 | 105 |
| Opening pairs near the moving string / 108 | 17 | 17 |
| Opening midpoint crossings / initially on upper string | 4 / 15 | 4 / 15 |
| Stationary valley frames outside physical interval by over 0.5 cents / 1,863 | 51 | 51 |

The louder string starts to move at opposing fundamental phases. A lock inside the interval can follow an average rather than the string being tuned. No unambiguous MONO target exists for every such mixture. [Separate profile results](v016/duets-summary.csv)

## Early movement, pauses, reversals, speed changes and vibrato

| Measure | v0.0.15 | v0.0.16 |
|---|---:|---:|
| Initial crossings / 300 moves | 300 | 300 |
| Early crossings | 13 | 13 |
| Final settlement within 1 cent / 300 | 276 | 276 |
| Settled without vibrato / 150 | 150 | 150 |
| Settled with vibrato / 150 | 126 | 126 |
| Intermediate plateaus within 1 cent / 180 | 150 | 150 |

The analysis averages one approximate 5 Hz vibrato cycle on the output before evaluating the moving center. Even an accurate instantaneous tracker incurs delay on this metric. [Path and vibrato results](v016/shapes-summary.csv)

## Complete stream checks

| Measure | v0.0.15 | v0.0.16 |
|---|---:|---:|
| Composite changed / total | reference | 18 / 864 |
| Duets changed / total | reference | 0 / 324 |
| Shapes changed / total | reference | 12 / 360 |

Each new native stream digest covers MONO and four harmonic bands from startup through the last native hop. Reduced per-hop exports omit some fields and early rows. The digest is stricter than the summary counts.

### Review of changed readings

* [Recorded trials](v016/recorded-trials.csv) changed on the quiet Iowa bass clarinet F4 in Standard. The −1 cent case settled 23.81 ms earlier, from 283.33 to 259.52 ms. The +20 cent case settled 23.81 ms later, from 170.48 to 194.29 ms. The latter's maximum late relative error rose from 0.987 to 5.025 cents. The overall crossing and settlement counts conceal this individual regression.
* [Changed composite frames](composite-differences.csv) come from one Strumstick recording at A4 = 442 Hz with a −49.3 cent offset. The six variants share their attack and three profiles. Eighteen full-stream hashes changed. Each change adds three or four early readings between 763.599 and 764.052 Hz against the approximate 764.56 Hz guide, replacing blanks. All 66 changes fell before 200 ms and before the applied motion. Do not count them as independent improvements.
* [Changed synthetic trajectories](shapes-changed.csv) gave 12 extra initial frequency readings in Standard at MIDI 63 and A4 = 466 Hz. Each appeared at 95.83 ms. The midpoint times, plateau checks and settlement counts were unchanged.
* The deliberately difficult mixed controls leave room to improve pitch separation, especially when one string diverges from a ringing neighbor. Deep amplitude minima also make the recorded task harder than the historical time warps alone. These panels differ in recording selection, timing and controls, so their raw success proportions cannot establish causality.
