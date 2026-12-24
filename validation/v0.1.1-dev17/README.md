# Instrument Tuner 110 · dev17 validation

[Offline case viewer](index.html) · [Engineering notes](../../docs/v0.1.1-dev17/DEVELOPMENT.md) · [Proposed targets](../../docs/v0.1.1-dev17/PLAN.md) · [Replay and integrity checks](../../tests/v0.1.1-dev17/README.md)

**Development build A9.** It removes the 53 selected large display discontinuities on a single Hang recording and recovers 44 strict fine holds. It preserves the original 232 departures and 67 unresolved movements. All 53 fine movements that first arrived under dev16 still fail the strict final triple. Family coverage and the number of distinct independent examples showing a gain are different quantities.

## Protocol and provenance

The original historical measurements compare dev14, dev15 and dev16 with the current build. Outside that reference, the primary comparison uses a matched no-movement control from dev15. Through-dip movements receive the same amplitude envelope in the control. The measured output is relative to the source-aligned control plus the imposed movement. Clock alignment and guide choice can shift that reference. A frozen label is an engineering comparison and cannot establish absolute acoustic accuracy.

The window begins 100 ms and ends 600 ms after motion stops. The tolerance is one quarter of the requested magnitude, capped at 1 cent. Arrival requires three consecutive valid readings inside the band. Follow-up eligibility requires three consecutive valid readings after arrival. Three consecutive out-of-band readings after arrival count as one departure per condition. An unresolved movement has a sustained error over 1 cent and lacks a strict final triple. The separate over-5 measure counts sustained misses. The jump diagnostic concerns a change between adjacent readings. A strict hold additionally requires at least 90% of the scoring window in band. Missing observations are preserved. Arrival and subsequent departure can both increase on the same input.

Each of the 96 excerpts has five motion paths, both signs and three settings. The original positions overlap the nine-start and six-size sets in 2,880 conditions. The 3,024 extra conditions were selected from affected paths and sizes. They are deliberately enriched for prior failures. Do not sum all the displayed rows. [Summary](panels/summary.csv) gives totals by size, mode, sign, family, path, padding and common eligibility. [Transitions](panels/transitions.csv) separates added and removed events. Blank fields do not have complete archived support.

| Protocol | Trials | Arrivals | Eligible | Departures | Unresolved | Final triples | Strict holds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original historical guide | 2,880 | 1,715 → 1,715 | 1,632 → 1,632 | 232 → 232 | 67 → 67 | 1,454 → 1,454 | 460 → 460 |
| Nine starts, frozen dev15 | 25,920 | 15,558 → 15,558 | 14,901 → 14,901 | 2,235 → 2,235 | 936 → 936 | 12,956 → 12,956 | 4,465 → 4,465 |
| Six sizes | 17,280 | 10,486 → 10,486 | 10,039 → 10,045 | 1,610 → 1,600 | 637 → 633 | 8,693 → 8,697 | 3,289 → 3,297 |
| Selected repeats | 3,024 | 1,439 → 1,455 | 1,391 → 1,445 | 183 → 131 | 73 → 37 | 1,259 → 1,296 | 359 → 395 |
| Unique development conditions | 43,344 | 25,768 → 25,784 | 24,699 → 24,759 | 3,798 → 3,736 | 1,579 → 1,539 | 21,452 → 21,493 | 7,655 → 7,699 |

With the original guide, dev14 and dev15 had 246 / 81 and 241 / 72 departures / unresolved. Dev17 meets the preservation floor and misses the historical stretch goals of 230 / 65 / 15. Sustained misses above 5 cents remain at 19. With the inherited dev13 reference, the 1,968 retained other-start conditions still have 488 departures and 203 unresolved cases. With the alternate spectral reference, the historical figures move from 340 / 271 to 338 / 269. This alternate score uses different eligibility.

