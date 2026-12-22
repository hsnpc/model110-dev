# MONO validation · v0.0.17 to v0.0.18

[Interactive comparisons](index.html) · [Engineering notes](../../docs/v018/RELEASE.md) · [Pre-study](../../docs/v018/PLAN.md) · [Replay instructions](../../tests/release18/README.md)

The strongest evidence is for fewer upper-partial errors during decay. Controlled pitch movements show a smaller gain after the turn ends. Real chromaharp tuning endpoints remain unchanged. Some fine movements, note mixtures and early samples of a reversal got worse. The panels below overlap and measure different outcomes.

## Decay and note recognition

[All eight families](bank/README.md) · [Frozen upper errors](tails/README.md) · [Existing controls](controls/README.md)

| Measurement | v0.0.17 | v0.0.18 |
|---|---:|---:|
| Nominal wrong readings, out of 3,416,735 positions | 83,987 | 83,005 |
| Blanks on those same positions | 918,744 | 918,740 |
| Whole-window locks, out of 69,390 trials | 60,083 | 60,126 |
| Three correct readings within 500 ms, out of 32,470 trials | 27,820 | 27,835 |
| Wrong readings at 500–1,000 ms on 626,640 primary positions | 10,806 | 10,432 |
| Blanks at the same positions | 110,150 | 110,143 |
| Upper readings in the 60 original error windows | 774 | 439 |
| Persistent upper windows | 60 | 42 |
| Persistent upper windows after an earlier lock | 35 | 26 |
| Erroneous upper extensions in the separate review | 9 | 0 |
| Valid detuned readings preserved in that review | 10 | 10 |
| Independent fade panel, late acquisitions out of 1,872 | 1,131 | 1,131 |
| Shifted recordings, locks out of 10,504 | 9,210 | 9,210 |
| C7–C8 neighbor transitions out of 1,062 | 856 | 856 |

On the 69,390-trial panel, 973 wrong readings and 13 blanks became correct. Nine wrong readings became blank. No previously correct reading was lost against the catalog band. That nominal comparison does not require cent-level precision. Among 70,565 changed positions with a reliable first-order comparison and both estimates in the same band, mean absolute error fell from 2.64 to 2.53 cents. Some woodwinds had increased errors. For C6–B6 the primary late errors fell from 1,091 to 938. C7–C8 remained unchanged at 203. All 583 previously restored positions in the supported gap set were retained. The upright C♯3 check kept 189 of 189 late positions in both direct settings at 48 kHz.

Of 774 previously selected upper readings, 335 were replaced with an on-guide pitch, a reduction of 43.3%. None of those corrections became silence. Ten of 24 problem clips improved, with 228 corrected readings on plucked instruments and 107 on pitched percussion. Excluding three electric guitar C♯6 clips still gives 508 to 303. Five windows were fully restored. The separate nine erroneous extensions became blank, with six on a Hang and three on bowed strings. Their earlier erroneous readings are still possible. The new full scan and its changing interval boundaries are reported separately in [the bank analysis](bank/README.md).

The 3,247 bank clips were all used in ten conditions. Additional start phases yield 69,390 archived comparisons, plus 1,512 distinct trials for the 24-source error review. This retains all eight families without claiming the full 292,230-condition product. Additional motion and range tests include shifted and off-grid audio. The field and library recordings are scored independently of origin. They are kept separate where their labels, microphone paths and ground truth differ.

## End of a tuning movement

[Long movements, amplitude minima and phase](motion/README.md) · [Recorded performances](field/README.md) · [Earlier controls and counterexamples](controls/README.md)

