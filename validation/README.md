# v0.0.6 verification report

The comparison used identical synthetic PCM for the original v0.0.5 and final v0.0.6 host engines. The build used GNU g++ 14.2.0, C++17 and `-O3 -Wall -Wextra -Werror`. Latencies measure audio time from onset or note change to the first correct native output.

## Acceptance results

| Synthetic test | v0.0.5 passed | v0.0.6 passed |
|---|---:|---:|
| Soft C6–C8 after digital silence, Standard | 92/100 | 100/100 |
| Soft C6–C8 after digital silence, Strong | 0/100 | 100/100 |
| Treble with low continuous background noise | 12/12 | 12/12 |
| Nine boundary frequencies, both modes | 8/18 | 18/18 |
| Lower and upper G♯ octave controls | 4/4 | 4/4 |
| A4 stationary and moving phase | 0/12 | 12/12 |
| A2 hold and turning with seven partials | 4/4 | 4/4 |
| C0 and C2 controls including sustain | 9/9 | 9/9 |
| **Daily guarded trials** | **129/259** | **259/259** |
| **Separate A4 to high-note transitions** | **12/36** | **36/36** |

- **Soft treble.** The 200 v0.0.6 inputs had no wrong tracked frames. Both profiles had a median first correct time of 60.4 ms and a maximum of 84.8 ms. The 95th percentiles were 72.0 ms for Standard and 84.2 ms for Strong. No previously passing Standard case acquired later. Some frames remain untracked during acquisition.
- **Transitions.** The new note appeared one or two hops earlier in 24 cases and at the same time in 12. At 4× or 10× amplitude, 48 kHz latency fell from 96.33 to 72.50 ms. At 44.1 kHz it fell from 95.24 to 47.62 or 71.43 ms. Repeated harp C6 plucks produced zero false C7 frames in the final suite.
- **Phase.** The largest stationary A4 phase step fell from 3.058 rad to approximately 0.000003 rad. Both ±3-cent cases followed the expected direction. This measures first-partial phase in the core. The UI continues to rotate based on cents.
- **Diagnostics.** The 56 observation-only inputs had unchanged correct, missing and wrong frame counts and unchanged first correct times. They remain excluded from the table. Important failures include downward octave jumps with competing lower tones, sparse-partial beat error, missed E1 and C2, and the initial 14 wrong frames in pickup C0. See [known issues](../docs/KNOWN_ISSUES.md).

## Frame comparison and extended suites

Immediately after modularization, the two cores matched exactly across 3,496 rows of 82 fields. After the intentional fixes, 1,885 rows in that same trace differed, including phase values. The MONO detection flags and target frequencies in that trace stayed identical. The maximum tracked pitch difference was below 0.000075 cents. All 232 POLY rows remained identical. The targeted weak-start, boundary and transition inputs are separate tests.

All 20 adapted Gemini suites passed their active checks. Of these, 250 checks passed and 19 recording-dependent checks were skipped. No real recordings were evaluated. Runtime depends on host load. The host tests do not measure Android audio callback performance or establish recognition rates for acoustic instruments.

## Version History

| Profile | Viewport in CSS pixels | Dialog height | Maximum vertical scroll |
|---|---:|---:|---:|
| Korean Pro | 320 × 480 | 336 | 636 |
| English Basic | 360 × 760 | 420 | 698 |
| English Pro | 640 × 320 | 224 | 768 |
| Korean Basic | 412 × 915 | 420 | 428 |

Qt WebEngine displayed v0.0.6 first. Programmatic scrolling reached the last v0.0.1 item, kept the header fixed and reset to the top on reopening. No Android APK build, device touch test or live microphone run was completed.

## Evidence

| Files | Contents |
|---|---|
| `trials-v005.csv` and `trials.csv` | Paired daily trials with thresholds and diagnostic status |
| `frames.csv` | Per-frame v0.0.6 daily measurements |
| `transitions-v005.csv` and `transitions.csv` | Direct A4 to treble transition measurements |
| `parity-before-fixes.json` | Refactor checkpoint, trace hashes and coverage |
| `verify.log`, `results.json` and `logs/` | Original v0.0.6 console output, source hashes, suite results and detailed logs |
| `history-layout.json` | Captured dialog geometry and exact localized titles |
| `app-files.sha256` | All 70 companion Android files, relative to the Android project root |
| `split-replay.json` | Checks performed after extracting the app and development trees separately |

The original logs preserve their original project-relative paths. New runs from the development kit write to `build/host/`. Use [the test definitions](../tests/mono/README.md) to interpret frame counts, deadlines and exemptions.
