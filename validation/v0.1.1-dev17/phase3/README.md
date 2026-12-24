# Phase 3 · Start sensitivity in dev16

This retrospective analysis covers the 67 unresolved historical movements plus preselected contrasts. All [1,323 streams](verified.csv) matched the archived input and complete dev15 and dev16 output hashes. The stage observer comes from dev15. Matching outputs cannot establish identical internal state. We checked all [201 departure frames](timeline.csv) against the archived observations, including missing values. No tracker changes or dev17 outcomes enter this report.

## Adjacent starts

For every historical case we advanced the padding by one ninth of a hop, about 2.65 ms, or used pad 7 for an original pad 8. Each pair keeps recording, signed displacement, path and setting fixed. Both members use their matching frozen dev15 controls. All 67 originals still scored unresolved. Among the matched neighbors 18 were unresolved, 43 arrived, 39 were eligible for departure scoring and 17 showed a final confirming triple. A lower failure count can reflect lost arrivals. All ten bowed neighbors lost arrival. See the [case rows](historical.csv) and [group totals](groups.csv).

| Historical group | Cases | Neighbor arrivals | Eligible | Unresolved | Final triple |
| --- | ---: | ---: | ---: | ---: | ---: |
| Piccolo | 12 | 6 | 6 | 0 | 6 |
| Alto recorder | 9 | 6 | 6 | 6 | 0 |
| Tuba F1, −3 cents | 7 | 6 | 2 | 0 | 2 |
| Piano | 7 | 5 | 5 | 3 | 0 |
| Bowed | 10 | 0 | 0 | 0 | 0 |
| Other | 22 | 20 | 20 | 9 | 9 |

## Stage and timing observations

- **Piccolo and alto recorder.** Moving the legacy guide 0 to 96 ms earlier left the piccolo median raw triple error above 4 cents and the fused error above 2.7 cents. For the recorder at 24 ms, fused error fell from 3.59 to 2.80 cents while raw error rose from 3.86 to 5.02. The two stages respond differently to the assumed delay. All nine recorder triples included an in-band fused reading. None of the twelve piccolo triples did. The third harmonic was at least 17.7 kHz below input Nyquist in these observations. This does not rule out a register or partial-selection error. See [timing sensitivity](timing.csv).
- **Tuba F1.** The limiter changed eight of 21 readings, all toward the expected pitch. Median absolute errors were 7.36 cents raw, 1.46 limited, 1.03 after the median stage and 1.86 fused. The seven opposite-direction controls showed 11 clips at the nearest source times, within 1.66 ms, yet none had a sustained excursion above five cents. A direct raw substitution gives no basis to remove the limiter. This comparison holds the subsequent state fixed.
- **Piano.** All seven cases ended behind the legacy reference. H1 level relative to the base gate fell over four hops in 16 of 21 observations. Neither the plateau nor the partial output indicator was active in the departure triples. The separate [D-flat 2 contrasts](db2.csv) retain all nine inherited-guide departures and seven unresolved cases.
- **Bowed instruments.** The [72 high-dispersion conditions](bowed.csv) reproduce all 19 supported post-turn positions. Across 576 [adjacent-start pairs](neighbors.csv), 500 had different observed state flags before the turn ended. All 576 already showed a source-aligned pitch difference above one cent. The median largest adjacent gap at the 19 positions was 27.95 cents. Subtracting the corresponding control and imposed movement left a gap above one cent in 71 of 72 cases at that same position. The local H1 estimate was available for only 160 first crossings, including 115 with H1 differences within one cent. The data support checking earlier tracker initialization alongside natural modulation. They cannot identify a particular partial replacement.

The [additional counts](summary.log) describe repeated observations within selected recordings. The timing sweep is a sensitivity check. Physical group delay, onset causality and partial replacement remain open. These results do not justify a global gain or clamp change.