| Endpoint task | Attempts | v0.0.17 | v0.0.18 |
|---|---:|---:|---:|
| Recorded instruments with controlled shifts, strict holds | 1,440 | 222 | 231 |
| Reserved portion of the same set | 720 | 80 | 84 |
| Recorded holds at ±1 cent | 1,440 | 476 | 483 |
| Recorded holds at ±5 cents | 1,440 | 868 | 874 |
| Calibrated movements, strict holds | 540 | 320 | 340 |
| Original moving AM, opposite steps over five cents | 9,524 pairs | 122 | 116 |
| Historical recorded shifts, three endpoint matches | 738 | 384 | 394 |
| Historical recorded shifts, 75% of available late window | 738 | 231 | 236 |
| Same short windows with 90% plus final three | 738 | 86 | 82 |
| Real chromaharp, held ±5 cents for at least 75% of the final grid | 351 | 190 | 190 |

The long panel scores 21 observations from 100 to 600 ms after the stop. The strict version requires at least 90% within a quarter of the imposed motion, capped at one cent, and three final matches. A 0.5-cent change has a tolerance of 0.125 cent. All 1,440 attempts remain in the table. The time-mapped control had sufficient coverage on 1,183. The 96 original recordings were split by upstream digest. On the reserved 48, two source files account for the five gains and one trumpet for the single loss. The source-resampled interval for the net gain crosses zero. On all recorded turns 27 shared three-reading arrivals moved earlier and five later. The largest delay was 167 ms on a bassoon reversal at quarter-cent tolerance. No previous fixed ±1 or ±5 cent hold on this panel was lost.

Of 288 recorded turns through the AM minimum, strict holds changed from 41 to 40 and ±5-cent holds from 165 to 168. Calibrated AM holds went from 52 to 60 out of 108. The six avoided backward steps in the older test were two harmonica events under three settings. The 255 midpoint and 106 three-reading successes and their timing were preserved. Mean absolute error across 3,826 paired positions rose slightly from 6.264 to 6.283 cents. Fixed single-source minima kept zero blanks and zero deviations over five cents among 1,474 observations per mode. No claim of eliminating all beat-related instability follows from that result.

The older 738 movement tests have short windows of 8–20 readings. Their stricter occupancy score was added after selection. Three losses are near the tolerance boundary and one is a genuine early lag on a hand chime reversal. A C6 trumpet turn also lost a three-reading match. Two additional blanks affected one C6 psaltery rise in two settings, although its endpoint error fell. In a separate sparse A3 check, half-cent holds fell from 11 to 10 out of 24 at ±6 cents. On two separating voices only two of 108 met the designated upper-line crossing rule, down from four. Both losses involved one pair under two Strong profiles.

## Field interpretation and limits

The three performances span 405,906 observations per build with all 51 prior checks retained. Piano and kalimba streams are identical. One short passage on the chromaharp moves from 1,485 Hz to about 495 Hz in seven observations in Standard. Supporting partials are present but the fundamental is ambiguous. The 25 actual tuning turns do not show a better timely crossing rate or higher held coverage. These changes are a candidate for further device evaluation.

The 1,008 synthetic and 512 recorded upper-note overlap tests preserve their original classification strings. Only 22 of 672 synthetic upper arrivals and 97 of 512 recorded arrivals reached the designated upper note. Fourth-order dominance, extremely weak treble, C0 pickup conditions and identifying one moving string in a mixture remain open problems. No new response option or broader noise gate was introduced.

## Verification and files

- [Build checks](build/README.md) cover the native host, debug observer, history navigation and a sanitizer smoke test on 120 inputs. The Android wrapper could not download its distribution. There was no SDK, hardware microphone or Android display test.
- [Historical suites](controls/identity.json) passed all 250 active checks in 20 suites. Nineteen optional private fixture checks were disabled. The separate 81-trace field replay is documented above. The daily tests retained 259 of 259 thresholded trials, including 200 weak attacks.
- [Variant results and host cost](experiments/README.md) identify rejected candidates and resource measurements. The final digest begins with 5888c3fc. Timings are host-specific.
- [The Dev manifest](checksums.sha256) is relative to the Dev root. [The app manifest](app-files.sha256) is relative to the Android root. The kit includes an offline viewer for 60 late windows and 31 changed strict holds. No app telemetry, sound bank, original video, Android binaries or signing material is required for viewing the archived comparisons.
