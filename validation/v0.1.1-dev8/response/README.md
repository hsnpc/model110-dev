# Response, recovery and callback position

[Main report](../README.md) · [Interactive traces](../index.html) · [Long turns](primary-summary.csv) · [Shifted clocks](offset-summary.csv) · [Changes around each stop](window-deltas.csv)

## Reproducing the two regressions

| Test and error measure | Dev6 | Dev7 | Dev8 |
|---|---:|---:|---:|
| Harp F4, original follow-up, over 5 c while moving, 462 readings | 374 | 375 | 374 |
| Harp F4, all 27 starts, over 5 c while moving, 1,500 readings | 1,213 | 1,214 | 1,213 |
| Ocarina A5 vibrato, nine starts, over 5 c, 1,755 readings | 1,503 | 1,511 | 1,503 |
| Ocarina A5 vibrato, 18 more starts, over 5 c, 3,513 readings | 3,030 | 3,052 | 3,030 |
| Soprano saxophone, over 5 c in first 100 ms after a reversal, 678 readings | 614 | 556 | 556 |
| Ocarina C♯5, over 1 c near the original guide time, 54 readings | 42 | 40 | 40 |

The original and expanded harp rows overlap. The two ocarina notes use different stimuli, reference curves, sample rates and tolerances. The [focus panel](../safety/README.md) and [vibrato sweep](../transfer/README.md) give the full denominators. The [harp](harp-examples.csv) and [ocarina](ocarina-examples.csv) chart examples were independently replayed from PCM with output hashes checked against those panels.

**Harp.** The changed Standard F4 readings were 194 and 170 ms before the end of a reversal. Absolute errors against the paired control changed from 3.75 to 1.08 cents and 6.14 to 3.77 cents. Only the second crossed five cents. Both changed readings match dev6. The early window after the stop is still difficult. All 678 paired readings there exceed five cents in dev8. A count of moving readings is distinct from the time required to settle.

**Ocarina.** The stationary vibrato correction affects 48 readings of A5 across the 27 alignments. There are fewer absolute steps over five cents on the original nine starts, 117 to 108. Relative to the moving trajectory there are three more steps with residual over five cents, 463 to 466. Delaying that reference by 1.5 callbacks changes the error count from 1,395 to 1,397. These effects reflect timing as well as accuracy. The plain turn and turn combined with vibrato matched dev7. On a different C♯5 source the 48 kHz timing measure retains the dev7 improvement over dev6. Its single-reading stability is evaluated separately in the [bank](../bank/README.md).

**Saxophone.** The original nine positions give 184, 205, 184 and 184 errors above five cents among 228 readings for dev5 through dev8. The dev8 mean absolute error on that clock remains at 10.486 cents. The 27-position extension uses the matched dry guide. It keeps the strict hold count of 141 out of 162.

## Timings across instruments

The [1,440 primary trajectories](primary.csv) show equal arrival times on all 856 shared arrivals. Median arrival is 266.664 ms. Out of 5,126 valid readings during the first 100 ms after a stop, both dev7 and dev8 have 1,691 above five cents. Mean error remains 5.526 cents. For 250–600 ms the mean falls from 2.1544 to 2.1510 cents across 17,794 valid readings.

## What survives a new input alignment?

The [270 paired trials](alignment.csv) cover two recordings previously improved in dev7, nine starting positions, both polarities and three settings. The guide is regenerated at every position from an untouched dev7 playback. The [summary](alignment-summary.csv) and [edited readings](alignment-frames.csv) retain the direction and starting position.

- The 54 muted horn trajectories match dev7 exactly.
- Among the 108 original-direction bass recorder trajectories, 103 were eligible and departures fell from 50 to 47. The three improvements occur on the same original pad index 4. The other eight offsets do not repeat the departure gain. The number of terminal successes rose from 42 to 50 and strict holds rose from five to seven.
- For the 108 inverted bass recorder trajectories, 95 were eligible and 23 departed in both builds. One Basic reading worsened by 0.16 cents without changing the hold or departure classification.

These comparisons reuse recordings that informed the change. The [independent schedules and added sources](../transfer/README.md) show the limits of transfer to different performers and timings.

## Testing the revised rule on other harmonicas

The [original 27-offset check](../safety/diagnostic/harmonica-summary.csv) informed the final condition. A separate test uses all 14 remaining chromatic harmonica clips in the catalog. Each source was replayed at offsets of 0, 350 and 700 samples at 44.1 kHz in three modes. The first turn reached ±20 cents from 250 to 440 ms, paused to 580 ms, and reversed to ∓12 cents by 800 ms. The [matched dry controls](other-reeds.csv) supply a fixed dev7 reference at the mapped source time.

- [Across the 14 other clips](other-reeds-summary.csv), 126 dry controls and 251 of 252 moving streams matched dev7 byte for byte. The remaining Standard stream added one reading over five cents on the first downward leg. Total errors over five cents rose from 5,139 to 5,140 among 8,859 paired readings. Missing readings stayed at two. The two 100 ms windows immediately after the stops had identical results.
- The second-stage check repeats the same descending-first motion on the two other C6 excerpts at [27 input alignments](reed-phases-trials.csv). These trials overlap the preceding panel. Trace identifiers end in 198e6c53 and 705f8bf4. All 81 streams on the latter matched dev7. On the former, the midpoint crossing was a single callback slower in ten of 81 cases, four in Standard, three in Pro Strong and three in Basic. The median delay rose from 217.61 to 220.26 ms. The ten delayed crossings each cost 23.81 ms.
- In the [summary](reed-phases-summary.csv) the count over five cents rose from 1,498 to 1,508 on 2,892 paired readings for 198e6c53. The independent spectral estimate also counted seven more over five cents among 2,760 supported readings. Both settings of the comparison retained 341 and 31 errors respectively in the first and last 100 ms plateaus under the matched control. The [changed readings](reed-phases-differences.csv) include a Standard observation at 571.43 ms. The error rose from 0.61 to 16.32 cents. That time lies past the first 100 ms window and just before the direction changes at 580 ms.

The revised rule prevents the earlier loss on the discovery clip. A distinct loss remains on another recording of the same note. The absolute results reflect the specific playbacks, and the count of ten late crossings has one underlying source. A less selective stop decision needs another attack and beat assessment before adoption.
