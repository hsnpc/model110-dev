# Field and controlled movement baseline

[Methods and reproduction](../../../tests/v0.1.1-dev1/field/README.md) · [Field profiles](profile.csv) · [Movement by family](controlled.csv) · [Uninterrupted settling](settlement-summary.csv)

## Recorded performances

Three original 48 kHz mono soundtracks were decoded and checked against prior video and PCM digests. The native host driver uses 256-sample blocks in three MIC profiles with A4 at 440 Hz. Nine independent starts per profile repeat each performance with 0 to 2,048 samples of padding. These 27 observations per movement share the source and should remain grouped in comparisons. All 81 native output SHA-256 digests matched the 0.1.0 archive across 405,906 hops, and all 51 field checks passed. The results exclude Android display latency.

| Event | Attempts per profile | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|---:|
| Digital piano scale C6–B6, strict | 216 | 186 | 206 | 206 |
| Digital piano scale C7–C8, strict | 234 | 112 | 138 | 138 |
| Clear kalimba attacks | 630 | 607 | 607 | 607 |
| Chromaharp midpoint in 0 to <500 ms | 225 | 167 | 157 | 161 |
| Chromaharp three consecutive endpoint hits | 117 | 71 | 71 | 70 |
| Chromaharp held endpoint | 117 | 65 | 62 | 63 |

Of 675 chromaharp movement attempts, 623 crossed the midpoint with median 226.17 ms and 90th percentile 729.67 ms. Only 13 of the 25 movements have sufficient source support for the historical endpoint. The 351 eligible repeats include 190 held, 22 arrivals without a hold and 139 with no three consecutive hits in the last 300 ms. Later consecutive loss can be evaluated on 201 arrivals. Only four had three later voiced misses, two on turn 2 and two on turn 20. Blanks after arrival occurred in four. These categories can overlap. Returning to the original pitch does not explain all failed holds.

[Exact ticks](terminal.csv) · [All terminal windows](windows.csv) · [25 movements × 27 repeats](motion.csv) · [Per-stream partial readings](harmonic.csv)

## Measuring movement with the same partial at both ends

The new acoustic diagnostics reuse the raw chromaharp recording and match all 13 previously archived endpoint spectra. A second measurement estimates displacement by comparing a partial to itself. Restricting the comparison to common orders that move together reduces sensitivity to a constant offset between partials. Changing string stretch, leakage, overlap, nonstationary signals and residual pitch bias still limit interpretation.

Twelve of the 25 movements support the central measurement. Of 324 repeats, 308 had sufficient voicing at both anchors and 190 of these showed displacement within ±5 cents. The numerical equality with the 190 historical holds is coincidental. The labels, units and eligibility rules differ. These diagnostic counts never replace the original hold score.

| Turn | Historical holds / 27 | Median error to old label | Relative matches / observed | Median movement error | Supported anchor shifts / 9 |
|---|---:|---:|---:|---:|---:|
| 19 | 3 | −6.55 c | 24/27 | +3.08 c | 7 |
| 20 | 0 | −8.85 c | 4/27 | −6.61 c | 5 |
| 21 | 0 | −10.97 c | 10/27 | +4.42 c | 9 |
| 22 | 0 | −8.49 c | — | — | 0 |
| 23 | 0 | −8.11 c | 21/23 | −3.35 c | 9 |
| 24 | 26 | −3.34 c | 0/27 | +9.73 c | 2 |
| 25 | 21 | −2.26 c | 23/27 | +0.71 c | 9 |

- Turn 19 ends about 0.40 cent above the observed first-order line despite falling below the third-order label. A blanket upward adjustment could make this case worse.
- Turn 20 has six common partials moving by 106.01 to 107.81 cents. The median observed displacement falls short by 6.22 to 6.97 cents across the five supported window placements. Investigate the measurement and filter paths individually. The first-order line fails the two-window consistency screen.
- Turn 21's signed displacement error varies from +1.00 to +8.80 cents across placements. Turn 22 lacks agreement. Treat both with care.
- Turn 23 has 14 historical arrivals and no historical holds. The terminal thirds approach the nominal label from −17.05 through −7.63 to −4.74 cents. No run of three subsequent misses was observed. All nine supported placements give median travel errors between −3.64 and −3.27 cents. Late approach and an offset in the label can coexist.
- Turn 24 holds the historical endpoint in 26 trials. The displacement comparison was supported for only two placements. Keep this example as a countercheck against overfitting the alternative labels.

