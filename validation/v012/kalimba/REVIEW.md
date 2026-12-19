# Kalimba MONO replay, v0.0.11 to v0.0.12

One performance contains 146 acoustically reviewed strikes. Each profile uses nine starts from the beginning, shifting alignment by 256 samples at a time. These are repeated measurements on the same material. The original phone was running v0.0.11 with unknown suppression. The replay uses decoded audio and the host MIC gain emulator. It cannot establish what a v0.0.12 phone display would have shown.

Legacy misses fell from 246 to 45 in Standard and from 272 to 48 in Strong. The high alternatives in the three planned windows fell from 299 to 33 hops and from 303 to 39 hops respectively. The paired latency delta uses the same successful attacks in both versions. The individual medians also reflect changes in which notes were acquired.

Two E4 to F4 transitions at 82.591 and 86.897 s accounted for 9 of 11 lost legacy matches in Standard and 9 of 15 in Strong. Results outside the planned windows remain important for these transitions.

The final replay executable SHA-256 is `911f11b8c16279e7e41487504088335e5c33f5c5462ff6f188682d39b029eb83`.

## Attack outcomes

Hits require three consecutive readings within ±50 cents of the measured guide. Legacy allows up to 100 ms past the next attack except when that attack repeats the same pitch. Strict ends at the next strike. Both cap the window at 500 ms. Gains and losses are paired for the same onset, profile and start. The groups overlap.

| Mode | Group | Trials | Legacy | Gained / lost | Strict | Gained / lost |
| --- | --- | --- | --- | --- | --- | --- |
| Standard | all | 1314 | 1068 → 1269 | +212 / −11 | 988 → 1244 | +273 / −17 |
| Standard | changes | 1134 | 888 → 1090 | +212 / −10 | 810 → 1074 | +271 / −7 |
| Standard | repeats | 180 | 180 → 179 | +0 / −1 | 178 → 170 | +2 / −10 |
| Standard | fast | 441 | 279 → 400 | +130 / −9 | 201 → 384 | +189 / −6 |
| Standard | scale | 306 | 296 → 306 | +10 / −0 | 296 → 306 | +10 / −0 |
| Standard | top | 126 | 117 → 126 | +9 / −0 | 117 → 126 | +9 / −0 |
| Standard | F4_G4 | 36 | 0 → 31 | +31 / −0 | 0 → 31 | +31 / −0 |
| Standard | F4_G4_controls | 18 | 18 → 18 | +0 / −0 | 18 → 18 | +0 / −0 |
| Standard | C5_C6 | 9 | 0 → 9 | +9 / −0 | 0 → 9 | +9 / −0 |
| Standard | D4 | 72 | 55 → 70 | +15 / −0 | 39 → 70 | +31 / −0 |
| Strong | all | 1314 | 1042 → 1266 | +239 / −15 | 957 → 1237 | +295 / −15 |
| Strong | changes | 1134 | 862 → 1087 | +239 / −14 | 780 → 1060 | +293 / −13 |
| Strong | repeats | 180 | 180 → 179 | +0 / −1 | 177 → 177 | +2 / −2 |
| Strong | fast | 441 | 260 → 403 | +155 / −12 | 180 → 376 | +207 / −11 |
| Strong | scale | 306 | 287 → 306 | +19 / −0 | 287 → 306 | +19 / −0 |
| Strong | top | 126 | 117 → 125 | +8 / −0 | 117 → 125 | +8 / −0 |
| Strong | F4_G4 | 36 | 0 → 34 | +34 / −0 | 0 → 34 | +34 / −0 |
| Strong | F4_G4_controls | 18 | 16 → 18 | +2 / −0 | 16 → 18 | +2 / −0 |
| Strong | C5_C6 | 9 | 0 → 8 | +8 / −0 | 0 → 8 | +8 / −0 |
| Strong | D4 | 72 | 49 → 71 | +22 / −0 | 36 → 71 | +35 / −0 |

The missed-event count includes brief near readings and pitches that stayed on an earlier note. Percentages describe relative reductions in legacy misses on this recording.

