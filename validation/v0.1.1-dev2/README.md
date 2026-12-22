# Instrument Tuner 110 · MONO response in 0.1.1-dev2

[Explore 738 short movements](index.html) · [Implementation and experiments](../../docs/v0.1.1-dev2/DEVELOPMENT.md) · [Rebuild and replay](../../tests/v0.1.1-dev2/README.md) · [dev1 baseline](../v0.1.1-dev1/README.md)

This development build recovers part of the lag on sustained automatic microphone tuning. The largest gains occur when the prior pitch is still displayed as a clear reversal ends. They are much smaller on the broad instrument panels. Stationary beats, individual note decisions and first-lock times stayed unchanged on the archived comparisons. Slow vibrato can produce a less steady sequence of MONO readings. The piano, kalimba and chromaharp field recordings showed no response change. This is a host comparison against dev1, which shares the closed-test 0.1.0 core.

## Reaching and keeping a pitch

An arrival needs three successive readings in the strict band. A hold requires at least 90% of the scheduled endpoint window and the last three readings in tolerance. The strict band is one quarter of the imposed displacement, capped at one cent. A half-cent turn therefore needs ±0.125 cent. The five-cent column uses the same retention rule. Unsupported and missing cases stay in the denominators. A stricter hold score is a different measure from finding the right note.

The reference is the imposed change relative to a matched stationary recording, or the programmed oscillator for generated controls. Endpoint windows and signal levels differ across tests. The detailed reports include separate spectral checks, input identities, reference coverage and per-recording results. In the direct tests, gain preprocessing is bypassed while the engine still uses the microphone profile. Do not sum panels or interpret repeated profiles and start positions as independent musicians.

| Movement | Trials | Strict arrival, dev1 → dev2 | Strict hold, dev1 → dev2 | ±5 cents held, dev1 → dev2 |
|---|---:|---:|---:|---:|
| [Recorded short](short/README.md) | 738 | 394 → 400 | 82 → 91 | 211 → 220 |
| [Recorded long](motion/README.md) | 1,440 | 856 → 856 | 231 → 235 | 874 → 877 |
| Generated long | 540 | 531 → 531 | 340 → 341 | 514 → 514 |
| Off-grid, regular | 1,536 | 797 → 799 | 198 → 198 | 608 → 609 |
| Off-grid, late | 384 | 92 → 92 | 38 → 38 | 103 → 103 |
| [Reversals on 96 recordings](reversals/README.md) | 2,880 | 1,024 → 1,028 | 219 → 222 | 1,058 → 1,061 |
| Extra start positions | 768 | 293 → 293 | 1 → 1 | 89 → 89 |
| Same 96, direct historical curve | 384 | 159 → 180 | 46 → 56 | 135 → 159 |
| Separate 24, broad reversals | 720 | 290 → 293 | 49 → 54 | 255 → 259 |
| Same 24, direct historical curve | 96 | 39 → 45 | 12 → 19 | 36 → 38 |
| Three known problem recordings | 108 | 87 → 108 | 21 → 86 | 53 → 100 |

### Where the change helped

- Of the 394 shared arrivals on the short panel, 17 were earlier, none later, and the median paired time shift was zero. Including new arrivals, the conditional median moved from 223.81 to 218.10 ms. Late readings outside five cents fell from 1,787 to 1,712. The [short report](short/README.md) separates the older 0.0.17 losses from unrelated new passes. One of four strict losses and three of four five-cent losses were recovered. The three strict harmonica losses and one five-cent flute loss remain.
- The reversal panels had 107 earlier shared arrivals and no later shared arrivals under the fixed reference. No previous strict or five-cent hold was lost in the table. The original three recordings alone contributed 65 earlier arrivals. These are repeated tests of hand chimes B♭4, bagpipe G4 and soprano recorder C7, with nine alignments, two directions and two modes. Their improvement does not estimate performance across instruments.
- The primary reversal gain of three five-cent holds came from one recording. The direct curve produced 24 gains across 13 recordings. Long improvements were concentrated on two saxophones. The new 24-source set was selected before the P10 run and replayed on the final revision. The same material was seen during final confirmation. The [reversal record](reversals/README.md) shows which other recordings were used in diagnosis.
- The [native field panel](motion/field-streams.csv) had 81 identical streams and 405,906 callbacks from one piano, one kalimba and one chromaharp recording. All 51 protections passed. The 13 supported chromaharp turns held in 190 of 351 repeated observations in either build. There is no measured improvement on these hand adjustments. Their exact tuning trajectories are unknown.

