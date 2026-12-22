# MODEL 110 · v0.0.9 validation

19 December 2026 · frozen v0.0.8 versus final v0.0.9

[Engineering record](../../docs/v009/RELEASE.md) · [Reproduction](../../tests/release9/README.md) · [Field replay](field/README.md) · [Recorded-motion comparison](motion/recorded-comparison.md)

The v0.0.8 source and corpus identities were checked before testing. The final native archive (SHA-256 be22b083bbc3a8fd66cf22ad3b295e24cb6afc7e76f033176351d5df83ef6484) was independently rebuilt from the delivered Android source. The archive and both replay executables match byte for byte. See [build details](build.json) and the [public app source manifest](app-files.sha256). The rejected prototypes have different archive digests and are retained for diagnosis only. They must not be counted as v0.0.9 results.

## Dynamic tuning of actual recorded instruments

82 distinct recordings in eight families are represented by 738 paired trial conditions (369 per suppression mode; 902 playback jobs per engine version including matched controls). Sources include piano, plucked and bowed strings, brass, woodwind, free reed, organ and pitched percussion. The selected clips cover A0–C8; the separate controlled and existing range tests include C0 and reference extremes. The frequency reference for a recorded sample is estimated independently and its waveform is continuously resampled; real performance envelopes and partial relationships are retained, but this cannot perfectly reproduce a changing string's dynamics or room acoustics.

| Post-motion measure | v0.0.8 | v0.0.9 |
|---|---:|---:|
| Frame opportunities | 23,616 | 23,616 |
| Missing pitch | 2,720 | 2,720 |
| Error or lag outside 50 cents | 1,249 | 1,249 |
| One-octave errors | 212 | 212 |
| Two-octave errors | 0 | 0 |
| Valid matched control/warped pairs | 19,116 | 19,116 |
| First crossing of movement midpoint | 544/738 | 545/738 |
| Three-frame midpoint crossing | 499/738 | 499/738 |
| One-cent settlement | 410/738 | 410/738 |
| Strict scaled settlement | 384/738 | 384/738 |
| Median common late error (cents) | 0.6663 | 0.6588 |

No individual missing, wrong, octave or pair-validity flag changed on any of the matched frame slots. All mapped-control pitches are identical at stored precision. Only 43 warped slots changed across two piano recordings. In the F3 wide-turn conditions, late median error fell from 30.910 to 0.362 cents (Standard) and 29.079 to 0.244 cents (Strong). Across this panel, two trial median late errors improved by more than 0.5 cents, none worsened by more than 0.5 cents. The rejected candidate's cello reversal regression is absent in the final version. Most turns retain exactly the previous behaviour. See [paired summaries](motion/recorded009/paired-summary.csv), [frame identity checks](motion/recorded009/frame-integrity.json) and the [metrics guide](../../tests/motion9/recorded/README.md).

## Stationary unequal-source holdout

The original matrix exposed a regression in a rejected candidate. A separate 60-condition holdout was then frozen, covering E2, A2, A4, five previously untested spacings (0.31, 0.71, 1.37, 2.15, 3.85 Hz), two relative-phase and amplitude profiles, both suppression modes. No threshold was selected based on the holdout results.

Every stored native frame, including the phase, measured frequency and confidence of all four harmonic bands, is byte-identical between v0.0.8 and final v0.0.9 after decompression. Both engines acquired all 60 trials with zero late missing or >200-cent ghost frames. Existing excursions outside the two actual constituent frequencies were preserved, not solved. The midpoint reference on a two-source mixture cannot define the uniquely correct pitch. See [holdout comparison](motion/beat-holdout-compare/summary.csv) and [test design](../../tests/motion9/synthetic/README.md).

## Controlled motion and overlap

The 546 controlled motion conditions plus 60 additional stationary beat conditions and 32 successor/overlap conditions yield **638/638 decompressed exported frame traces identical to v0.0.8** at the recorded trace precision. This includes fundamental/target, availability and all four harmonic band frequencies, phase and confidence. Neither new misses, large ghosts nor changed strobe direction were introduced in these conditions. The control suite does not demonstrate a synthetic response speed improvement; the improvements come from the real-recording panels.

