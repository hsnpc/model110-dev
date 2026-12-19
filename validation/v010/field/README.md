# Chromaharp 89 · v0.0.9 phone and comparison panel

[Reproduction and metrics](../../../tests/release10/field/README.md) · [Acoustic anchors](anchors.csv) · [Spectral evidence](peaks.csv) · [Screen](baseline/screen.csv) · [Reference scores](baseline/windows.csv)

The owner identified the app as **v0.0.9 with Standard suppression**. The display shows Pro, MIC, MONO, chromatic and A4 = 440 Hz. Strong is an offline counterfactual. Only the native host comparisons have matched input. The screen is an observation of the original run. Neither the phone's pre-encoder microphone samples nor a calibrated wire-frequency reference were recorded here.

## Reference fixed before the engine change

There are 8,650 host observations per mode, of which 5,820 Standard and 5,865 Strong estimates are tracked. These totals include silence, incidental sounds and unlabelled passages. They are not a note acquisition rate. The 13 selected windows cover 898 observations per mode. Challenging cases are deliberately overrepresented. The Standard main and 1f–4f export from v0.0.8 matched v0.0.9 byte for byte on this recording. A second independent host replay reproduced both v0.0.9 modes and all four exported band tables exactly at stored precision.

| Selected interval (s) | Acoustic interpretation | Standard near / off / missing | Strong near / off / missing |
|---|---|---:|---:|
| 26.00–27.70 | 87 Hz with a level dip in 2f | 71 / 0 / 0 | 56 / 0 / 15 |
| 43.80–47.10 | Low ascending string, approximately 89–96 Hz | 32 / 62 / 44 | 138 / 0 / 0 |
| 47.10–48.85 | Around 96 Hz while the screen shows high notes | 74 / 0 / 0 | 74 / 0 / 0 |
| 74.00–77.10 | Sustained 98 Hz | 130 / 0 / 0 | 130 / 0 / 0 |
| 80.30–81.68 | 120 to 125 Hz with a competing 1.63 kHz line | 0 / 58 / 0 | 0 / 20 / 38 |
| 85.00–87.00 | Sustained 131 Hz | 84 / 0 / 0 | 84 / 0 / 0 |
| 98.48–99.28 | 124 Hz family, replay division by three | 0 / 34 / 0 | 28 / 2 / 4 |
| 119.00–119.80 | Rapid rise through 320–344 Hz | 29 / 4 / 1 | 6 / 28 / 0 |
| 127.50–128.20 | 312–323 Hz under other ringing lines | 28 / 0 / 1 | 23 / 6 / 0 |
| 143.20–144.50 | 362 Hz, 2f and bright 3f | 17 / 5 / 32 | 48 / 0 / 6 |
| 152.65–154.25 | 351–357 Hz with a sparse 3f-dominated tail | 3 / 0 / 64 | 27 / 0 / 40 |
| 182.00–183.20 | 201 Hz partial spacing, screen near 193.52 Hz | 50 / 0 / 0 | 50 / 0 / 0 |
| 203.00–204.80 | Sustained 165 Hz | 75 / 0 / 0 | 75 / 0 / 0 |
| **All selected slots** | **898 per mode** | **593 / 163 / 142** | **739 / 56 / 103** |

## Why the phone and the replay differ

- The original screen shows over 1 kHz for 49/52 and 64/64 display samples in the two 3f windows. Standard replay shows a 3× estimate in just five of the first 54 samples and none in the latter 67. Missing frames dominate the second. Improving a host result alone cannot establish how long an incorrect display would remain on the phone.
- Near 98.5 s, the native Standard replay reports approximately 41.4 Hz in all 34 slots. The screen stays in the 124 Hz family throughout all 32 display samples. Treat this as a reproducible replay failure. Likewise the 1.63 kHz line is real acoustic energy, but the likely string follows the lower harmonic series. Multiple sounding sources remain possible.
- Near 182 s, both host paths follow 201 Hz for 50/50 slots. The 48 display samples cluster near 193.52 Hz. This separates a discrepancy from a proven cause. Different microphone routing, gain, encoding, acquisition history, bridge timing and display hold can all matter. The phone's raw native output is unavailable.

## Interpretation limits