- On the six-size panel, decreases in departures and unresolved are all downward. At 0.5 and 1 cent, departures move from 743 to 737, strict holds from 881 to 889 and unresolved remain at 93. Fixed dev15 arrival clocks give 748 → 734 fine departures and 1,614 → 1,597 over all sizes. Only six new participants became eligible in the six-size panel, and none lost eligibility.
- On the union, 78 departures disappear, 16 are added, and the number of unresolved cases falls by 40 with none added. The 24,699 commonly eligible movements have 3,798 → 3,720 departures. All 16 new arrivals subsequently depart. No arrival or strict hold is lost. Downward departures move from 1,879 to 1,811 and upward departures from 1,919 to 1,925. All 40 fewer unresolved cases are downward.
- The departure changes concentrate in pitched percussion (108 → 68) and plucked instruments (533 → 511). The other six families show identical counts. The aggregate masked the upward cost.

## Frozen groups and mechanism

[Named rows](evidence/named.csv.gz) contain overlapping groups. Use the PCM digest and mode together. The 53 jumps and the 53 fine first-arrivals are different sets.

| Question | Observed outcome |
|---|---|
| Have discontinuities moved in time? | The release-only arm removes all 53 tracked steps above 5 cents. The combined arm preserves every one of their 41 prior arrivals. All 41 end with a strict triple, while 12 still lack arrival. |
| Are small previously supported movements more stable? | 46 shared fine departures fall to 8. Of 52 lost holds, 44 return. No strict hold is removed from the union. |
| Did new fine arrivals become stable? | The 53 arrivals remain. All 53 depart again and zero end with a strict triple. The proposed minimum of 27 final triples was missed. |
| Did unresolved downward movements recover? | All 18 arrive, 15 now have a final confirming triple and 3 remain unresolved. The 303 earlier resolutions remain resolved. |
| Did the eight-cent threshold become less sensitive? | With matched component stimuli the 620 transitions include 20 steps above 5 cents in dev16, 168 in A8 and zero in A9. Peak steps were 8.010, 7.024 and 2.247 cents. This test intervenes on the gap and entry velocity. |

The [terminal feasibility check](evidence/terminal-hulls.csv.gz) examines every supported final reading. On each of the 53 newly arrived cases at least one required pitch lies outside every convex blend of the tested measurements even allowing the full tolerance. A read-only pitch blend cannot meet the target on all three readings for any of these examples. The [historical stage investigation](phase3/README.md) separately tracks the 67 untouched failures and neighboring starts. It explains why an upstream tracker change was deferred.

## Start placement and sign-matched response

Across the [2,880 nine-start comparisons](evidence/spread.csv.gz), all 19 requested times were supported in 2,112 conditions. There were 182 partially supported cases and 586 with zero joint coverage. Median display RMS dispersion stayed at 0.44995 cent and P90 at 3.72219. Using a 1e−9 cent threshold, dispersion fell in two fully supported cases and rose in six. The largest rise was 0.06774 cent. The high-dispersion tail remains.

The [sign pairs](evidence/pairs.csv.gz) share recording, path, mode, magnitude and start. They were selected by an earlier change in at least one direction. The midpoint measures common displacement against the two aligned untreated outputs. Response measures error in their half-difference against the imposed half-difference. Both columns use the same matched source times across builds. The examples are correlated.

| Selected pairs | Supported readings | Mean absolute midpoint error, cents | Mean absolute response error, cents |
|---|---:|---:|---:|
| 336 fine | 6,381 | 0.26060 → 0.19216 | 0.51297 → 0.48814 |
| 909 larger | 17,233 | 1.02321 → 0.98489 | 2.42723 → 2.38784 |

The [four-offset, three-gain extension](controls/offsets.csv.gz) contains 1,728 inputs. The output digest changed on six controls and 48 motions across one classical guitar and one Hang. The movements retain the same arrival times, support and outcome classes. The 216 bass and 144 swelling companion controls match the previous output tables and underlying arrays.

## Direct renders and sensitivity to the reference

The [selected replay ledger](build/replay.csv.gz) covers 6,223 motions and 5,184 controls. In it, 1,446 prior movement changes and 39 prior control changes received a native four-arm comparison. All 1,485 combined-arm streams matched the standalone A9 driver byte for byte. The [other development motions](build/unchanged.csv.gz) are checked separately on the complete product. The digest key is input PCM and mode.