| Mode | Misses | Relative reduction | Misses held on prior pitch | Blank-only misses | Worst start, all hits | Worst start, fast hits |
| --- | --- | --- | --- | --- | --- | --- |
| Standard | 246 → 45 | 81.7% | 194 → 29 | 0 → 0 | 117 → 137 | 30 → 43 |
| Strong | 272 → 48 | 82.4% | 224 → 30 | 0 → 0 | 113 → 139 | 27 → 43 |

## Switching and sustain

Latency ends at the third matching reading. Each release percentile uses all of its successful trials. The paired delta uses only the trials that succeeded in both releases. Negative values indicate earlier acquisition. Sustained coverage starts 100 ms after the strike and ends at the strict deadline.

| Mode | Median ms | P90 ms | Matched | Paired median ms | Delayed > 1 hop | Coverage % | Reversions |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Standard | 185.25 → 128.5 | 337.883 → 202.9 | 1057 | 0.0 | 33 | 68.117 → 91.91 | 0 → 1 |
| Strong | 185.833 → 131.667 | 340.216 → 214.166 | 1027 | 0.0 | 47 | 67.061 → 91.17 | 1 → 5 |

| Mode | Time on previous pitch per trial, ms | Worst wrong run, hops | Off-target hops | Blank hops | Preexisting hits |
| --- | --- | --- | --- | --- | --- |
| Standard | 124.245 → 71.21 | 21 → 21 | 5059 → 1268 | 281 → 87 | 101 → 93 |
| Strong | 126.893 → 74.112 | 21 → 21 | 5249 → 1311 | 268 → 168 | 109 → 98 |

The narrower bands below use the same sustained samples. Absolute error percentiles include only observations where both releases were within 50 cents. A single estimated guide per attack cannot distinguish natural pitch movement from measurement error. These results are exploratory.

| Mode | Within 5 cents | Within 15 cents | Common samples | Median cents | P90 cents |
| --- | --- | --- | --- | --- | --- |
| Standard | 11038 → 15085 | 11375 → 15360 | 11216 | 0.585 → 0.446 | 1.807 → 1.297 |
| Strong | 10951 → 14968 | 11208 → 15237 | 11001 | 0.593 → 0.476 | 1.815 → 1.331 |

## Three high-partial windows

The preselected intervals are 58.076–58.900 s, 72.212–72.707 s and 86.587–86.897 s. Their high alternatives are 1,657 Hz, 2,105 Hz and 2,112 Hz. Near, previous, other and blank exclude those alternatives. Longest is the maximum consecutive suspect hop count at any one start.

| Mode | Onset, s | Hops | High alternative | Near | Previous | Other | Blank | Longest |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Standard | all | 615 | 299 → 33 | 244 → 515 | 72 → 66 | 0 → 1 | 0 → 0 | 15 → 8 |
| Standard | 58.076 | 311 | 133 → 30 | 156 → 259 | 22 → 22 | 0 → 0 | 0 → 0 | 15 → 8 |
| Standard | 72.212 | 187 | 83 → 3 | 81 → 162 | 23 → 21 | 0 → 1 | 0 → 0 | 13 → 3 |
| Standard | 86.587 | 117 | 83 → 0 | 7 → 94 | 27 → 23 | 0 → 0 | 0 → 0 | 11 → 0 |
| Strong | all | 615 | 303 → 39 | 233 → 509 | 69 → 65 | 4 → 1 | 6 → 1 | 22 → 15 |
| Strong | 58.076 | 311 | 129 → 36 | 160 → 254 | 22 → 21 | 0 → 0 | 0 → 0 | 22 → 15 |
| Strong | 72.212 | 187 | 81 → 3 | 73 → 161 | 23 → 21 | 4 → 1 | 6 → 1 | 12 → 3 |
| Strong | 86.587 | 117 | 93 → 0 | 0 → 94 | 24 → 23 | 0 → 0 | 0 → 0 | 11 → 0 |

## Continuous scan