### What still needs work

The arrival and hold tests measure different events. On the Iowa E3 piano with a fast 20-cent descent, two Strong profiles reached the strict band in 172 instead of 410 ms, then briefly left it. Peak paired error during that departure was about 2.45 cents. Three new strict departures on the 384 direct reversals and two after new off-grid arrivals also remain. Against an independent spectral estimate, a trumpet B♭4 arrival was about 24 ms later. A controlled recording cannot provide a perfect pitch label during vibrato or decay.

During 29 investigated long and off-grid corrections, 26 had enough subsequent observations to test transfer back to the unmodified tracker. None of those 26 jumped backward over five cents. The organ, bass recorder and clarinet clips that ended during a correction do not establish later stability. The [motion report](motion/README.md) separates these from successful releases.

## Instrument coverage and detection

[Natural recordings, shifted analysis starts and decay](bank/README.md) · [Frame classification changes](bank/bank-pairs.csv) · [Detailed pitch differences](bank/local-summary.csv) · [Control digests](bank/control-hashes.csv)

The bank covers 52 instrument kinds and spans bowed and plucked strings, brass, woodwinds, free reeds, organs, pianos and pitched percussion. The 3,247 clips represent 2,577 distinct upstream sources. Ten conditions at the native start produce 32,470 trials. A lock is three successive readings within 50 cents of the catalog note. A wrong run is three successive voiced readings outside that band. An octave run is a subset of wrong runs. Locks and wrong runs can occur in the same trial.

| At the original start | dev1 | dev2 |
|---|---:|---:|
| Correct lock | 28,309 | 28,309 |
| No lock, including blanks | 4,161 | 4,161 |
| No detection anywhere | 2,761 | 2,761 |
| Wrong run | 2,099 | 2,099 |
| Single or double octave run | 857 | 857 |
| C6–B6 locks out of 3,430 | 2,989 | 2,989 |
| C7–C8 locks out of 1,770 | 1,240 | 1,240 |
| First lock p50 / p90, ms | 166.67 / 238.83 | 166.67 / 238.83 |

Across 69,390 trials including additional alignments and 3,416,735 callbacks, the catalog classifications and first-lock times matched. The auxiliary panels cover 24,693 trials, including range, transposed bass, profiles, level, tail and overlap checks. The 6,240 level comparisons matched exactly. These results protect prior performance. The supported decay review still has 306 blank runs on 86 clips and 37 upper runs on 16 clips. There is no acquisition, decay or octave-selection fix in this build.

### Why identical classifications can still feel different

Only 65 natural streams from 21 clips changed their reported frequency, at 229 positions. On the 205 with a supported local spectral guide, 148 moved closer and 57 moved farther at callback time. Median absolute error on that selected subset moved from 5.09 to 2.45 cents. The guide is derived from the source and can vary with the analysis window.

Four additional local excursions exceeded the interval between the before and after readings by more than five cents. They came from recorder A4, violin D7 twice, and bass flute D♯4. These are excursions relative to the two surrounding outputs. They need not be errors against the moving physical pitch. Shorter spectra show that the first three runs improved on average, but the descending bass flute crest had a two-callback mean absolute error of 8.32 cents, up from 3.56. Review instrument-specific detail in the [bank report](bank/README.md).

## Beating, continuity and display