| Main 546-condition panel | Standard MIC | Strong MIC | Standard pickup | Strong pickup |
|---|---:|---:|---:|---:|
| Trials (each version) | 246 | 246 | 27 | 27 |
| Acquired within 500 ms | 241 → 241 | 241 → 241 | 27 → 27 | 27 → 27 |
| Late missing frames | 1 → 1 | 1 → 1 | 0 → 0 | 0 → 0 |
| Late outputs outside 50 cents | 153 → 153 | 39 → 39 | 0 → 0 | 0 → 0 |
| Late outputs outside 200 cents | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| Settled within 1 cent | 163/190 → same | 166/190 → same | 18/18 → same | 18/18 → same |
| Median midpoint crossing delay (ms, successful) | 91 → 91 | 91 → 91 | 126.75 → 126.75 | 126.75 → 126.75 |

The separate overlap panel acquired the successor in 28/32 (14/16 per mode), no missing post-switch frames, and 288 existing ghost frames in both versions. The two real notes remain audible together, so this is a conservative preference and large-ghost diagnostic. The 288 frames result from unresolved fourth-interval common-divisor locks. See [complete controlled comparison](motion/SYNTHETIC_COMPARISON.md), [frozen baseline](motion/SYNTHETIC_BASELINE.md) and [pairwise measurements](motion/compare/paired.csv).

## Field recordings

All six recordings were replayed in both suppression modes. The 90,786 sample-aligned native output frames have **zero tracked/untracked flag changes**. 76 positive estimates changed by 50 cents or more (43 Standard, 33 Strong), all in the three tuning recordings; no change reached 600 cents. The concert harp, initial chromaharp sequence and digital piano native MONO CSVs are byte-identical in both modes. Their 428 acoustically estimated attack anchors retain 373/428 Standard and 374/428 Strong acquisitions, with no previous correct anchor lost.

| Effective local response | Standard v0.0.8 → v0.0.9 | Strong v0.0.8 → v0.0.9 |
|---|---:|---:|
| Guitar crossing 108 Hz | missed → 359 ms | missed → 359 ms |
| Guitar median absolute frequency-reference error (cents) | 28.64 → 6.45 | 20.41 → 8.01 |
| Guitar native pitch at video 100.35 s (Hz) | 106.867 → 109.169 | 107.798 → 109.018 |
| Chromaharp wide-up within 50 cents | 8/14 → 10/14 | 8/14 → 9/14 |
| Chromaharp wide-up P95 absolute error (cents) | 144.41 → 77.28 | 145.00 → 101.67 |

The guitar crossing delay is measured relative to an acoustically estimated 108 Hz crossing. The chromaharp still experiences a temporary stall, especially in Strong mode. The fine-step delays and all five native streams (MONO plus rings 1–4) during the selected beat-like window coincide at stored precision. The screen and decoded AAC cannot establish the physical pitch or end-to-end screen latency with calibrated certainty. The preserved common-divisor 36 Hz ghost and Strong octave ghost remain real targets for later candidate-selection work.

![Field comparison](field/field-comparison.png)

See [field result and limitations](field/README.md) and [final summary](field/final-summary.json).

## Existing regression tests

The original acquisition suite replays 3,247 recordings per mode, with the pre-existing 56 exclusions leaving 3,191 screened per mode. All 6,494 raw trial records and the 136,274 uncompressed native frame records are byte-identical to v0.0.8. Every individual outcome is preserved. The per-window hit criterion is three consecutive observations within 50 cents of the screened label in the first 500 ms.

| Native screened result | Standard v0.0.8 → v0.0.9 | Strong v0.0.8 → v0.0.9 |
|---|---:|---:|
| Acquired | 3,010 → 3,010 | 2,917 → 2,917 |
| Clean acquired | 2,685 → 2,685 | 2,658 → 2,658 |
| Completely untracked | 81 → 81 | 151 → 151 |
| Tracked but wrong only | 69 → 69 | 83 → 83 |
| Any octave error | 144 → 144 | 115 → 115 |
| Held errors | 194 → 194 | 154 → 154 |
| Wrong frames of 67,011 | 1,852 → 1,852 | 1,463 → 1,463 |