| Arm on 1,446 movements | Arrived | Eligible | Departed | Unresolved | Strict holds | Steps >5 c added / removed |
|---|---:|---:|---:|---:|---:|---:|
| dev16 | 1,012 | 949 | 155 | 53 | 176 | 0 / 0 |
| Current fundamental only | 1,012 | 949 | 115 | 13 | 176 | 0 / 53 |
| Fine weighting only | 1,028 | 1,009 | 133 | 53 | 220 | 0 / 0 |
| Combined dev17 | 1,028 | 1,009 | 93 | 13 | 220 | 0 / 53 |

The [350 changed movements](panels/union-changes.csv.gz) have [3,132 changed readings](evidence/all-edits.csv.gz), including 2,889 in the window. At the [53 original event samples](evidence/jumps.csv), the median absolute step falls from 8.50482 to 0.09987 cent and the largest matched dev17 step is 0.12885 cent. Over complete traces the largest step touching an edited hop across this bank is 2.232 cents. Two of the 53 movements still contain pre-existing steps above 5 cents elsewhere, with maximum 6.406 cents. The event criterion is time-matched. It does not imply that every step in those recordings is below 5 cents. See [full-trace arm metrics](evidence/arms.csv.gz), [matched window samples](evidence/window.csv.gz) and the [dev16 input observer](evidence/observer.csv.gz).

In [5,184 stationary controls](controls/untreated.csv.gz), 18 streams from one classical guitar change on 213 callbacks. The largest change is 0.600 cent. With 93,428 supported readings, steps over 1 cent stay at 5,883, one-hop retreats over 1 / 3 / 5 cents at 373 / 87 / 25, and absolute travel decreases from 28,167.89 to 28,149.46 cents. On just the changed readings, absolute error to the aligned first-partial proxy sums to 103.66 → 88.94 cents. This partial estimate is a diagnostic reference.

The [cross-comparison](evidence/controls.csv.gz) includes 650 movements with a changed control and an unchanged historical motion. Denominators can change materially. With both outputs measured against dev16's guide, 38 fewer arrivals and 36 fewer holds are visible. With the frozen dev15 guide and dev17's guide, both changes reverse sign. The fixed dev15 reference is retained for the main comparison.

| Matched guide on 2,096 selected motions | Arrivals | Eligible | Departures | Unresolved | Holds |
|---|---:|---:|---:|---:|---:|
| dev15 | 1,357 → 1,373 | 1,294 → 1,354 | 170 → 108 | 67 → 27 | 234 → 278 |
| dev16 | 1,487 → 1,449 | 1,409 → 1,336 | 274 → 251 | 69 → 29 | 242 → 206 |
| dev17 | 1,394 → 1,406 | 1,335 → 1,390 | 199 → 134 | 71 → 31 | 234 → 280 |

## Six sizes crossed with all nine starts

The [full matrix](panels/matrix-summary.csv) has 96 recordings × 6 magnitudes × 2 signs × 5 paths × 3 settings × 9 fractional starts. Each recording contributes 1,620 conditions. All 2,775,245 valid window readings remain supported. These sets overlap the original study.

| Panel | Movements | Departures | Unresolved | Strict holds |
|---|---:|---:|---:|---:|
| Full crossed matrix | 155,520 | 14,653 → 14,591 | 6,439 → 6,399 | 29,779 → 29,823 |
| Both builds eligible | 89,793 | 14,653 → 14,575 | 6,439 → 6,399 | 29,779 → 29,815 |
| Downward | 77,760 | 7,232 → 7,164 | 3,416 → 3,376 | 15,182 → 15,222 |
| Upward | 77,760 | 7,421 → 7,427 | 3,023 → 3,023 | 14,597 → 14,601 |
| Fine, both directions | 51,840 | 6,382 → 6,360 | 1,094 → 1,094 | 8,052 → 8,096 |
| Newly crossed conditions alone | 112,176 | 10,855 → 10,855 | 4,860 → 4,860 | 22,124 → 22,124 |

