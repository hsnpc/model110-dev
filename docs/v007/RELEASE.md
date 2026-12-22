# MODEL 110 · v0.0.7 engineering notes

19 December 2026 · Android version code 7

[Validation and limitations](../../validation/v007/README.md) · [Offline comparison](../../validation/v007/index.html) · [Replay guide](../../tests/release/README.md)

The priority is a correct, persistent single pitch that follows real tuning motion. An early wrong octave counts even if the tracker subsequently corrects itself. The release keeps the C++ compilation units introduced in v0.0.6. The Android source archive contains no measurement kit or recordings.

## 1. Reference pitch and range

The physical measurement envelope in MONO is 13.5 to 4,900 Hz. The sample-rate cap is 41% of the internal analysis rate. This gives C8 room at A4 = 490 Hz without changing the decimation ratio. The MIC and pickup estimators share the same automatic lower search limit, derived from the current C0 and clamped between 13.5 and 16 Hz. The search allows an additional 29 cents beyond the lower publication margin to account for estimation error. The standard 16 Hz floor is retained when the reference permits.

Automatic chromatic output uses two separate decisions. Keep the measured frequency only within C0 −56 cents to C8 +56 cents for the selected reference. Then constrain the note identity to MIDI 12 through 108. Check both the incoming estimate and the filtered or retained output so a stale value cannot leak across a reference change. Fixed targets and instrument presets use the physical limits. Native validation and the guide oscillator agree with the Java bridge. POLY keeps the 16 to 4,800 Hz envelope and its earlier sample-rate cap.

The former 4,800 Hz ceiling would reject 4,812.17 Hz at A4 = 490 Hz even though it is within the +55-cent margin of C8. Both the historical check and its new counterpart are included. A fixed note is never disabled just because the reference moves to 390 or 490 Hz.

## 2. Fast changes on one note

The old candidate merger could keep a carrier, autocorrelation estimate or locked tuning target inside a 22-cent neighborhood even when it no longer matched the measured fundamental. With a narrower peak after the analysis window grew, the measured frequency could then disappear from scoring. Below 880 Hz the current peak now competes alongside a guide that lacks a matching 1f. Keeping both protects a valid guide with a weak or missing first partial. The higher register retains the existing replacement policy.

The isolated candidate change still dropped late frames after a deep trough. In the A4 fast turn with modulated decay, the input fell below the release threshold. On return, the recent-release check can suppress a pitch close to the last one. A trial exception for a rising envelope reclaimed several frames but could also reselect a damped string. It was excluded. The combined build did recover this A4 case. Remaining main-panel gaps involve C6 and G♯7 during modulated decay.

## 3. Fine adjustments and strobe stability

A slow peg turn can stay below the normal two-hop phase-motion threshold. The added path requires three reliable partials near their recent amplitude crests. Each must show nearly straight phase motion, a small residual and agreement between short-term lead and span. Their two-hop spans must agree within 0.065 cents. Opposing motion vetoes a vote. Normal voters take precedence. The existing directional persistence and short-estimate hold still apply.

This change cannot disambiguate every beating pair. In particular, a sparse two-partial tone cannot use the new three-partial path. Tests separate a stationary carrier with amplitude modulation, two detuned strings and genuine pitch motion. Error near a beat minimum and delay during an actual turn are different measurements.

## 4. High notes

During an initial MIC attack the short-window spectrum can inherit a partially learned noise floor from the middle window. The short bank now uses the existing first-strike estimator when the middle bank is still settling and no note has been voiced. Strong can wake that path on a prominent upper line even outside the weak-wake interval. A narrow upper line that dominates the short treble band can pass the two-frame confirmation test despite a brief broadband hammer transient. Existing legato and octave checks still apply.

## 5. Strong plucks and inharmonic resonances

A soft pluck sometimes loses its main-window fundamental in Strong. During acquisition, the existing quarter-rate bank can offer a root in the 80 to 520 Hz region when the main bank is empty or has a weaker integer overtone. The rule checks lag clarity, agreement on frequency, fundamental strength and coherence, recent release state and the current track. A separate early-attack path accepts broad peaks only when several partials agree with the periodic estimate.

A bar or glass can carry one coherent line despite weak broadband periodicity. A MIC-only exception checks amplitude concentration in the raw signal, spectral sharpness, coherence, local prominence and competing low-frequency evidence. Its first prototype let an unusually strong third partial of a guitar E2 win all 152 tracked frames in the original regression. Reducing the permitted lower-band RMS from 17% to 8.5% of the line amplitude left that signal to ordinary harmonic scoring. The original test then recovered 152 E2 frames with zero B3 flips. The hard rejection rules elsewhere have not been globally relaxed.

## 6. Build and user-facing record

About shows v0.0.7 above the six previous releases in English and Korean. The existing compact vertical scroll and fixed heading are preserved. The public README is unchanged. The supplied v0.0.6 package lacked the JAR used by both Gradle launch scripts. The verified Gradle 9.6.0 wrapper has been restored. Its SHA-256 is `497c8c2a7e5031f6aa847f88104aa80a93532ec32ee17bdb8d1d2f67a194a9c7`. The wrapper is a build input and is outside the Android assets.
