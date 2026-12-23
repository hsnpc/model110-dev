# Build and verification record

[Report](../README.md) · [Test entry point](../../../tests/v0.1.1-dev13/README.md)

The [source inventory](dev13.sha256) contains 97 project files including the local Android SDK setting, Gradle wrapper and project ignore list. The only changes relative to dev12 are two MONO translation units and the two version labels. The [AppOnly checksum](AppOnly.sha256) identifies the exact ZIP. The [app audit](app.log) checks English, Korean and fallback content in Basic and Pro, the version label, the single closed-test history entry, and the privacy and back actions in a simulated environment.

## Native checks

The [build](build.json) records the host compiler, source list and native hashes. The reference_sources_match flag refers to the historical reference tree in the earlier test runner. The [native hashes](native.sha256) match the [rebuild from the extracted project](rebuilt.sha256) for the engine and both test executables. The [long panel](primary.json) used that engine. The [panel input index](panel-inputs.csv.gz) identifies the PCM buffers and output streams.

- [ASan and UBSan](sanitize.log) passed on 36 baseline runs and 2,736 published callbacks. [Additional sanitized testing](sanitized-paths.csv) exercised all 35 changed inputs on six routes including splitting, resetting, pickup, locked and preset controls. The 210 runs covered 13,512 callbacks with no route-specific changes to the pickup, locked or preset records.
- [Reset and split checks](../real/reset.csv) passed 150 comparisons covering 9,652 post-reset or block-split readings. The [viewer check](viewer.log) covered all 613 plot paths at two widths using a simulated DOM.
- [The first host run](concurrent-host.log) ran concurrently with full audio replay. The original 48 kHz CPU test uses elapsed time. Bass/mid and continuous treble exceeded the limits in that run. Its failure is preserved. The standalone pass uses the same source and thresholds. The [host summary](results.json), [standalone budget](sidecar.log) and [alternating CPU samples](timing.csv) describe different tests. The benchmark alternates build order for six measurements per build and scene. Results apply to the host only.
- [The optional legacy inventory](optional-inputs.csv) lists 19 fixture checks on 13 named files that were skipped. The available private audio was exercised separately with independent manifests. Those checks do not replace the missing legacy fixture assertions.

## Android limit

The [Gradle attempt](gradle.log) stopped while downloading the Gradle 9.6.0 wrapper distribution. This environment lacks a usable Android SDK and the required network access. No APK or AAB was built, signed, uploaded or tested on a handset. The portable tests compile and replay the C++ core and verify the packaged project content. They cannot establish device microphone, rendering, latency, power or thermal behavior.

### Results and execution notes

All 315 daily MONO trials were exercised, including 259 guarded and 56 diagnostic cases. All 20 legacy suites passed on the second full run with 250 active checks passed, 19 optional fixture checks skipped and zero failures. The separately executed 48 kHz budget check measured 0.50% idle, 6.64% bass/mid, 6.82% mixed and 7.36% continuous treble, below the original 2.50%, 12.50%, 13.50% and 15.50% thresholds. The host was shared. Compare these values only within their test conditions.

The first batch wrapper reported a shell parsing error after writing complete main and range captures. A clean serial scoring pass used the saved native outputs. Input integrity checks cover the full frame and trial counts. The updated runner passes Bash syntax validation. The original timing failure remains in the concurrent log.

The [private field driver](field-driver.csv) uses historical column labels inherited from the v0.0.17/18 harness. Its candidate column sha256_18 is the dev13 output in this run. The [three-build comparison](../controls/field-compare.csv) uses explicit names. The [off-grid receipt](offgrid.json) records the same core hash. The [catalog checksum](audio.sha256) identifies the bank whose [counts](catalog-counts.csv) were checked against the source file hashes.

The full bank replay retained 69,390 starts, 4,841,472 callbacks, 10,504 shifted range probes and 6,240 treble-level inputs. Acquisition labels and timing were checked separately from the MONO frequencies. The baseline arrays and the clean candidate capture were used for the final aggregate tables.