Overall arrivals move from 93,539 to 93,555. Eligibility increases from 89,793 to 89,853. Among common arrivals, the median is unchanged at 254 ms. Fifty arrivals are earlier, but six downward classical guitar cases are 71.43–119.05 ms later. All 16 new arrivals subsequently depart. Sustained failures over 5 cents fall from 1,303 to 1,263. The [changed outcomes](panels/outcome-changes.csv.gz) give signed transitions including both earlier and later arrivals.

Every one of the [112,176 additional input rows](panels/additional.csv.gz) was rendered on dev16. There were 601 actual root publications across 127 streams. The production dev17 driver directly checked 1,544 inputs, including all 127 positives and a negative audit. The remaining 110,632 had zero successful dev16 root publications and identical entry logic, as detailed in the replay guide. The 19 changed streams include 11 piano and eight Hang movements. They differ at 21 callbacks, with no added or removed step above 5 cents. In the compressed CSV a stream17 value of = means that the entire output digest and any omitted paired metrics equal dev16. The original 43,344 conditions can be reconstructed by overlaying the dev17 union changes on the frozen dev16 tables.

The [source-level resampling](panels/cluster-summary.csv) draws 96 recordings with replacement in 10,000 paired replicates, with all settings attached. The 95% percentile intervals for changes in counts include zero, at −164 to 0 for departures and −120 to 0 for unresolved. All unresolved gains disappear after excluding plk_han_064_013. Excluding it leaves 22 fewer departures, all from plk_cg_058_014. All 44 additional holds came from this guitar. These are descriptive uncertainty checks on selected recordings. No overall population improvement is established.

## Independent evaluation

The [120-recording study](confirmation/README.md) uses distinct upstream recordings outside the 96 and previous 48. The 38,880 movements and 1,296 controls have unchanged classifications. Both builds have 18,072 arrivals, 17,554 eligible movements, 3,007 departures, 1,126 unresolved, 98 sustained misses above 5 cents and 6,174 strict holds. Thirty movement streams differ over 48 callbacks on three Hang recordings. All 30 lacked arrival in both builds. The mean absolute error rises from 1.1183013 to 1.1183099 cents. The [three adverse in-window movements](confirmation/rejected/initial/adverse.csv.gz) include an upward 0.75-cent movement with mean error rising from 0.474 to 0.652 cent. The other 27 changes occur outside the window.

A9 was frozen before checking these outcomes. During A8 verification only the replay and edit counts for the first three sources were seen. The separate component boundary test motivated the amendment. Analysis on the remaining 117 files gives 2,955 departures and 1,126 unresolved in both builds. The exclusion of 15 previously used duet or off-grid files is tabulated separately. The native candidate was run on all 199 publication-positive streams and a prespecified audit giving 905 distinct direct checks. The other 39,271 inputs use zero-publication exclusion.

On the previous 48 recordings, 1,440 motions retain 782 arrivals, 752 eligible, 122 departures, 34 unresolved and 627 final triples. One previously lost Hang hold returns, giving 247 → 248. The −2.4-cent through-dip case arrives at 201.09 ms instead of 320.14 ms. All 216 harmonica interruption streams match. In 72 shifted component trials there are 95 → 23 single steps above 5 cents. The remaining 23 occur in the measured candidate itself. They are separate from both the natural Hang events and the repeated 7.99 / 8.01 crossing intervention.

On the original-speed tail panel, 112 of 163 supported endpoint triples are inside at 900 ms. Full 1,200 ms tails at original speed were unavailable. The explicitly retimed panel gives 95 of 162 at 1,200 ms. Neither comparison changed. In the separate 480 known-frequency tests the two builds are byte-identical, including 48,480 callbacks. The strict 900 ms and 1,200 ms results remain only 66 / 468 and 74 / 472 respectively. Equivalence does not resolve this accuracy limit.

## Existing regression and delivery checks