The earlier 259 daily assertions, 36 transitions, 24 configuration/range checks and eight live reference changes pass. The 56 daily observation slots retain their existing outputs. The 232 POLY compatibility frames and every non-CPU field of the 1,432 boundary cases match. All 288 earlier dynamics cases, 108 phase summaries, 22 gap checks and 56 paired recorded turns are byte-identical. A separate 128-case partial growth panel retains 32/32 independent handoffs and no false upper target in 96 same-note controls; strike controls retain 36/36 silent clicks and 30/36 short-strike acquisitions.

The unchanged probe matrix contains 5,252 conditions per mode, spanning reference changes, detuning, levels, rates, offsets and overlap. All 10,504 trial records and 220,574 decoded CSV frame records are byte-identical to v0.0.8. All 1,020 controlled harmonic/locked-target trials and 21,420 frame records are likewise identical. Together with the direct panel, the full earlier range benchmark contributes **18,018 paired mode trials and 378,268 frame records with identical output**. The probe replay finished all rows, but a concurrent maintenance edit to the replay shell wrapper caused its final exit code to be 2. An independent completeness and byte-identity comparison passed for all expected keys and frames; the corrected wrapper passes bash syntax validation. The nonzero wrapper exit and successful data-integrity check are kept separately in the stage-status file.

| Probe metric | Standard v0.0.8 → v0.0.9 | Strong v0.0.8 → v0.0.9 |
|---|---:|---:|
| Acquired | 4,687 → 4,687 | 4,421 → 4,421 |
| Clean acquisition | 4,149 → 4,149 | 3,920 → 3,920 |
| Completely untracked | 248 → 248 | 568 → 568 |
| Held errors | 559 → 559 | 452 → 452 |
| Any octave error | 320 → 320 | 313 → 313 |

All 20 adapted Gemini suites pass their 250 executed checks including the timing assertion. The 19 absent optional private recording fixtures remain skipped as in the preceding release. The upper piano action-knock sweep retains 192/192 successes with no knock-induced ghost. See [guard results](regression/guard-summary.json) and [supplementary controls](supplementary/README.md). The functional checks and corpus comparisons are separate from the host timing variability.

The legacy 657-recording collection was replayed under its eight established combinations of input rate, suppression and input stage. All 5,256 trial rows, 370,120 frame rows, 384 alignment rows, 64 handoff trials and 4,288 handoff frames are identical to v0.0.8, along with the 19 screening rows and the summary/continuity results. This preserves the earlier long-decay evaluation on 627 screened clips. The wrapper exit issue also occurred after this replay completed its data; the independent final comparison checked the full output.

## Build, history and package

- The strict Linux C++17 portable shared build links all 26 native core sources with -Wall -Wextra -Werror and no undefined symbols. A fresh archive and executable rebuild matches the exact final tested core.
- Android metadata is versionCode 9 and versionName 0.0.9. The parser verifies 8 XML files, all 8 JNI method names, Gradle wrapper integrity and JavaScript syntax. Basic and Pro English/Korean history checks pass, with all nine entries. Qt WebEngine layout checks four portrait/landscape viewport/language/mode combinations, including fixed header, scrollable body and scroll reset. See [source check](metadata/source-check.json).
- All 71 public project files retain the expected archive contents. Seven files changed from v0.0.8: four MONO source/header files, Gradle version metadata, and two localized history assets. The owner's SDK settings are retained separately and verified Git-ignored. The existing app README is byte-identical. POLY remains unchanged.
- An ABBA host CPU-time microbenchmark on the same deterministic 64 cached one-second recordings per mode (including CSV replay-driver overhead, and during other host tests) gives sample median CPU time as a percent of audio duration: Standard 5.59 → 4.68%; Strong 4.76 → 4.72%. Run-to-run variation is substantial. These measurements do not establish a speedup or bound sustained-note/device cost. The script and raw times are in [host timing](metadata/overhead/summary.json).
- Android SDK/NDK and a physical device were unavailable. No APK build, Android WebView execution, live microphone or ARM thermal test is claimed.

## Remaining work

The new path improves sufficiently corroborated sustained deviations and does not globally reduce filter damping. Sparse partials, extreme low and high frequencies, very small turns and ambiguous superpositions often retain the earlier response. Legacy common-divisor ghosts on overlapping fourths, specific high attacks and sparse-beat pitch error remain open. Device-specific audio processing, MEMS response, phase behaviour with actual slightly mistuned strings, and continuous UI motion require on-device validation. The original user videos and source audio recordings remain external to this kit.
