# Build and replay record

[Validation overview](../README.md) · [Replay commands](../../../tests/v0.1.1-dev14/README.md) · [AppOnly identity](AppOnly.sha256) · [All app files](dev14.sha256)

## Android source package

The clean Android tree has 97 files. Six differ from dev13. Four are under app/src/main/cpp/mono. The remaining two are the development version label in the HTML and the version name in Gradle. The version code remains 19. The in-app history contains just the closed test entry for 0.1.0. The project includes local.properties with the existing D drive SDK path. The ignore rules cover that file and app/release/. No audio bank, validation results or test harness are included in the app.

The [source checks](source.log) include the two supported languages and a fallback locale. They run the settings and history handlers in a simulated DOM. The separate [explorer checks](viewer.log) exercise navigation, overlays, plotting and cursor selection at two widths. Neither simulation establishes Android rendering behavior.

Running the Gradle debug task on a clean extraction stopped when the wrapper attempted to fetch Gradle 9.6.0. This Linux environment also lacked an Android SDK. See [the Android log](android.log). There is no APK or AAB in this delivery. The Android toolchain, microphone path, actual device timing and thermals remain unverified.

## Native build

The host used GCC 14.2.0 with C++17, Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, the bundled libsndfile adapter and Node.js 24.24.0. [The selected native hashes](native.sha256) match the [rebuild from the extracted source](rebuilt.sha256) for the archive and both command-line drivers. In [the build manifest](native.json), reference_sources_match compares the source to the historical validation/results.json inventory. Its false value is expected for development builds.

The [recording inventory](catalog-counts.csv) covers 3,247 files, 71 instrument labels and five collections. [The input manifest](panel-inputs.csv.gz) records identities used for the controlled pitch changes. No recording bytes are needed for the offline report checks. Native replay requires the source audio.

## Checks on the selected engine

- [Host suite log](host.log) and [machine-readable results](results.json) cover 20 suites and 250 active checks with zero failures. The native suite ran with legacy field fixtures disabled. Nineteen checks requiring [13 optional inputs](optional-inputs.csv) were skipped. The available private recordings were measured independently.
- [Address and undefined behavior sanitizers](sanitize.log) covered 36 runs and 2,736 frames. A [second pass](sanitized-paths.csv) covered 20 edited original-sign inputs on six routes, 120 runs and 7,716 callbacks. The six routes were microphone, split blocks, reset, pickup, locked note and preset. The last three produced the same traces as dev13 on these inputs.
- [Original](../real/reset.csv) and [reflected](../real/mirror-reset.csv) runs compared clean streams with split or interrupted streams. All 214 comparisons matched across 13,769 callbacks.

## Timing

[The original 48 kHz sidecar budget](sidecar.log) passed on a separate run after the full-bank workers stopped. The continuous treble case took 7.05% of the available interval and idle took 0.49%. An earlier development candidate exceeded the elapsed-time budget while other workers were active. The selected build passed both the full suite and this isolated rerun. The budget and thresholds were unchanged.

[Paired thread CPU measurements](timing.csv) use [six observations per scene and build](benchmark.csv) in alternating groups of three. Each process warmed up before collection. The largest increase in the median was 0.53 percentage point for bass, from 4.56% to 5.09% of one host thread. Treble moved from 5.00% to 5.28%. The observed ranges overlap. These short runs describe host execution only.

The development-kit build stage reproduced all three native archives byte for byte. [The final cross-check](crosscheck.log) links the report sections to the selected archive and verifies the AppOnly inventory against its extracted bytes.
