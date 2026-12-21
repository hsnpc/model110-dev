# Tuning reference and off-grid sensitivity

Changes run from v0.0.15 to v0.0.16. Each profile uses 1,548 grid conditions and 144 additional mains-line probes. The [method and commands](../../../tests/release16/grid/README.md) explain the input set and the conditional error metrics. Tests run on the Linux MONO host driver with a simulated microphone gain stage.

## Acquisition

| Three correct frames in the first 500 ms | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Recorded renditions / 456 | 395 → 395 | 393 → 393 | 393 → 393 |
| Fine shifts / 80 | 68 → 68 | 66 → 66 | 66 → 66 |
| Half-step boundary / 112 | 99 → 99 | 99 → 99 | 99 → 99 |
| Random offsets / 96 | 83 → 83 | 84 → 84 | 84 → 84 |
| Synthetic controls / 172 | 167 → 172 | 167 → 172 | 167 → 172 |
| Synthetic boundary / 56 | 55 → 56 | 55 → 56 | 55 → 56 |
| Recorded trials with three wrong readings / 456 | 41 → 41 | 37 → 37 | 37 → 37 |
| Recorded trials with no output / 456 | 14 → 14 | 16 → 16 | 16 → 16 |

| Paired changes | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Recorded gains / losses | 0 / 0 | 0 / 0 | 0 / 0 |
| Recorded earlier / later third readings | 5 / 0 | 4 / 0 | 4 / 0 |
| Recorded new / removed 3-frame error flags | 0 / 0 | 0 / 0 | 0 / 0 |
| Synthetic gains / losses | 5 / 0 | 5 / 0 | 5 / 0 |

The 456 recorded trials use 24 sources, three per instrument family. The fine, boundary and random panels overlap the recorded total. A label disagreement may describe actual registration or ringing. In particular, the two loud pipe-organ clips have physical energy at half the nominal frequency. The C6 clip has a component at half the nominal key only 0.7 dB below the strongest peak at 150–500 ms. Treat a lower octave on those clips as ambiguous. See [short-window spectra](partial-review.csv) and [by-source counts](by_source.csv).

### Transpositions by family

| Recorded acquisitions / 57 per family | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Bowed | 38 → 38 | 38 → 38 | 38 → 38 |
| Brass | 57 → 57 | 57 → 57 | 57 → 57 |
| Free reed | 57 → 57 | 57 → 57 | 57 → 57 |
| Organ | 23 → 23 | 23 → 23 | 23 → 23 |
| Piano | 57 → 57 | 57 → 57 | 57 → 57 |
| Pitched percussion | 49 → 49 | 49 → 49 | 49 → 49 |
| Plucked | 57 → 57 | 55 → 55 | 55 → 55 |
| Woodwind | 57 → 57 | 57 → 57 | 57 → 57 |

## Matched pitch precision

| Conditional errors in cents | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Recorded trials with a late estimate / 456 | 404 → 404 | 399 → 400 | 398 → 400 |
| Median absolute deviation from the guide | 1.037981 → 1.029044 | 1.130245 → 1.12488 | 1.128536 → 1.124891 |
| 90th percentile of absolute guide error | 3.241478 → 3.241478 | 3.671915 → 3.665073 | 3.73091 → 3.62414 |
| Median shift error vs on-grid sibling | 0.438681 → 0.438681 | 0.519677 → 0.519548 | 0.538959 → 0.538959 |
| Synthetic trials with a late estimate / 172 | 167 → 172 | 167 → 172 | 167 → 172 |
| Synthetic median absolute error | 0.085057 → 0.087901 | 0.08988 → 0.091277 | 0.087833 → 0.088034 |
| Synthetic 90th percentile of absolute error | 0.353767 → 0.389267 | 0.427425 → 0.467504 | 0.427425 → 0.467504 |

| Same measurable trials in both versions | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Common recorded estimates | 404 | 399 | 398 |
| Recorded absolute error p50 | 1.037981 → 1.029044 | 1.130245 → 1.126807 | 1.128536 → 1.128536 |
| Recorded absolute error p90 | 3.241478 → 3.241478 | 3.671915 → 3.671915 | 3.73091 → 3.646931 |
| Recorded improvements / regressions over 1 cent | 0 / 0 | 1 / 0 | 1 / 0 |
| Common synthetic estimates | 167 | 167 | 167 |
| Synthetic absolute error p50 | 0.085057 → 0.085057 | 0.08988 → 0.08988 | 0.087833 → 0.087833 |
| Synthetic absolute error p90 | 0.353767 → 0.353767 | 0.427425 → 0.427425 | 0.427425 → 0.427425 |

