# MODEL 110 · v0.0.18

December 22, 2026 · Android versionCode 18 · MONO

[Results](../../validation/v018/README.md) · [Replay](../../tests/release18/README.md) · [Original proposal](PLAN.md) · [Compare individual traces](../../validation/v018/index.html)

## What changed

A tuning turn can end while the filtered reading is still moving. A fading note can also leave a strong harmonic that looks like a new fundamental. This release handles those two cases at different stages of the existing MONO engine.

### Catch-up after a turn

In `mono/strobe.cpp`, the new `settledCarrier` check runs on a continuing automatic microphone track with reliable evidence. It checks the latest phase slope against the preceding one and the slope seven hops earlier. Energy over the intervening ten hops must stay clear of a deep minimum. The measured motion must agree with the direction of the candidate. Comparable harmonics are checked for *change* in pitch, so a constant stretch between orders can cancel. A clean, dominant first partial can qualify alone.

The additional path requires at least 3.5 cents of measured travel and a current residual between 1.2 and 25 cents. These limits only qualify the extra update. Smaller turns retain normal tracking. A qualifying slope supplies a fresh observation to the existing Kalman step and opens its short catch-up interval. There is no new velocity state, preference, pitch grid, timer for ignoring a reversal or loop feeding the displayed estimate back as evidence.

### Recovery after a deep amplitude minimum

The existing post-dip correction affects publication. Its full proposal and the tapered step must fit the current target. A rejected full correction can no longer appear only on the final half step. When a fresh proposal differs from the spectral estimate by more than four cents and the pre-dip carrier already led the tracker by over two cents in the same direction, remove that pre-existing offset from the requested travel. The ordinary tracker remains available through a real note change.

A fixed cap on every disputed correction was tested and dropped. It reduced valid endpoint holds across semitone boundaries. See [motion experiments](../../validation/v018/motion/README.md).

### Two separate decisions during decay

1. In `mono/octave_decision.cpp`, `measuredLower` revisits a strong upper candidate. It checks for an actual lower spectral line, supporting partials and consistent evolution across three separate blocks. It also checks for evidence of a new attack. The second-order test requires a known root and a matching high-clarity period estimate. The third-order test can recover an initially missed root under stronger acoustic conditions. The resulting pitch comes from a measured peak or current phase progression. The detector does not simply divide the published pitch or restore the last note.
2. In `mono/decay.cpp`, `competingSeries` checks whether a candidate for filling a gap has evidence of a competing lower series. It can refuse that extension. It cannot invent a replacement note. Early versions also refused a genuine kalimba A4 measurement. Strengthening the first-partial requirement on third-order alternatives recovered that sample under both Strong profiles.

The changes use bounded reads of existing audio history and local variables. The CMake source list, global suppression thresholds, response selector, POLY, tuning reference range, pickup controls, note displays and application permissions are unchanged. No new file includes are used to split the engine. There is no dependency on recorded instrument names, the validation set or an external model.

## Scope and release status

The six changed files are the three C++ units above, `app/build.gradle`, `app/src/main/assets/app.js` and `app/src/main/assets/index.html`. The version pill and English and Korean history entries are updated. Existing history scrolling is retained. The Android source archive keeps the prior README, ignored local SDK path and release-output exclusion. The Dev archive contains all test code and measurements separately. The audio bank and private videos are external inputs.

The result is strongest on selected decay errors. Controlled endpoint measurements show a smaller gain with a few losses. The private chromaharp tuning score is unchanged. A strong upper note arriving over a ringing lower series remains difficult. A future iteration should collect independent before/after pitch references during real turns, compare individual string contributions, investigate the rare extra lag on reversals and address fourth-order ambiguity separately. Preserve the distinction between a missing result and a result with good acoustic support.

Host checks cover the native engine and scripted history navigation. Android assembly could not start because the Gradle distribution was unavailable from this environment, and the Android SDK was absent. Android capture, on-screen strobe movement, package installation and device cost remain unverified. No release was uploaded.
