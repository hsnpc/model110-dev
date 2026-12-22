# MODEL 110 · v0.0.11

Engineering record · 19 December 2026 · versionCode 11

The focus is automatic chromatic MONO with microphone input. Basic still uses Strong. This update retains the C0–C8 note range, A4 reference control, locked targets, presets, pickup behavior and POLY implementation. There are no new user-selectable response settings or changes to general smoothing. Both user-facing languages include the release in the in-app history.

## Stretched upper partials

A short-window nomination could force a jump to a stretched partial, suppressing the still-ringing note. The [paired trace](../../validation/v011/decisions/README.md) shows why a brief upper reading could then lead to a long wrong lock.

The new C++ translation unit `mono/transitions.cpp` checks the existing spectra, carrier estimate and state observations before legato selection. The checks add no FFT, heap allocation or persistent counter to MONO. They do not use recording identifiers, test times or hardcoded problem frequencies.

1. An established state needs three or more phase tracks, sufficient confidence, agreement with the recent frequency and root energy. A verified upward octave keeps its existing priority.
2. For a high transfer outside the ordinary integer guard, fit the squared ratio of observed to unstretched frequency against order squared minus one. Only lower orders contribute. The disputed peak is withheld. The fit needs at least five usable orders, coverage near the line, positive bounded stiffness, small residuals and prediction error under 12 cents.
3. Clear a forced legato nomination explained by the current series. The new line can compete in ordinary selection. This avoids immediately writing a suppression entry for the old note. No new pending timer is required.

At 123.875771 s on recording 2592 in Standard with 1,792 leading samples, eight lower peaks predicted 1,808.893 Hz. The disputed line measured 1,808.339 Hz. One hop later the old build published 1,807.189 Hz and the current build published 192.007 Hz.

## Fourth and fifth partials

The selector checks the measured root and other partials, the upper line's slow-window or phase history and short-window growth. A local copy of the tracker evaluates a disputed pair before any score change. The selector changes the pair only when the upper partial wins that preview. When an earlier root observation disappears, a measured multi-track PLL estimate can restore it only to its existing state. A suddenly dominant new attack keeps its ordinary path.

An early experiment reweighted too many observations. This altered subsequent tracking, including an unrelated passage near 255 Hz. Keeping the original posterior when the upper line would lose preserved most of that passage at the affected start. This also left more residual fourth-partial errors in Strong.

After selection, an output-only check can repair a disputed high reading or a brief gap. A ratio locates the search area. The estimate itself uses a measured root and independently resolved lower orders. The check compares two windows, requires extra evidence without a recent root and rejects rapid growth of the upper line. The existing recovery path has a separate strobe bank and requires consecutive evidence for a previously blank display. This correction does not feed back into the HMM.

## Bass transfers and weak high attacks

- A proposed downward guard delayed two synthetic bass attacks by two hops. A narrower third-submultiple rule then hurt a previous chromaharp replay. In recording 89, Standard, the 98.48–99.28 s passage fell from 32/34 near 124.2 Hz to 0/34. Disabling that rule restored 32/34 in the diagnostic replay. Withdrawing either of the other candidate changes alone did not restore those readings. The released code retains the earlier bass-transfer logic. The [collision controls](../../tests/release11/transitions/README.md) include real lower attacks with and without a fundamental. The ambiguous 43 Hz component still needs a separate experiment.
- The Standard-only fallback starts at B7 on the selected A4 grid. It looks for a persistent upper line during a stronger low impact with time-domain phase agreement and evidence in the short and main windows. It rejects competing upper lines and plausible lower roots. It cannot replace a confident existing observation. Early sustain support is restricted to the active state and remains below entry threshold.
- The broader version produced false starts on some guitar and piano recordings. Applying it to Strong lost five of 36 loud C8 repeat opportunities in an isolated comparison. Both changes were discarded. The [extra treble tests](../../tests/release11/treble/README.md) include an octave mixture that remains ambiguous at a shifted reference.

## Measurement and phone diagnostics

The [validation report](../../validation/v011/README.md) separates the preselected windows, additional field review, instrument corpus and motion controls. Nine analysis starts measure sensitivity to timing in each performance. An additional 127-sample run after the app freeze shifts callback alignment as well. Neither panel samples nine different performances.

The [debug guide](../../tests/release11/device/README.md) documents the optional local capture. It records up to 4,096 numerical events for native publication, unread-frame holds, JNI polls, WebView decisions and draw observations. It starts disabled, stores no raw microphone audio and takes no trace lock in the audio callback. Release builds omit the native recorder.

Android source packaging retains the private ignored SDK path. The public README is unchanged. The [host checks](../../validation/v011/metadata/history.json) cover portable C++ compilation, source consistency and history layout in desktop Qt WebEngine. Android SDK, NDK and physical-device verification remain outside this run. A recorded soundtrack can differ from the live microphone data. The earlier screen plateaus and display gaps require new synchronized device traces for attribution.