The 2.557–95.650 s scan includes silence and decay. Low covers voiced readings below 240 Hz and high covers readings above 1,500 Hz. Stable runs require at least three consecutive hops in the same band. A new out-of-range hop was in a different band at the equivalent v0.0.11 sample. Individual excursions need inspection before attribution.

| Mode | High hops | New high | High runs | Low hops | New low | Low runs | Blanks |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Standard | 1247 → 628 | 326 | 156 → 73 | 129 → 1 | 1 | 11 → 0 | 3166 → 2479 |
| Strong | 1255 → 445 | 187 | 145 → 56 | 15 → 13 | 11 | 2 → 1 | 2971 → 2665 |

## Exploratory follow-up

An intermediate build produced a long run near 41 Hz over the E5 and F5 passage. Other concerns were low readings at G5 and losses of F4 after E4. These checks use the final engine against v0.0.11. They overlap the continuous scan and were selected during development. The G5 alternative includes every voiced pitch below 240 Hz. The E5 and F5 alternative is 41 Hz. The F4 alternative is 2,223 Hz. Alternative counts are subsets of the corresponding bands.

| Mode | Onset, s | Hops | Near | Previous | High | Low | Alternative | Worst alternative run | Blank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Standard | 7.417 | 121 | 87 → 94 | 0 → 26 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 34 → 1 |
| Standard | 25.4 | 220 | 98 → 220 | 122 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| Standard | 25.982 | 83 | 42 → 38 | 38 → 43 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 3 → 2 |
| Standard | 78.582 | 108 | 32 → 53 | 35 → 46 | 34 → 9 | 0 → 0 | 10 → 9 | 4 → 3 | 1 → 0 |
| Standard | 82.591 | 130 | 36 → 24 | 7 → 85 | 20 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| Standard | 86.897 | 104 | 3 → 18 | 14 → 24 | 87 → 62 | 0 → 0 | 13 → 62 | 8 → 9 | 0 → 0 |
| Strong | 7.417 | 121 | 86 → 82 | 0 → 38 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 27 → 1 |
| Strong | 25.4 | 220 | 91 → 192 | 126 → 27 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 3 → 1 |
| Strong | 25.982 | 83 | 42 → 29 | 36 → 48 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 5 → 6 |
| Strong | 78.582 | 108 | 18 → 63 | 13 → 43 | 39 → 2 | 0 → 0 | 10 → 2 | 3 → 2 | 3 → 0 |
| Strong | 82.591 | 130 | 19 → 29 | 0 → 71 | 22 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 1 |
| Strong | 86.897 | 104 | 0 → 18 | 6 → 27 | 98 → 59 | 0 → 0 | 8 → 59 | 2 → 9 | 0 → 0 |

The following table separates the final G5 and 41 Hz observations at primary and extra starts. The G5 window runs from 7.417 to 7.737 s. The 41 Hz check covers 25.400–26.200 s. Intermediate versions identified these cases and stay outside the release comparison.

| Starts | Mode | G5 hops | Near G5 | Low during G5 | E5 and F5 hops | Near 41 Hz |
| --- | --- | --- | --- | --- | --- | --- |
| primary | Standard | 121 | 94 | 0 | 303 | 0 |
| primary | Strong | 121 | 82 | 0 | 303 | 0 |
| extra | Standard | 27 | 19 | 0 | 66 | 0 |
| extra | Strong | 27 | 19 | 0 | 66 | 0 |

In Standard, the preceding E4 occupied 85 of 130 hops at the 82.591 s F4. At the 86.897 s F4, the high line near 2,223 Hz occupied 62 of 104 hops.
In Strong, the preceding E4 occupied 71 of 130 hops at the 82.591 s F4. At the 86.897 s F4, the high line near 2,223 Hz occupied 59 of 104 hops.

The latter F4 starts exactly where the third planned window ends. The improvement on the preceding E4 and the remaining issues on F4 need separate interpretation.

## Review of paired losses

The table lists attacks losing at least one match under either deadline or showing a new reversion. A gain on another start can coexist with such a loss. See `regressions.csv` for every affected start and the complete list of matched delays over one hop.

