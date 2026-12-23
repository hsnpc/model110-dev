# Instrument Tuner 110 · v0.1.1-dev9 compared with dev8

[Open the offline explorer](index.html) · [Design](../../docs/v0.1.1-dev9/DEVELOPMENT.md) · [Goals](../../docs/v0.1.1-dev9/PLAN.md) · [Reproduction](../../tests/v0.1.1-dev9/README.md) · [Build checks](build/README.md)

Dev9 recovered the original C♯5 ocarina events and the delayed C6 harmonica crossings. The change in post-adjustment stability is smaller. Three fewer trials leave the tolerance band after arrival. All three replay the same double-bass adjustment. The remaining 88 departures include all five large errors. Keep the baseline and the acoustic checks together when interpreting the improvements.

## Findings against the planned targets

| Measurement | Dev8 | Dev9 | Target or comparison |
|---|---:|---:|---|
| [Ocarina](focus/README.md), isolated excursions over one cent in 2,988 triples | 54 | 26 | At most 33, met |
| [Harmonica](focus/reeds-summary.csv), late first midpoint crossings in 81 starts | 10 | 0 | Zero, met |
| [Arrival](response/primary-summary.csv), confirmed in 1,440 movements | 856 | 856 | Same trials and times |
| Median time from stop to confirmed arrival | 266.66 ms | 266.66 ms | Preserved |
| [Departures](real/departure-ledger.csv) in 811 eligible arrivals | 91 | 88 | At most 85, missed |
| Three successive errors above one cent after arrival | 39 | 36 | At most 35, missed |
| Above one cent with incomplete final recovery | 23 | 23 | At most 20, missed |
| Three successive errors above five cents after arrival | 5 | 5 | No reduction |
| Strict holds in 1,440 movements | 244 | 244 | Preserved |
| Last three in tolerance in 1,440 movements | 750 | 750 | Preserved |

The [frozen baseline](baseline/README.md) checks dev8 before applying any changes. The [movement study](real/README.md) imposes five known trajectories on 96 real recordings across eight families, with each input replayed in Pro Standard, Pro Strong and Basic. This is controlled resampling of instrument sounds. The guide follows the source clock. Arrival requires three consecutive valid readings within a quarter of the imposed adjustment, capped at one cent. Departure requires three valid misses in succession following arrival, within the original 100–600 ms scoring window after motion. Recordings, directions and profiles repeat across the studies. These rows are paired observations and should never be pooled into one count of independent players.

## Instrument coverage

The [detection bank](bank/README.md) spans 71 instrument labels, 3,247 clips and 2,577 upstream recordings. A lock is a run of three readings within 50 cents of the label. A blank start has no tracked reading in the scored region. Wrong and octave runs require three readings and may occur on a start that also locks. The two builds agree on these categories and lock timing for every start. The last two columns use the separate movement panel. Each family supplies 180 turns before filtering for eligible follow-up.

| Family | Starts | Locks, both | Blank starts, both | Eligible turns | Departures dev8 → dev9 |
|---|---:|---:|---:|---:|---:|
| Bowed strings | 11,808 | 10,546 | 771 | 69 | 13 → 10 |
| Plucked strings | 11,466 | 8,898 | 1,753 | 103 | 8 → 8 |
| Woodwinds | 15,102 | 14,568 | 252 | 141 | 27 → 27 |
| Brass | 8,352 | 7,550 | 738 | 110 | 16 → 16 |
| Piano | 11,484 | 10,314 | 891 | 114 | 2 → 2 |
| Free reeds | 1,314 | 1,300 | 0 | 113 | 22 → 22 |
| Pitched percussion | 8,406 | 5,782 | 1,446 | 33 | 0 → 0 |
| Organ | 1,458 | 1,168 | 29 | 128 | 3 → 3 |
| **Total** | **69,390** | **60,126** | **5,880** | **811** | **91 → 88** |

The [family comparison](bank/families.csv) records 4,906 starts with sustained wrong readings and 2,116 with an octave error in both builds. C6 through C8 retains 9,090 locks, 1,427 empty starts and 558 wrong runs including 198 octave runs in 10,944 starts. The [stability check](bank/stability.csv) finds 16,493 → 16,486 isolated excursions above one cent among 2,350,058 valid triples. Counts above three and five cents remain 3,153 and 973. The [24,693 auxiliary tests](bank/controls.csv) preserve their scored sequences.

## How far the gains transfer

- **Ocarina.** All seven original jumps on the C♯5 clip fall below the one-cent cutoff. In the expanded sweep, 48 kHz returns to the dev6 count of ten. At 44.1 kHz there are 16 compared with 14 in dev6. Peak excursion falls from 2.282 to 1.394 cents. The 324 alignments and input configurations share one recorded note.
- **Harmonica.** Ten delayed first crossings recover one callback each, or 23.81 ms. The 90th percentile falls from 237.90 to 228.20 ms, while the return median remains 59.57 ms. The two other C6 recordings retain their timings. In the [594 harmonic perturbations](safety/README.md) late descents fall from 90 to 79. Adjacent input pairs with unequal crossing times rise from 28 to 30 of 576. Return-window mean absolute error for the affected clip rises slightly from 5.8831 to 5.8848 cents.
- **Low notes.** The departure rate falls from 11.22% to 10.85%, a relative reduction of 3.3%. No new trial departs. The gain survives all 12 [endpoint choices](real/endpoints.csv) but disappears with a half-cent band or runs of two or five misses. The independent spectral guide gives 156 departures in 318 eligible movements in both builds. Of 43 edited readings in the unmodified low-register bank, 28 move closer to the [upper partial estimates](bank/low-summary.csv) and 15 move farther away, on horn and harpsichord. Their combined mean absolute error falls from 1.737 to 1.653 cents.
- **Unresolved movements.** Of the [remaining 88 trials](real/remaining-summary.csv), 48 recover by the end and 40 do not. The five severe departures come from two recordings, alto recorder and violin. Six priority cases on accordion E4, trumpet A♯4 and harp G1 have a consistent discrepancy with the measured partial motion across several timing assumptions. The others require more evidence before broadening the correction.

## Guard checks and limitations

[Response](response/README.md) and [beat controls](safety/README.md) preserve all 4,956 historical moving reversals and the timing of 738 short adjustments. The short-turn spectral mean absolute error rises from 8.317329 to 8.317353 cents while the fixed-guide error falls from 7.444224 to 7.444207 cents. Output is identical on all 3,792 dedicated beat controls, including the four strobe channels. Near the historical stationary minima, 162 of 11,074 adjacent pairs still exceed five cents after subtracting imposed motion.

The [transfer study](transfer/README.md) preserves 12,312 paired streams plus 144 level checks. The [off-grid study](offgrid/README.md) retains all 2,688 outputs at A4 settings from 390 through 490 Hz. The [field study](controls/README.md) matches all 405,906 callbacks across 81 replays of three private recordings. These agreements preserve existing weaknesses, including quiet harp dropouts and delayed rapid reversals.

The [build record](build/README.md) distinguishes portable host checks from Android device validation. Nineteen optional checks need missing legacy inputs. The developer archive excludes recordings. The [explorer](index.html) works offline after extraction and contains 138 paired traces, including all 91 baseline departures. Run the [integrity checker](../../tests/v0.1.1-dev9/verify_report.py) from the extracted archive to verify the stored measurements and optional source ZIP.