Each trial contributes its median signed error in the 200–500 ms interval, provided there are at least three matching frames. The shift error compares that quantity with its on-grid sibling. The measurable population can change between versions. Real instruments have pitch drift. In the [render audit](render-audit.csv) the median absolute difference between the remeasured first line and the intended guide was 0.207 cents for recordings and 0.000076 cents for synthetic signals.

## Holding the audio fixed

| Compared with the same PCM at A4 = 440 Hz | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Changed correct / blank / wrong paths per 896 pairs | 8 → 8 | 2 → 2 | 2 → 2 |
| Changed voiced status per 18,816 frames | 2 → 2 | 2 → 2 | 2 → 2 |
| Both voiced | 12772 → 12872 | 11418 → 11518 | 11418 → 11518 |
| Both voiced and over 1 cent apart | 2412 → 2504 | 2070 → 2162 | 2043 → 2135 |
| Both voiced and over 5 cents apart | 236 → 258 | 173 → 195 | 154 → 176 |
| Maximum difference in cents | 1202.77227 → 1202.77227 | 1198.622432 → 1198.622432 | 1198.622432 → 1198.622432 |
| Both within 50 cents of the guide | 10652 → 10752 | 9238 → 9338 | 9238 → 9338 |
| Both matched and over 1 cent apart | 1942 → 2034 | 1564 → 1656 | 1563 → 1655 |
| Both matched and over 5 cents apart | 156 → 178 | 118 → 140 | 118 → 140 |
| Largest difference on matched frames in cents | 21.551585 → 21.551585 | 21.550807 → 21.550807 | 21.551816 → 21.551816 |

Only A4 changes. Every integer from 390 to 490 is tested for one source in each family, with seven settings for the other sources. The target label may change by design. The frequency and voicing comparisons only use measured outputs. Published frequency still depends on reference in some cases. One source can contribute 100 pairs.

The only held-panel frequency changes from v0.0.15 are at one previously blank frame 238.095 ms into the E5 water-glass excerpt. That frame now matches under all 101 reference settings in every profile. Of the 100 extra pairs per profile, 22 differ by more than five cents from their 440 Hz run, with a maximum of 10.19 cents. Every measured frequency already present in the baseline held panel is unchanged. The largest discrepancies near 1,200 cents are from the two organ registrations and predate this release.

## Line-related rejection

| Additional checks following five blank synthetic trials | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Harmonic acquisitions / 44 | 14 → 44 | 19 → 44 | 19 → 44 |
| Sine acquisitions / 44 | 26 → 40 | 26 → 40 | 26 → 40 |
| Resampled recording acquisitions / 32 | 27 → 27 | 27 → 27 | 27 → 27 |
| Recordings with three wrong readings / 32 | 2 → 2 | 2 → 2 | 2 → 2 |
| Interference with three voiced readings / 24 | 4 → 7 | 4 → 7 | 4 → 7 |

The three new interference flags per profile were 100 Hz at both sample rates and 120 Hz at 44.1 kHz, all in the richer rectified model. The original 50 or 60 Hz component was absent. Four of 44 pure sine cases remain undetected.

These targeted models are exploratory. A rectified signal with strong 100 or 120 Hz energy and two or more harmonics can be indistinguishable from an intentional played note. See [path changes](line-path-changes.csv) for the exact interference and musical cases.

## Isolated HMM pilot

A host-only v0.0.15 variant used fixed chromatic state bins based on A4 = 440 Hz. It changed 505 of 4,644 measured Hz streams. It had no net or individual stable gains or losses, but three Standard synthetic acquisitions slowed by one hop. Its reductions in large differences did not eliminate reference-dependent tracking. The pilot was left out of the release.

| v0.0.15 → fixed-bin pilot | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Changed paths per 896 pairs | 8 → 8 | 2 → 2 | 2 → 2 |
| Both voiced and over 5 cents apart | 236 → 143 | 173 → 136 | 154 → 117 |
| Median within-trial absolute deviation in cents | 0.701213 → 0.842861 | 0.345433 → 0.34809 | 0.345433 → 0.34809 |

[Baseline](v015-summary.csv) · [Release](v016-summary.csv) · [Paired transitions](paired.csv) · [Fixed-bin pilot](pilot-hmm-paired.csv)