The fixed reference uses piecewise-linear interpolation in Hz between hand-annotated spectral knots. Evidence comes from overlapping centred 140 ms Hann windows of 12 kHz downsampled audio, with log-magnitude parabolic peak interpolation. The table gives up to 18 strong peaks every 50 ms plus the window endpoint. Stretch, neighboring strings, transients and short windows introduce uncertainty. Around 153.9–154.25 s the main evidence is a surviving 3f line. The 87 Hz example only establishes a partial level dip. Controlled stationary mixtures and phase tests are needed to establish beat rejection.

The continuous audio clock is input sample count / 48000 plus 1522 / 48000 seconds. FFmpeg decoded stereo AAC to mono without inserting silence. The original track timestamps step forward by 954 samples (19.875 ms) at decoded block 1761, about 37.62 s. We retain the fixed continuous clock for every replay and acoustic knot. The video grid additionally includes an unknown device path offset. Timing comparisons with the screen are approximate.

The 5,642 rows of [the optional pre-publication trace](replay/89-tracking.csv) correspond only to Standard v0.0.9 visits to the existing quadrature loop. Initial acquisitions, skipped paths and blanks can be absent. The candidate on those visits is already near 41.4 Hz in the division error and 201 Hz in the stale-screen interval. The legacy `peg_follow` column belongs to the inner filter. It does not signal the later sustained-output correction.

## Final v0.0.10 comparison

[Validated replay](replay/010/) · [Paired slots](final/paired.csv) · [Window statistics](final/windows.csv) · [Changed samples](final/changed.csv) · [Coverage](final/whole.csv) · [Harmonics](final/bands.csv) · [Build identity](final/capture.csv)

The selected release archive was replayed on the identical decoded waveform. The core archive digest matched the build manifest. Rescoring the saved exports reproduced every numerical comparison table. The clip informed development and is a regression case, not a blind evaluation.

| Mode and window | v0.0.9 near / off / missing | v0.0.10 near / off / missing |
|---|---:|---:|
| Standard, 98.48–99.28 | 0 / 34 / 0 | 32 / 2 / 0 |
| Standard, 143.20–144.50 | 17 / 5 / 32 | 30 / 0 / 24 |
| Standard, 152.65–154.25 | 3 / 0 / 64 | 18 / 0 / 49 |
| Strong, 143.20–144.50 | 48 / 0 / 6 | 49 / 0 / 5 |
| **Standard, all 898** | **593 / 163 / 142** | **653 / 126 / 119** |
| **Strong, all 898** | **739 / 56 / 103** | **740 / 56 / 102** |

- Every annotated change gained a near slot. No previously near slot was lost, and no error became a blank. Standard's five 3× frames at 143.25–143.34 s now follow the 360 Hz family. The first three-frame run moves from 165 to 46 ms relative to the window start. Near 153 s the first run moves from 392 to 296 ms, and the longest near run extends from three to nine frames. There are still 49 missing observations in those 67 slots.
- The Standard ⅓× sequence now follows the 124 Hz family for 32 consecutive frames. The final two observations still fall to approximately 41 Hz. This leaves a large adjacent frequency jump in 1f and other bands near 99.25 s. At the two 3f sites, recovered sections can step by about 17 cents between observations. A changing number of voiced slots and a reference that follows a moving string preclude a claim of improved fine precision.
- The full 8,650-frame records change at 87 positions in Standard and 15 in Strong, including the four-band exports. There are 50 newly tracked positions in Standard and 15 in Strong with zero tracked-to-blank changes in either mode. All 27 Standard and 14 Strong changes outside the frozen anchors restore previously blank estimates between 141.89 and 142.77 s. An additional spectral review found lines near 696 / 1,045 / 1,396 Hz rising to 714 / 1,070 / 1,429 Hz, consistent with the published 348–357 Hz neighborhood. These exploratory observations are excluded from the scored anchors.
- The 289 steady control slots, both rapid-turn windows, the selected amplitude dip and both screen-discrepancy windows retain the full native and band output of v0.0.9 in each mode. The 80.30–81.68 s high competitor remains unresolved in both modes, as does the Standard bass-turn problem at 43.80–47.10 s. This single recording cannot resolve performance on a calibrated stationary beat or confirm any new phone UI behavior.
