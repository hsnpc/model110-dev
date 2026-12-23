# Source and verification record · 0.1.1-dev12

[Report](../README.md) · [Replay instructions](../../../tests/v0.1.1-dev12/README.md) · [Source ZIP digest](AppOnly.sha256) · [File inventory](dev12.sha256)

## Delivery

The [AppOnly check](app.log) compares 97 files with dev11. The Gradle version name is 0.1.1-dev12, version code 19. The in-app version label shows v0.1.1-dev12 and the only public history entry remains 0.1.0. The native source list, MONO engine header and source, strobe implementation and two new partial motion files account for the six engine files. The other two changes are the version name and version badge. The source package retains the user's ignored Windows SDK configuration and the release-output exclusion. Keep the cumulative development archive outside the app tree.

The [manifest](build.json) identifies the engine, compiler and source list. The reference_sources_match field describes equivalence to an earlier source inventory. It is expected to be false on an edited build. The [original core and drivers](native.sha256) and [fresh rebuild](rebuilt.sha256) from the extracted ZIP have identical hashes. The two deliberately modified [component study archives](isolation.csv) are temporary controls. Neither is shipped as an executable.

The [Android debug build attempt](gradle.log) stopped while fetching Gradle 9.6.0. The network route was unavailable, and the host had no local Android SDK/NDK or cached distribution. This delivery contains Android Studio source. APK and AAB generation, the device microphone, handset CPU cost and visual checks in Android remain unverified.

## Portable checks

- [Host run](host.log) and [machine-readable results](results.json) cover the portable debug observer and release engine. The debug transition trace is checked against the optimized build. The [optional input inventory](optional-inputs.csv) accounts for 19 skipped checks requiring 13 absent older fixtures. The three current field inputs and twelve other videos in the report are separate replays.
- [Address and undefined behavior checks](sanitize.log) covered 36 runs and 2,736 published callbacks. The [additional sanitized runs](sanitized-paths.csv) cover 132 runs and 8,454 callbacks through edited cases and route controls. The [reset and split checks](state.log) compare 102 runs and 6,532 post-reset or split callbacks.
- The [observer](observer.log) compared 5,128 callbacks on 120 traces against dev9. Seventy-one public frequency readings differed. All other internal fields logged by this instrumentation matched. This instrumentation is compiled from temporary copies.
- [Audio identities](audio.sha256) cover the separate bank. [Primary inputs](panel-inputs.csv.gz) preserve each stimulus and output digest. Field inputs have their [own manifest](field.sha256). Column names ending in 17 and 18 in the inherited [field driver inventory](field-driver.csv) name legacy slots. Use the [explicit dev10 through dev12 comparison](../controls/field-compare.csv) for version pairs.
- App checks use Node with a simulated DOM for English, Korean, fallback, history and navigation. The [offline report check](viewer.log) exercised 468 charts, controls and cursor positions at widths of 977 and 303 pixels. No working local Chromium binary was available for a screenshot. A browser test is included for environments with Playwright and Chromium.
- The [portable cross-check](crosscheck.log) verifies the delivered AppOnly digest, source inventory and report totals. Run it on the extracted Dev folder with the source ZIP as its argument.

## Timing

The [one-thread benchmark](timing.csv) alternates dev11 and dev12 in two passes, reversing their order. The [six samples per scene and version](benchmark.csv) report thread CPU time as a percentage of audio duration. The [separate 48 kHz check](sidecar.log) keeps the original wall-clock threshold. These are x86-64 host diagnostics. Thermal behavior and power consumption on a phone cannot be inferred from them.

The full run passed 20 of 20 suites with 250 active checks passed, 19 optional checks skipped and no failures. The separate wall-clock check measured 7.19% for bass/mid, 7.22% for mixed content and 7.65% for continuous treble. In the alternating comparison, the largest median increase was about 0.30 percentage points on a steady tone, from 4.99% to 5.28%. The varied cycle decreased from 3.63% to 3.37%. Single-host scheduling and frequency scaling limit the interpretation of small differences.
