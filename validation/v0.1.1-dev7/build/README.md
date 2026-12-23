# Build and delivery checks

[AppOnly digest](AppOnly.sha256) · [All 95 source files](dev7.sha256) · [Portable binaries](native.sha256) · [Reproduction](../../../tests/v0.1.1-dev7/README.md)

## Contents

The AppOnly archive contains one InstrumentTuner110_Android source directory. Its only differences from dev6 are the Gradle label, the version badge, mono/mono_engine.hpp and mono/settling.cpp. Version code 19, version name 0.1.1-dev7, the single v0.1.0 history entry, the original D-drive SDK setting and the /app/release/ ignore rule were checked. No development reports, recordings, builds or tests are included in that ZIP.

The [app checks](app.log) ran on the original tree. After ZipFile verified CRCs, every archived file was rehashed. A [fresh extraction](restore.log) passed the same checks. A build from those bytes reproduced core.a, play and jobs exactly. The [three-build check](replay-check.log) also verified dev5 and dev6. The inherited reference_sources_match flag in [build.json](build.json) refers to the original v0.0.6 source inventory. It is expected to be false for this branch.

The host could not download Gradle 9.6.0 and did not have an Android SDK. The [assembleDebug attempt](android.log) stopped at the distribution fetch. Android installation, live microphone input and phone performance remain unverified. AppOnly is a source package with no APK or AAB.

## Portable tests

- The [host log](host.log) includes 36 high-register transitions, range and guide tone checks, POLY isolation, 315 daily MONO cases (259 enforced and 56 diagnostic), portable JNI serialization and all 20 legacy suites. The debug definition MODEL110_DEVICE_TRACE and production build agreed byte for byte on the transition output.
- [Legacy results](results.json) record 250 passed checks and zero failed. The 19 optional field checks that require [13 absent inputs](optional-inputs.csv) are skipped. Eleven refer to extracts from old videos and two to separately named raw samples. The three available private field recordings have an independent [complete comparison](../controls/field.csv).
- The [sanitized build](sanitize.log) ran 36 paths with 2,736 published frames using AddressSanitizer and UndefinedBehaviorSanitizer. No error was reported. Leak detection was disabled.
- The [offline viewer checks](viewer.log) exercised 156 trajectories at two chart widths, including the filters, callback selection and reference changes. JavaScript checks use Node with a simulated DOM. Android WebView rendering requires device verification.
- The [primary log](final.log), [response log](response.log), [control log](controls.log) and [follow-up log](extra.log) cover the primary captures, offset checks, controls, and off-grid scripts. The archived host results use path placeholders. Some older runners retain historical version names inside their diagnostics. The paired tables use the actual build identifiers.

## Cost measurements

The legacy 48 kHz sidecar threshold passed in the full suite and two independent runs. The [standalone rerun](sidecar.log) measured 0.61% idle, 7.46% bass and midrange, 8.06% mixed and 7.72% continuous treble. The [first run](sidecar-first.log) overlapped with report processing.

In two alternating dev6/dev7 runs, each scene was measured six times per version, reversing the run order halfway through. See [first medians](timing-first.csv), [first raw times](benchmark-first.csv), [second medians](timing.csv) and [second raw times](benchmark.csv). The largest median increase was 0.68 percentage point for a steady tone in the first run and 0.53 percentage point for bass in the second. The turn scene used 4.87% → 4.70% and 4.18% → 4.11% of one host thread. Several other scene differences changed sign between runs. This does not establish a performance gain on Android or predict power consumption.
