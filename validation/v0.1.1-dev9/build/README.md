# Build, comparison and source distribution

[Main report](../README.md) · [Reproduction guide](../../../tests/v0.1.1-dev9/README.md) · [AppOnly digest](AppOnly.sha256) · [Project inventory](dev9.sha256)

## Android source project

The AppOnly archive contains 95 files under InstrumentTuner110_Android. The changes from dev8 are the version name in app/build.gradle, the version shown in app/src/main/assets/index.html and the MONO implementation in app/src/main/cpp/mono/settling.cpp. The project retains version code 19, the single v0.1.0 history entry, the D-drive SDK path and the ignore rule for /app/release/. There are no testing binaries, validation files or audio samples in the application.

The [source checks](app.log) verify each expected file, the badge and version, menu navigation and the history entries in English, Korean and the fallback locale. They use a simulated DOM. A [clean extraction and build](restore.log) reproduced core.a, play and jobs byte for byte. The [four-build check](replay-check.log) verifies dev6 through dev9 for the historical comparisons. The reference_sources_match flag in [build.json](build.json) tests the much earlier v0.0.6 inventory, so its value is false for this branch. The [candidate hashes](native.sha256) identify the actual Linux build.

The [Android build attempt](android.log) stopped while fetching the Gradle 9.6.0 distribution. The host could not reach the download service and had no Android SDK. The source ZIP contains no APK or AAB. Android installation, WebView rendering, live mic and pickup behavior, temperature and device timing remain unverified.

## Portable tests

- The [host run](host.log) passed 36 treble transitions, range, guide tone, POLY isolation and 259 enforced daily MONO trials. Another 56 daily trials are diagnostic. Production and the debug observer with MODEL110_DEVICE_TRACE yielded the same transition outputs.
- The [legacy run](results.json) passed 20 suites with 250 checks and no failures. Nineteen optional checks need [13 unavailable inputs](optional-inputs.csv). Eleven are associated with historical video extracts and two are standalone sample files. The [81 direct field comparisons](../controls/field.csv) use three other available recordings.
- The [sanitized build](sanitize.log) passed 36 runs spanning 2,736 published frames under AddressSanitizer and UndefinedBehaviorSanitizer with leak detection disabled. The [state checks](state.log) compare 5,162 callbacks across 77 interruption, reset and block-size tests.
- The [offline viewer check](viewer.log) exercises 138 paired trajectories at two chart widths with profile filters and callback navigation. The [report cross-check](crosscheck.log) verifies source hashes, archive contents and measurement totals. The [checker](../../../tests/v0.1.1-dev9/verify_report.py) runs from the extracted development kit without the audio.
- The two [dev8](primary-dev8.json) and [dev9](primary.json) records identify the common movement panel and the native builds. The [detuned inputs](offgrid.json), [private field streams](field-driver.csv) and each separate study carry their own provenance. The field driver retains the historical column name sha256_18 for the candidate.
- Replays ran in stages. Some existing dev8 captures were verified and rescored. Newly added cases were played on dev8 and dev9. Intermediate launcher errors in the separate bank, control and safety jobs required rerunning affected stages. The final checks use completed output only. Each component was exercised, but a single unattended run of the combined shell script from an empty directory has not been tested.

## Timing

The independent [48 kHz sidecar check](sidecar.log) measured 0.52% of real time at idle, 6.50% on low and middle notes, 6.41% on mixed input and 7.29% on continuous treble. All four met the established host budgets. The test uses the same three skipped optional field cases already counted above.

The [first comparison](timing.csv) and [repeat](repeat/timing.csv) each measure six runs per build on seven synthesized scenes, alternating the order after three runs. The driver excludes signal generation and uses thread CPU time divided by the duration of the audio. The median difference for continuous treble was +0.41 percentage point in the first run and −0.17 in the second. The corresponding differences for bass were +0.24 and −0.34. In the turn test the differences were +0.01 and −0.03. The [individual values](benchmark.csv) and [repeat values](repeat/benchmark.csv) show run-to-run variability. Neither comparison is a measure of phone battery use or thermal throttling.