- [Stationary beats](beats/README.md) retained every native reading in 792 fixed streams. Sustained excursions remained at 37 of 660 stationary groups, including 30 of 655 eligible groups in the narrower minimum comparison. Solitary moving tones gained 12 strict holds out of 264. Coordinated movements retained 466 matched five-cent holds out of 924. These results show no additional stationary errors and no improvement in the coordinated hold count.
- [Continuity](continuity/README.md) covers 612 probes and 144 additional interruptions during an active correction. The latter retained all reacquisition outcomes and timings. When a generated ±17-cent pitch oscillated slowly, adjacent reported steps over five cents increased from 246 to 289. Error relative to the window center improved more than at callback time. Faster vibrato, fixed targets, presets and pickup controls were unchanged.
- Four native harmonic tracks matched on all 207,120 beat callbacks and on all 4,580 checked callbacks from the changed bank streams. The modeled 60 and 120 Hz display integrations on the changed beat examples retained the first ring and visible Basic rings. Some Pro upper rings temporarily used a different speed when a partial dropped out and during subsequent smoothing. This was a simulation of the app code, without a physical display.

## Reproducibility

[Source inventory](build/dev2.sha256) · [External inputs](build/inputs.sha256) · [Native build](build/build.json) · [Pilot decisions](pilots/README.md) · [Source check](../../tests/v0.1.1-dev2/verify_scope.py)

The accepted build is P13. A clean compile reproduced the same host archive. Full P13 captures include the short, beating, continuity, auxiliary and 24-source confirmation panels. For the large natural, motion and other reversal panels, a complete earlier P10 capture was followed by final-build replays of every stream that differed from dev1, with additional fresh controls. Unaffected complete traces were reused where the [first-use argument](pilots/README.md) applies. The proof relies on native pitch identities from reset. It does not infer identical output from pass counts. Fresh final-only runners are included. The archive contains no private audio, decoded clips or compiled test programs.

The dev1 host libraries in the input inventory use different archive layouts. All 29 underlying object files matched by hash. The historical reference_sources_match flag in the native build metadata refers to 0.0.6. It is expected to be false.

## Build checks and limits

[App integrity](build/app.log) · [Source archive hash](build/package.sha256) · [Portable object comparison](build/dev1-objects.csv) · [Debug observer](build/debug.log) · [Sanitizer](build/sanitize.log) · [Host checks](build/host.log) · [Gradle attempt](build/gradle.log)

The app contains 93 files, seven changed from dev1. Two set the development name and five implement the MONO update. The in-app history still contains the one closed-test line. The app archive retains the local Windows SDK path and original ignore rules. The Dev archive contains the tests, historical validation and current results.

GCC 14.2 compiled the 29 portable sources with C++17 and warnings treated as errors. The debug observer build linked successfully and matched all 36 transition traces. The daily checks passed 259 guarded tests. Another 56 observations are diagnostic. The range, isolation, guide tone, frame and daily tables are identical to dev1. An AddressSanitizer and UndefinedBehaviorSanitizer run passed 2,736 callbacks over 36 representative cases. Leak detection was disabled because the host process supervisor prevented the leak checker from starting.

Node checked app version display, both languages, fallback, navigation, scroll declarations and the trace viewer's filtering and scoring. No local browser executable was available for visual validation. The portable JNI checks cover pre-gain and frame serialization. There is no Android SDK or NDK here, and the Gradle 9.6.0 download failed before configuration. There was no APK or AAB, phone launch, recorded screen measurement, device thermal test or upload to Google Play.

The [final run](build/suites.json) passed all 20 historical suites, with 250 checks passed, zero failures and 19 optional fixture checks skipped. The historical runner used its no-fixtures setting. The real instrument and field panels above were exercised separately. On the P10 trial under concurrent playback, [one wall-clock check](build/sidecar-concurrent.log) exceeded its limit. The final single-job runner executed the timing suite after the other playback workers finished. The original [timing test](build/sidecar.log) passed unchanged with 0.75% idle, 9.49% bass and middle, 8.75% mixed and 10.81% sustained treble. These percentages represent elapsed processing time divided by audio duration on the host. They cannot estimate battery use on a phone.
