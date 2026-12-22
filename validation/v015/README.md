# MODEL 110 v0.0.15 · MONO validation

[Open the piano comparison](piano/index.html) · [Engineering changes](../../docs/v015/RELEASE.md) · [Original milestones](../../docs/v015/PLAN.md) · [Replay and verification](../../tests/release15/README.md) · [Host scope and timing](host/README.md)

The release recovers more short C7–C8 changes and some very quiet high attacks under Strong suppression. It also keeps the lower note through simple second-partial swells and releases one verified flute octave earlier. The main remaining tradeoffs are brief returns to a ringing note, occasional missed repeated C8s and weaker coverage of upper strobe bands on corrected frames. Host replay cannot establish what the phone displayed.

## Acquisition in the main performance

The following paired readings come from one digital piano performance. A hit requires three consecutive native outputs within 50 cents of a stretch-aware guide before the next attack or 500 ms, whichever comes first. Sample offsets shift the analysis grid. The 234 upper trials per profile represent 26 played notes, each tested nine times. Columns show v0.0.14 → v0.0.15. The two Strong configurations share their signal and differ in gate floor. They are reported separately.

| Test | Pro Standard −66 dBFS | Pro Strong −66 dBFS | Basic Strong −68 dBFS |
|---|---:|---:|---:|
| C7–C8 timely / 234 | 84 → 103 | 105 → 131 | 105 → 131 |
| C7–C8 strict misses / 234 | 150 → 131 | 129 → 103 | 129 → 103 |
| Three other readings in a row / 234 | 44 → 35 | 62 → 37 | 62 → 37 |
| Return to prior pitch after three matches / 234 | 3 → 4 | 1 → 5 | 1 → 5 |
| C6–B6 timely / 216 | 186 → 186 | 206 → 206 | 206 → 206 |
| Labelled quiet C8 / 27 | 16 → 16 | 0 → 10 | 0 → 10 |
| Labelled louder C8 / 36 | 34 → 34 | 35 → 35 | 34 → 34 |
| Exploratory additional C8 / 54 | 29 → 29 | 17 → 20 | 17 → 20 |

The main upper targets were 93, 114 and 114. Gains cover 9, 12 and 12 distinct strikes. Strict misses fell by 12.7% and 20.2% relative to the corresponding references. Three consecutive other readings exclude the target, blanks and immediately preceding note. This flag counts suspect runs and cannot measure the total number of perceived false notes. A strict miss can still have some correct readings.

* The [piano traces](piano/README.md) show no lost strict hits in the original 219 annotated attacks. On common upper hits the median fell by about 9 ms in Standard and 19 ms in Strong. The 100 ms grace measure lost one Standard and two Strong hits despite net gains. One- and two-hop wrong runs increased. In the changed upper frames, 1f was available throughout but higher harmonics were less often measurable.
* The [additional six C8s](repeats/README.md) were identified after the first comparison. Both Strong profiles gained six trials and lost three at the unpadded start. The first of the original three quiet repeats still failed at every Strong start. A trial recovered at another alignment does not guarantee recovery on the phone.
* The [instrumented subset](gates/README.md) places the additional fast-scale hits at the native output correction stage. The [43-site inventory](gates/coverage.csv) contains nine sites with a historical single-exit experiment. None has universal proof of necessity. The [discarded approach](experiments/README.md) scored more early hits but also lost previous ones and affected later bass notes.

## Generalization and octave errors

| Panel | Standard | Strong |
|---|---:|---:|
| Screened recordings / 3,191 | 3,012 → 3,012 | 2,919 → 2,919 |
| Natural C6–C8 subset / 500 | 456 → 456 | 447 → 447 |
| Transformed recordings / 5,252 | 4,687 → 4,687 | 4,421 → 4,421 |
| Constructed fast upper changes / 354 | 281 → 289 | 261 → 280 |
| Earlier acquisition panel / 232 | 183 → 184 | 180 → 181 |
| Flute octave d044, third reading in ms | 533.22 → 390.36 | 533.22 → 342.74 |

The historical two-mode tables use Strong at −68 dBFS. [Fast upper changes](range/README.md) use 69 source recordings and include Pro Strong at −66 dBFS, which rose from 262 to 281. No previously acquired transition was lost or delayed in this panel. New acquisitions came from piano, harp and struck high notes. Other profiles, arrangements and transformed siblings overlap the original instrument bank. No independent live validation set was collected for this release.

* In [octave controls](octave/README.md), upper locks on 48 simple swells and modulations fell from 48 to zero with the lower pitch retained. Genuine upper attacks stayed 24/24 and lower restrikes had zero false upper locks in 24 trials. In 36 harder equal-energy lower controls the unwanted upper locks only fell from 30 to 22. All 36 independent upper attacks survived. A perfectly aligned upper source can be indistinguishable from a growing second partial. The additional 80 recorded pairs were unchanged, with difficult wind transitions remaining.
* The [weak-note transpositions](motion/README.md) improved from 4 to 23 hits out of 45 in each Strong profile. Only 2 of 18 succeeded at A4 = 466 and 490 Hz combined. The [G♯5 overlap check](motion/ab/summary.csv) still found major failures when the lower key rang across the attack. No original upright recording was available to check the reported G♯ error directly.
* The [ambient and pickup controls](ambient/summary.csv) yielded identical output on 116 paired scenes. Background-only signals produced no voiced frames. Decaying tones passed 18/21 on MIC and 19/21 on pickup. The test of a sparse downward switch still failed on MIC. The [instrument checks](range/README.md) also cover 44.1 and 48 kHz, the band limits, attacks and 232 POLY compatibility rows. POLY recognition quality was outside this release.

## Field, tuning and beating

* All 67 protection checks passed on the [five other recordings](field/README.md). All 72 full kalimba replays matched byte for byte. On the chromaharp, 38 readings changed by over 50 cents in sections with ambiguous pitch. These changes have no verified correct label. All three main profiles retained 607/630 timely kalimba 2607 trials. The 2608 chromaharp retained 167, 157 and 161 timely turns in 225 trials. At H134 the suspect band remained at 93, 19 and 19 frames out of 1,706. The inferred guide and the unlabelled high readings in the older performances still need review. The guard for a stronger lower tine prevented an additional G4 error in Strong. Two old wrong readings remain.
* [Imposed tuning motion](motion/README.md) on 82 recordings retained 499 crossings and 384 settlements out of 738. The paired median and p90 remained 162.62 and 337.14 ms. The C7 violin crossing improved by one hop. All 198 fast 600–800 cent steps survived in each profile. Two upward semitone and nine upward octave trials still held the old pitch.
* The 546 synthetic trials retained all 73,710 frame records. In 1,474 fixed-pitch amplitude valleys per profile, neither version went blank or exceeded five cents. On the two-source test, errors beyond the physical pitch interval by more than half a cent stayed at 51 and 35 out of 513 valley frames. Peaks still reached 16.96 and 18.83 cents. The unchanged results leave beat-related false motion unresolved.

## Verification boundary

Read the [host record](host/README.md) for the timing failure and repeat measurements, low-rate stress cases, sanitizer scope and 19 disabled fixture checks. The [Android source checks](android/static.log) and [history layout checks](android/history.json) cover source metadata, the scrollable localized history and portable compilation. No Android package or hardware measurement was produced. The app-only archive includes the owner's ignored SDK path. This development kit contains numerical traces, tests and reports, without the original recordings.
