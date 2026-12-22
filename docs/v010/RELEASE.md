# MODEL 110 · v0.0.10 engineering record

[Measured outcomes](../../validation/v010/README.md) · [Offline replay viewer](../../validation/v010/index.html) · [Test recipes](../../tests/release10/README.md)

## Why this release targets note identity

The seventh phone video showed a chromaharp being tuned with the previous release in Standard mode. Near 143 s and 153 s the phone often showed more than 1 kHz while the lower spectral lines suggested a string around 350–363 Hz. The decoded audio reproduced a related failure. Host v0.0.9 frequently returned no note and occasionally tracked the third partial. In another passage the host reported about 41 Hz where the strongest ladder and the phone supported about 124 Hz.

The working hypothesis was that some apparent tuning delays were gaps or switches in the selected note. Making the pitch filter faster could not by itself recover a rejected fundamental. The first decision was to preserve the v0.0.9 response and beat handling whenever a normal track survives, then test whether a narrower second decision could recover the right family of partials.

## Sequence of work

1. Freeze the original v0.0.9 app and rebuild its host drivers. Check the earlier recorded baselines. Measure the new recording before changing the app. Preserve the phone display, decoded audio replay, coarse acoustic anchors and each harmonic as separate signals.
2. Add deterministic controls for the same string growing brighter, independent attacks around 3f, low notes whose 3f is strongest, and sustained notes that can acquire a false divisor. Record the previous release's results before using these cases for development.
3. Compare early changes inside candidate selection with a second check applied to the published frame. Reject broader changes that disturb ordinary acquisition or cause new high locks in ringing overlap.
4. Add targeted tests as failures emerge, including a beating third partial, true high-pass bass arrivals and a repeated reset with changing A4. Keep the reserved third-partial panel separate. Its first results were opened after the first working candidate. The same signals were reused for subsequent checks after other changes. They are not a new blind sample at each build.
5. Rebuild the release from scratch, measure it under the same conditions as v0.0.9, and rebuild the portable core from the extracted app archive. Retain only the release outputs as the current version.

## How the decision works

The change is confined to automatic chromatic MONO on the microphone profile. Presets, manual targets and pickup bypass the extra decision. The earlier attack blank and live upward-octave indication take precedence. No parameter in the general candidate scorer, HMM transition model, noise floor, peg Kalman filter, POLY engine or UI hold logic was retuned.

In `mono/mono_engine.cpp` the engine remembers a mature voiced frequency before the ordinary selection runs. The ordinary selector completes its usual state updates. A check in `mono/octave_decision.cpp` can revise a conflicting frame using the current measurements. These revisions are isolated from candidate history, harmonic memories and gain adaptation. This limits the damage of a mistaken repair. It also means the underlying selector can still be on the wrong note when the evidence for recovery runs out.

### Upper and missing readings

- When a reading is missing or is in the 750–1,500 Hz region, inspect the short and main spectra for a dominant third of a 260–480 Hz series. During decay the fundamental may itself become strongest. That case needs a recent matching release anchor.
- Require two lower peaks at the implied 1f and 2f, check their energy and confidence and look for an independent 4f. A strong peak by itself cannot nominate an arbitrary lower string. A weak or missing fourth needs continuity and stronger lower evidence. Periodicity alone was insufficient on a ringing kalimba.
- When the 1f or 2f level dips in a beat, a narrower continuity rule can admit weaker relative levels only if the lower frequencies agree and the other lines remain sufficiently clear. A newly recovered missing output must be confirmed on an adjacent hop before it is published.
- Inspect the short window for the possible upper note's own 2f and 3f. They can appear before the longer window catches an independent high attack. This reduces the risk of forcing a genuine new note down by a factor of three. Exact frequency coincidence with a ringing tail remains ambiguous.

### False sub-bass selection

A 26–53 Hz decision may be revisited if a mature note or the immediately preceding repair lies very close to three times the reading. The main and slow windows must both contain the upper root, and a stretched 2f, 3f and 4f series must be supported. Evidence for the low fundamental, its second, and other partials that do not belong to the proposed upper series can stop the repair. The entry check is more conservative than continuation.

This distinction matters for phone microphones. A genuine 36.71 Hz arrival with little 1f or 2f but strong 3f, 6f, 9f and 12f can imitate the continuation of a 110.13 Hz note. One intermediate implementation failed this transition. The final check also tests independent lower-series orders 4, 5, 7, 8, 10 and 11. The [supplemental bass controls](../../validation/v010/bass/README.md) document the regression and its resolution.

### Targets, strobe and lifecycle

Recovered frames use their own lock-in bank. It is stepped only for supported recovery candidates. The engine resolves the chromatic target against the current A4 setting, applies the existing boundary margin, and publishes consistent harmonic targets, phase and confidence. For suitable upper corrections a multi-carrier estimate can refine the recovered frequency. Individual rings follow a measured carrier only when it is close and supported at a crest. Otherwise a tracked band uses the recovered root times its order. This fallback is not a measurement of independent string stretch.

The auxiliary bank and its continuation state clear on track reset. A strict repeated-input test caught a stale oscillator phase in an earlier candidate even though note labels and pitch scores looked the same. The release passes the full scalar comparison across the repeated pre-mute section. The [output probe](../../tests/release10/output/README.md) also checks live A4, harmonic targets, mute, preset, lock and pickup isolation.

On this x86-64 host, the MONO object increased from 163,248 to 254,000 bytes, a fixed 90,752-byte increase. The separate state avoids reusing an upper note's phase as if it were the lower string. No new FFT pass, heap allocation inside the correction or audio callback work was added. This size measurement does not establish Android CPU use, battery drain, thermal behavior or frame latency.

## Source and scope

The app contains six changed files. Three are in the existing MONO module. The other three update Gradle versionCode 10, versionName 0.0.10, the About badge and four new history entries in English and Korean. No new translation unit or include fragment was introduced. The source ZIP retains the owner's Git-ignored SDK setting and the original short README. Test code, replay tables and engineering records remain separate from the Android app. The validation archive contains no private media or public sample audio.

The remaining work is to separate real sustained rivals from the intended moving string, recover more of the sparse tail without introducing false upper-to-lower switches, and verify what a phone actually displays. Collecting the raw input callback, native frame sequence, JNI timestamps and display hold state together would resolve questions the compressed recording cannot answer.
