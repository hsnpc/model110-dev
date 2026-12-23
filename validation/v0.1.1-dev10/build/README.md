# Source and host validation

[Report](../README.md) · [Repeat the measurements](../../../tests/v0.1.1-dev10/README.md) · [AppOnly SHA-256](AppOnly.sha256) · [Source inventory](dev10.sha256)

The 95 Android source files include version code 19, version name 0.1.1-dev10, the visible badge, and the single v0.1.0 closed-test history entry. The original Windows SDK location and the ignore rule for /app/release/ are retained. Against dev9 only app/build.gradle, app/src/main/assets/index.html, mono_engine.hpp, mono_engine.cpp and strobe.cpp changed. No private recordings, debug data, new host test files or prebuilt libraries enter the source ZIP.

The [source check](app.log) exercises JavaScript syntax, English, Korean and fallback labels, navigation and the history display using a simulated DOM. The [extraction test](restore.log) checks that rebuilding the portable engine and both host players from the delivered ZIP yields matching binary digests. The [native identity](native.sha256) is the candidate used in all final comparisons. The reference_sources_match field in [build.json](build.json) compares against an older release manifest and is expected to be false.

The [Android build attempt](android.log) stopped during download of the Gradle 9.6.0 distribution. This host had no usable Android SDK or cached distribution. No APK, AAB, phone runtime or Android thermal performance is certified.

## Reproducibility

- [Baseline](primary-dev9.json) and [candidate](primary.json) identify the engines, drivers and shared replay scripts. The [roster](roster.csv) and [dev9](panel-dev9.csv.gz) and [dev10](panel-inputs.csv.gz) manifests retain per-input and per-result hashes. The earlier 0.1.1-dev9 captures were rescored against the previous report. The two input lists agree apart from five output hashes.
- [Observer identity](observer.log) compares the same 120 traces from both builds. Diagnostic source copies were linked only in scratch. Their standard outputs were checked against native captures before internal observations were retained.
- [Private streams](field-driver.csv) use the legacy column sha256_18 for the candidate. Compare dev9 and dev10 in [field.csv](../controls/field.csv). The older driver comparisons in the raw logs refer to an earlier release. The [off-grid manifest](offgrid.json) identifies the separate travel checks.
- [Address and undefined behavior sanitizers](sanitize.log) covered 2,736 callbacks across 36 runs. The [affected input checks](sanitized-paths.csv) add 1,920 callbacks in 30 runs. MIC, reset and split calls agree within the candidate. Pickup, preset and fixed-target cases retain the dev9 results. [Twenty block and reset checks](state.log) test the affected paths at the correction boundaries.
- The [viewer test](viewer.log) exercises case selection, all four groups, scale, cursor and trace generation at two simulated widths in Node. It is a logic check. It does not test browser rendering on a phone.
- The [report checker](crosscheck.log) verifies counts, source identity, evidence and control results from the two extracted archives. The [integrity manifest](../checksums.sha256) covers the current release and updated indexes. The cumulative archive retains the previous index files under docs/inventories.

## Portable tests and timing

The [isolated host run](host.log) passed all 20 suites and all 250 available checks. The [optional input list](optional-inputs.csv) records 13 unavailable historical fixtures affecting 19 checks. The private stream audit above runs independently. The host battery also exercised 315 trials (259 guarded and 56 diagnostic), range, POLY, guide and treble checks. The limits, trial, frame and transition tables matched between runs.

The [parallel run](parallel/host.log) passed 249 checks and exceeded one wall-clock budget during concurrent processing. Bass/mid, mixed and continuous treble took 23.17%, 29.81% and 27.25% of audio time. With the same limits (12.5%, 13.5% and 15.5%), the suite passed in isolation. An additional [standalone run](sidecar.log) measured 7.74%, 8.05% and 8.38% respectively. The loaded result is retained for inspection.

The [paired timing test](timing.csv) and [repeat](repeat/timing.csv) each use six measurements per build and scene with alternating order. Medians measure thread CPU time as a fraction of audio time. Differences across the seven scenes ranged from -0.044 to +0.331 percentage points in the first run and -0.468 to +0.272 in the repeat. Treble increased by 0.050 and 0.106 points. The dispersion limits conclusions about small changes. These are portable host measurements only.
