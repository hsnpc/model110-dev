# v0.0.6 engineering record

**Baseline** · v0.0.5, application ID `com.model110.tuner`  
**Release** · Android `versionCode 6`, `versionName 0.0.6`  
**Decision** · Prioritize correct MONO acquisition and stable tuning across C0–C8. Measure false detections and missed notes together. Defer changes to POLY pitch decisions.

## 1. Separate the engine before changing its behavior

The original implementation combined the public API, sample handling, pitch decisions and string tracking in `tuner.cpp`. The new `tuner110_core` static library compiles 26 translation units. The Android `tuner110` shared library links the core with the JNI bridge and Oboe. CMake and the host runner read the same `core_sources.cmake` list. Add new implementation files there. The public header, JNI bridge and tone synthesizer remain unchanged.

We first compared the refactored core against the original with the same PCM, compiler and flags. All 82 public fields matched on all 3,496 observations. That checkpoint isolates the effect of the four MONO changes below. The reverse patch in `tests/parity/` reconstructs that checkpoint in a temporary copy.

### Where to make changes

All paths in this table are relative to the Android project's `app/src/main/cpp/`.

| Area | Files | Responsibility |
|---|---|---|
| Public API | `tuner.hpp`, `tuner.cpp`, `engine.hpp`, `config.cpp` | Session lifetime, configuration, resets, input and frame delivery |
| Realtime bridge | `realtime_tuner.cpp`, `android_jni_bridge.cpp` | Audio queue, worker, polling and platform I/O |
| Signal processing | `dsp/front_end.cpp`, `spectrum.cpp`, `partials.cpp`, `kalman.cpp` in `dsp/` | Sample clocks, raw and decimated buffers, windows, peaks, partial fits and filtering |
| Shared analysis | `analysis.cpp`, `analysis_context.hpp` | Onset state, level history, analysis windows and mode dispatch |
| MONO pipeline | `mono/mono_engine.cpp`, `mono/evidence.hpp` | Per-hop orchestration and evidence passed between stages |
| Candidate construction | `mono/periodicity.cpp`, `mono/candidates.cpp`, `mono/scoring.cpp` | Periodicity, fundamental hypotheses, refinement and scoring |
| Register and overlap handling | `mono/legato.cpp`, `mono/treble.cpp`, `mono/overlap.cpp`, `mono/bass.cpp` | Carry-over, cross-window candidates, transitions and competing notes |
| Candidate checks | `mono/persistence.cpp`, `mono/octave_decision.cpp`, `mono/treble_guard.cpp`, `mono/treble_sidecar.cpp` | Sustained evidence, harmonic relationships, impulses and high partials |
| Tracking | `mono/tracker.cpp`, `mono/selection.cpp` | HMM state, holds and the published note |
| Tuning | `mono/lock_in.cpp`, `mono/stiffness.cpp`, `mono/strobe.cpp` | Partial phase, inharmonicity and fine pitch tracking |
| POLY | `poly/string_tracker.cpp` | Existing string assignment and tracking |

`FrontEnd` owns PCM storage. MONO reads from it. A `PeakFrame` refers to memory owned by its `Spectrum`. Consume the peaks before that window is analyzed again or reset. Keep references in `HopEvidence` within one hop and copy any measurements needed later. The existing scoring rules remain grouped in `mono/scoring.cpp` to preserve their order.

## 2. Recover weak high notes after silence

The v0.0.5 short-window probe excluded Strong mode, while the weak-start scoring rule required multiple harmonics up to 1,150 Hz. A soft, decaying high note could disappear before the tracker had enough evidence. The exact-zero lead-in was important. A low continuous noise floor could give a different result.

`mono_engine.hpp` defines `weakStartLineHz` at 880 Hz. The short-window probe and the weak-start rule in `scoring.cpp` now share that boundary. In Strong mode the additional probe runs only within the existing `weakWakeHops_` interval. The probe still checks automatic chromatic operation, microphone settling, level and signal-to-noise evidence. The default microphone thresholds remain −66 dBFS in Standard and −68 dBFS in Strong. No global gate reduction was applied.