| Mode | Onset, s | Note | Legacy | Lost | Strict | Lost strict | New reversions |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Standard | 7.737 | A5 | 9 → 9 | 0 | 9 → 9 | 0 | 1 |
| Standard | 8.526 | A5 | 9 → 8 | 1 | 7 → 6 | 3 | 0 |
| Standard | 66.776 | F4 | 9 → 9 | 0 | 9 → 2 | 7 | 0 |
| Standard | 67.507 | F4 | 9 → 8 | 1 | 9 → 8 | 1 | 0 |
| Standard | 82.591 | F4 | 9 → 4 | 5 | 7 → 2 | 5 | 0 |
| Standard | 86.897 | F4 | 5 → 2 | 4 | 1 → 2 | 1 | 0 |
| Strong | 4.712 | F5 | 9 → 9 | 0 | 9 → 7 | 2 | 0 |
| Strong | 8.526 | A5 | 9 → 8 | 1 | 9 → 8 | 1 | 0 |
| Strong | 16.406 | F5 | 8 → 7 | 1 | 8 → 5 | 3 | 0 |
| Strong | 18.366 | F5 | 7 → 7 | 1 | 0 → 5 | 0 | 0 |
| Strong | 19.831 | F5 | 9 → 9 | 0 | 9 → 8 | 1 | 0 |
| Strong | 22.671 | E5 | 9 → 8 | 1 | 6 → 6 | 2 | 0 |
| Strong | 24.341 | G5 | 9 → 8 | 1 | 9 → 8 | 1 | 0 |
| Strong | 63.812 | C4 | 9 → 9 | 0 | 8 → 9 | 0 | 4 |
| Strong | 66.776 | F4 | 9 → 9 | 0 | 6 → 7 | 1 | 0 |
| Strong | 70.151 | F4 | 9 → 9 | 0 | 5 → 8 | 1 | 0 |
| Strong | 75.516 | A4 | 4 → 9 | 0 | 4 → 9 | 0 | 1 |
| Strong | 79.141 | A4 | 3 → 6 | 1 | 3 → 6 | 1 | 0 |
| Strong | 82.591 | F4 | 9 → 5 | 4 | 3 → 3 | 2 | 0 |
| Strong | 86.897 | F4 | 7 → 2 | 5 | 0 → 2 | 0 | 0 |

## Engineering targets

Both profiles met the numerical targets in `targets.csv` on this performance. Those targets allow individual lost matches.

## Separate offsets and phone observations

The two extra starts use 73 and 421 leading samples. They change alignment within the 256-sample gain blocks and stay outside all primary totals.

| Mode | Group | Trials | Legacy | Strict | Gained | Lost |
| --- | --- | --- | --- | --- | --- | --- |
| Standard | all | 292 | 234 → 279 | 212 → 275 | 51 | 6 |
| Standard | fast | 98 | 60 → 87 | 39 → 84 | 32 | 5 |
| Standard | C5_C6 | 2 | 0 → 2 | 0 → 2 | 2 | 0 |
| Standard | scale | 68 | 65 → 68 | 65 → 68 | 3 | 0 |
| Standard | F4_G4 | 8 | 0 → 7 | 0 → 7 | 7 | 0 |
| Strong | all | 292 | 228 → 277 | 210 → 271 | 55 | 6 |
| Strong | fast | 98 | 54 → 86 | 36 → 81 | 38 | 6 |
| Strong | C5_C6 | 2 | 0 → 2 | 0 → 2 | 2 | 0 |
| Strong | scale | 68 | 66 → 68 | 66 → 68 | 2 | 0 |
| Strong | F4_G4 | 8 | 0 → 8 | 0 → 8 | 8 | 0 |

The independent v0.0.11 phone observations yielded 117/146 legacy and 107/146 strict matches at 40 Hz. A previous pitch covered the sustained interval for 24 of the 29 legacy misses. The D4 guides span 301.903–302.220 Hz. Target selection near the D4/E♭4 boundary is reported separately in `d4.csv` and `screen_d4.csv`.

See `tests/release12/kalimba/README.md` for the replay commands, source fingerprints and exact definitions.
