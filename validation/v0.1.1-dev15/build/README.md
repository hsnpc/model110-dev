# Build and verification record

[Full report](../README.md) · [Replay](../../../tests/v0.1.1-dev15/README.md) · [AppOnly archive digest](AppOnly.sha256) · [Source manifest](dev15.sha256)

## Packaged project

The Android source archive has 97 files. The changes from dev14 cover four MONO source files and the Gradle and HTML development labels. The app uses versionCode 19 and versionName 0.1.1-dev15. The first closed test at 0.1.0 remains the only public history entry. The requested D drive SDK setting is in local.properties. Both that file and the release output directory remain ignored by Git. The separate developer kit contains the tests, development notes and results.

[Source checks](source.log) exercise both languages, a fallback locale and the settings, privacy and version dialogs using the in-memory JavaScript test. [Viewer checks](viewer.log) exercised navigation, chart paths, legends and cursor selection for 866 scenarios at two widths. Neither check renders the Android application.

A debug build attempt stopped before Android compilation when the Gradle wrapper could not fetch Gradle 9.6.0. This host also lacked the Android SDK. See the [wrapper log](android.log). No APK or AAB was produced. Android installation, live microphone capture, display behavior, device performance and power consumption remain unverified.

## Host native evidence

- Linux x86-64, GCC 14.2.0, C++17, Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, the included libsndfile adapter and Node.js 24.24.0.
- A fresh extraction produced byte-identical [archive and drivers](rebuilt.sha256) to [the selected build](native.sha256). The reference_sources_match field in [the manifest](native.json) checks the old source inventory under validation/results.json. A false value is expected for a new engine revision.
- The [audio inventory](catalog-counts.csv) covers 3,247 excerpts, 71 labels and five collections. [Input hashes](panel-inputs.csv.gz) preserve the controlled panel identity. [Field streams](field-driver.csv) and [off-grid replay](offgrid.json) identify the native archive. In historical drivers the suffixes 17 and 18 refer to the original reference and candidate slots. Use the explicit version columns in the paired reports.
- [Address and undefined behavior sanitizers](sanitize.log) passed 2,736 published frames in 36 runs. [Original](sanitized-paths.csv) and [reflected](mirror-sanitized-paths.csv) follow-up checks covered 22 changed streams in 132 runs across 8,604 callbacks. Routes included microphone, split blocks, interruption with reset, pickup, locked note and preset. The three protected routes reproduced dev14 on these inputs.
- [Original](../real/reset.csv) and [reflected](../real/mirror-reset.csv) reset and block-boundary checks matched the clean replay across 104 comparisons and 6,766 callbacks.

## Host regression and load

[All 20 suites](host.log) passed 250 active checks with [zero failures](results.json). The legacy portion skipped 19 optional checks for [13 fixture files](optional-inputs.csv) that were unavailable in that layout. The separate field panels above use the recordings that could be verified.

The [first attempt](concurrent.log) ran alongside the instrument sweeps. One elapsed-time check on the 48 kHz sidecar failed with bass/mid occupancy at 12.92% of a single core. The full rerun passed the unchanged threshold. The [standalone rerun](sidecar.log) measured 0.53% idle, 6.62% bass/mid, 6.89% mixed and 7.21% continuous treble. An interrupted standalone timing session had produced no completed timing record, so the entire standalone stage was restarted.

[Paired timing](timing.csv) uses alternating runs with the same scene and core build settings, six per build for each of seven scenes. The [individual observations](benchmark.csv) include the output checksum. Percentages are host measurements relative to the audio interval, with variation between repeats. The comparisons do not predict temperature or device battery life.