## 3. Prevent a candidate from suppressing itself

One lower candidate set extended to just below 1,160 Hz while the upper set began above 1,150 Hz. A single spectral line could enter both sets. `mono/octave_decision.cpp` now uses a common 1,150 Hz boundary, with equality on the lower side, and excludes matching candidate indices. The sweep covers both endpoints and adjacent controls. Overlapping physical fundamentals remain a separate problem.

## 4. Release a stale note without promoting a re-pluck harmonic

The HMM could select a new high note while the output still held the previous note through an attack. The initial change released the hold too freely. In the repeated synthetic harp C6 test, the second harmonic produced **11 false C7 frames**.

The final rule in `mono/selection.cpp` checks the actual winning candidate, the effective attack hold and the state change. A strong integer multiple of the previous note also needs independent upward-transition evidence within 45 cents of the winner. This restored zero false C7 frames across six C6 plucks and retained 41 true C7 frames. All 24 improvements in the separate A4 transition test survived. Keep both tests when changing the timing of a hold.

## 5. Align strobe phase measurements

The reference oscillator had already advanced to the exclusive hop end, while the most recent IQ measurement could be earlier. In `mono/lock_in.cpp`, the reference is evaluated at sample `s + 1` after the oscillator step. Both oscillator phase arrays are cleared on reset. The phase tests check stationary A4 and motion in both directions. The display still derives rotation from cents. Correcting the measurement clock leaves sparse-partial beating as an open issue.

## 6. Version History and compatibility

The newest bilingual entry appears above v0.0.5 through v0.0.1. Only the history dialog is shortened. Its height is capped at the smallest of 420 CSS pixels, 70% of the viewport and the safe available height. The header stays fixed, the body scrolls vertically and reopening starts at the newest entry. Two canvas contexts use an arc-based fallback when an older WebView lacks `roundRect`.

## Android handoff for v0.0.6

The source package keeps the existing Gradle configuration, SDK 34, CMake 3.22.1 and Oboe 1.9.3. The supplied v0.0.5 source omitted `gradle/wrapper/gradle-wrapper.jar`. The v0.0.6 app-only package retained that limitation. Version 0.0.7 restores the wrapper. See [Android build results](../validation/v007/android-build.json). Use the existing project wrapper and local SDK configuration in a working checkout, or restore the matching Gradle 9.6.0 wrapper before building. Bring over all of `app/`, including its native subdirectories and CMake manifest. The host checks do not exercise an Android APK, live microphone, device audio thread or touchscreen.

## Recorded-instrument baseline before v0.0.7

Keep acquisition, octave correctness, continuity through beating and quick response to actual pitch changes ahead of CPU and thermal targets. Track cost, queueing and dropouts to preserve real-time operation. Remove redundant work when it preserves the result. A cheaper algorithm that loses real notes or adds false notes needs stronger evidence than an improvement in runtime. The recording benchmark adds no CPU pass threshold. The existing host checks remain unchanged.

The [recorded-instrument report](../validation/real/README.md) documents the high-register loss and the limits of the offline experiment. Start with the Meta Piano G#7 observations before short-window merge and HMM selection. Keep the lower-note handoff tests separate because they contain actual overlapping energy. Add the requested BiVib recordings when the source becomes available and report them separately from the frozen 657-clip baseline.

## Expanded pre-v0.0.7 decision record

Retain the existing release as the benchmark. The [expanded report](../validation/range/README.md) separates recorded notes, shifted notes, synthetic controls, ongoing tuning, and temporary builds. Investigate the loss of measured seeds at window transitions and the resulting release hold first. Evaluate targeted changes for short plucked and inharmonic signals in both suppression modes. Keep the high-piano G#7 fixture active. Evaluate a guarded analysis extension on devices with low-frequency pickups before deciding on a release. The isolated experiments are evidence for these decisions. No prototype changes are part of the Android package.