The [main regression report](regression/README.md) distinguishes direct A9 and retained evidence. The later [direct follow-up](supplement/README.md) covers the 864 unisons and 93 field traces on A9. These supersede the corresponding retained rows of the earlier coverage table. The [precision note](../../tests/v0.1.1-dev17/precision/README.md) describes why a historical digest alone cannot prove the absence of every rounded, internally accepted update.

- Across 69,390 natural starts on 3,247 clips and 71 labels, the 60,126 nominal and 9,090 / 10,944 high-register locks are unchanged. The 366 direct replays include all previously changed streams, instrument controls and targeted starts. The other 69,024 use retained output evidence. Of 24,693 auxiliary trials, 2,967 were directly refreshed. The natural bank changes 24 displayed callbacks on 16 starts from nine recordings, by at most 0.418 cent. No change appears in detection, targets or the strobe streams.
- At 0.25 cent, four earlier directional matches on plk_han_072_042 become flat at the nearest alignment. With the 1.5-hop delay the same four retain their previous classification. The previously failed −2-cent off-grid attack still misses and the +2-cent midpoint survives. The one-hop retreat counts above 1 / 3 / 5 cents remain 16,500 / 3,153 / 973 across 2,350,058 windows. Smaller reversals and opposing travel are detailed in the regression tables.
- The same 217 / 288 reversals and 513 / 1,152 continuous halfway events meet 240 ms, with medians 110.08 and 168.54 ms. All matched event times are preserved. The six delayed post-turn arrivals in the crossed bank use a different protocol.
- The 9,694 interference conditions combine 864 direct A9 unisons and 8,830 comparisons based on previous evidence. The 288 fixed-shape unisons retain 524 late steps over 1 cent and 533 near dips. Counts refer to events. They can exceed the number of conditions.
- ASan and UBSan passed [36 smoke tests](build/sanitizer.log) on 2,736 frames with leak detection disabled. The [targeted routing check](build/sanitized-final.csv) covers 30 inputs, six routes and 11,628 callbacks. Every sanitizer result matched the optimized A9 result. Microphone, split and reset paths agreed. Pickup, locked and preset outputs matched dev16.
- The [Android record](build/android/README.md) covers Debug, unsigned Release APK and AAB, three ABIs, JNI, WebView assets, release history, archive alignment, ELF checks and bundle validation. The debug artifact uses a temporary development signature. No device install, live microphone, Android latency, thermal or battery measurements were made.
- The [offline viewer check](build/viewer.log) ran its actual JavaScript on 1,446 trajectories at three simulated plot widths. Two SVG sizes were also rendered and inspected separately. The local Chromium launcher lacked its browser binary. A full browser layout pass is still open.

- The final [host run](build/host.log) passed 20 / 20 suites, with 250 checks passed and none failed. All 19 [optional fixture checks](build/optional-a9.csv) remained disabled. The 93 private runs cover different test inputs, with 81 primary and 12 older variations on 15 recordings. Their 492,077 callbacks matched dev16. They cannot substitute for missing suite fixtures. The portable debug and optimized transition outputs had identical digests. A8's earlier concurrent timing failure is retained in the trials folder.
- Seven [timing scenarios](build/timing-pooled.csv) were measured in three alternating blocks, giving 18 samples per scenario per build. The first [six-sample block](build/timing.csv) was noisy. Taking all runs together, median host thread occupancy rises by 0.328 percentage point for modulation, 0.323 for treble and 0.165 for cycling. The other four medians decrease, with considerable run-to-run variation. These are short host measurements. They establish neither a speedup nor a device budget.
- Two auxiliary confirmation wrappers returned a command error after their output steps while their launch script was being revised. The A8 export was repeated from the preserved native rows, then checked against the initial export. The A9 tables, identities, counts, files and checksums passed independent validation. The A8 comparison is separate from the final results.

## Decision

Keep dev17 as a development build. The display improvement is measurable on two specific recordings. The full repeat panel and the independent recordings do not support a general claim. Revisit early estimator divergence and timing before expanding the correction. Keep the stricter fine terminal target, upward departures, six slower arrivals and the three independent adverse trials visible in the next comparison. Review [source, APK and viewer hashes](build/deliverables.sha256) before using the package.
