# Source and host checks

[Results](../README.md) · [Replay](../../../tests/v0.1.1-dev11/README.md) · [Application ZIP hash](AppOnly.sha256) · [Source file hashes](dev11.sha256)

## Identity and scope

The [95-file check](app.log) compares the app with dev10. The five edited files are the Gradle version name, the version badge in index.html, mono_engine.hpp, mono_engine.cpp and strobe.cpp. Version code remains 19. The in-app history retains only v0.1.0. The ZIP includes the previous D-drive SDK path in local.properties and retains the ignore rules for local settings and app/release. Audio, developer tests, trace results, signing material and generated Android build outputs are excluded.

Extracting the application ZIP and rebuilding the host engine reproduced the [core and both drivers](native.sha256) byte for byte, as recorded in [the second inventory](rebuilt.sha256). The [build manifest](build.json) also compares sources with a historical range-test snapshot. The false reference_sources_match flag records the difference from that older snapshot. The [primary driver](primary.json) uses the same core as the rebuilt package. The [input manifest](panel-inputs.csv.gz) identifies the 2,772 streams.

The [Gradle wrapper](gradle.log) could not fetch Gradle 9.6.0. This environment lacked a local distribution and Android SDK. The package is Android Studio source. There is no APK, AAB, emulator run, microphone latency measurement or phone thermal result.

## Correctness and coverage

- The [debug build](host.log) checks the portable observer and compares its transition log against the optimized build. The original [optional audio list](optional-inputs.csv) names 13 unavailable inputs for 19 skipped checks. Older private replays are a separate test and cannot fill these gaps.
- The [address and undefined behavior checks](sanitize.log) covered 2,736 callbacks across 36 runs. [Thirty additional sanitized runs](sanitized-paths.csv) covered 1,920 callbacks on the affected paths. The [22 reset and block checks](state.log) covered 1,408 callbacks. No sanitizer errors appeared.
- The [phase and filter observer](observer.log) retained all logged internal measurements for 120 sequences and 5,128 callbacks relative to dev9. Only the public pitch changed in 53 callbacks. The observer instrumentation is external to the app.
- [App checks](app.log) use a simulated DOM for English, Korean, fallback labels, Basic and Pro navigation and history. The [offline report reader](viewer.log) ran its 205 charts, navigation, toggles and cursor at two simulated widths in Node. A working Chromium binary was unavailable for a visual rendering check.
- The [package audit](crosscheck.log) verifies report totals and compares the final AppOnly file with its manifest. Use the commands in the replay instructions to repeat it without private audio.

## Runtime

The [concurrent run](parallel/host.log) passed 249 checks and missed one elapsed-time budget during parallel audio processing. Bass and mid, mixed, and continuous treble took 20.22%, 21.93% and 21.34% of audio time. The [full rerun](results.json) passed all 20 suites and 250 active checks with the same limits and the same engine, with 19 optional checks skipped. A separate [standalone check](sidecar.log) then measured 0.54% idle, 6.82% bass and mid, 6.76% mixed and 7.40% continuous treble. The corresponding limits were 2.50%, 12.50%, 13.50% and 15.50%.

The [paired timing table](timing.csv) reports the median thread CPU time divided by input audio duration on this host. The [individual measurements](benchmark.csv) use six observations per build in two blocks, alternating build order. The test covers idle, bass, steady pitch, a turn, modulation, treble and a repeating cycle. The dispersion within a build limits conclusions about small time differences. The result does not predict Android scheduling or battery use.