[Acoustic measurements](acoustics.csv) · [Window sensitivity](shift-summary.csv) · [Acoustic plateau diagnostics](plateau.csv)

The retrospective plateau probe is sensitive to the definition of when a string has settled. In turn 25 the 2, 3 and 5 cent acoustic bands all produced 24 third-hit arrivals from 27 repeats, with median delays from 316 to 566 ms. Turn 23 had 21 of 23 eligible relative arrivals under the 5 cent screen but only one when follow-up ended before the next annotation. The cap tests sensitivity to available time. It does not identify the physical moment the player stopped turning a peg.

## Controlled movements

A fresh host replay reproduced the short frame table and all 2,772 long stream hashes from 0.1.0. Short trials warp 82 recordings. The long panel uses 96 recordings, 12 per family, with imposed travel and a time-mapped control. A separate generated panel uses 36 calibrated sources. Both recorded panels span all eight families. The short driver bypasses simulated pre-gain while retaining the MIC engine profile. The long driver includes gain and three profiles. Compare versions within the same panel. The long reverse midpoint additionally requires a detectable initial movement in the opposite direction.

| Panel | Trials | Three hits | Strict hold | ±1 c hold | ±5 c hold | Later loss | Arrival median / p90 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Short recorded | 738 | 394 | 82 | 101 | 211 | 42 | 224 / 361 ms |
| Long recorded | 1,440 | 856 | 231 | 483 | 874 | 119 | 270 / 454 ms |
| Long generated | 540 | 531 | 340 | 434 | 514 | 1 | 185 / 351 ms |

A three-hit arrival requires consecutive estimates within one quarter of the imposed shift capped at one cent. Strict hold also requires at least 90% occupancy and a matching final triplet. Arrival times exclude trials without a qualifying triplet. A later loss requires three consecutive paired misses after arrival. Motion attempts on each source are correlated.

Compared with v0.0.17, four short strict holds were lost. Three harmonica cases exceeded their tolerance by less than 0.01 cent. The hand chime reversal reached 6.21 cents maximum late error in Standard. Investigate the −0.5-cent bass recorder turn with a 333.67 ms increase in arrival time at ±0.125 cent, and the −5-cent A♭6 violin with a 238.10 ms increase in both profiles. The C6 trumpet with vibrato lost one Strong arrival on a 20-cent drop. The long panel gained ten strict holds and lost one. Overall gain cannot rule out instrument-specific losses.

[Short paired cases](short-paired.csv) · [Long paired cases](long-paired.csv) · [Ring diagnostics](phase.csv)

### Uninterrupted settling and departures

The long recorded panel gives the following mutually exclusive breakdown of the 1,440 strict outcomes. Reference coverage is checked first. Each row uses all of the original endpoint observations. These are observable patterns, not proven causes.

| Category | Attempts |
|---|---:|
| Held | 231 |
| Unshifted reference alone insufficient to support a hold | 257 |
| Additional missing output precluded a hold | 8 |
| Additional out-of-band output precluded a hold | 17 |
| Adequate coverage but no matching triplet | 310 |
| Late or recovered, matching final triplet and below 90% occupancy | 502 |
| Matching triplet followed by a nonmatching finish | 115 |

Across all 1,440 attempts, 739 finish with a matching triplet, including six previously classified as coverage-limited. Their last uninterrupted run reaches its third matching point at a median of 310 ms and a 90th percentile of 552 ms. These conditional times have a different denominator from the 856 initial arrivals. At fixed ±5 cents, 1,144 arrive, 1,055 end with three matches and 874 hold. Fifty of 1,131 arrivals with three available follow-up pairs later have three successive misses at this fixed tolerance.

In the reversal condition, 549 of 1,018 valid pairs in the first 100 ms exceed five cents, versus 247 of 1,036 for slow travel. Across movement paths, the 90th percentile absolute error near 100, 300 and 600 ms falls from 15.83 to 8.80 to 4.25 cents, with 1,214, 1,216 and 1,186 usable observations at the respective times. These results support profiling reversal latency and late arrival separately.

The native first-order ring has 645 phase residuals over 90° among 26,079 same-target pairs, with mean absolute residual 11.88°. Orders two to four have 998/22,790, 1,653/22,956 and 1,497/20,603. Check availability and registration changes before interpreting ring counts. The metric is distinct from pitch errors or visible screen jumps.
