# Build and delivery checks

[AppOnly digest](AppOnly.sha256) · [All 95 source files](dev8.sha256) · [Portable binaries](native.sha256) · [Reproduction](../../../tests/v0.1.1-dev8/README.md)

## Contents

The AppOnly archive contains one InstrumentTuner110_Android source directory. Its only differences from dev7 are the Gradle label, the version badge, mono/mono_engine.cpp, mono/mono_engine.hpp and mono/settling.cpp. Version code 19, version name 0.1.1-dev8, the single v0.1.0 history entry, the original D-drive SDK setting and the /app/release/ ignore rule were checked. No development reports, recordings, builds or tests are included in that ZIP.

The [app checks](app.log) ran on the original tree. After ZipFile verified CRCs, every archived file was rehashed. A [fresh extraction](restore.log) passed the same checks. A build from those bytes reproduced core.a, play and jobs exactly. The [four-build check](replay-check.log) verifies the two reference engines from dev5 and dev6 as well as dev7 and dev8. The inherited reference_sources_match flag in [build.json](build.json) refers to the original v0.0.6 source inventory. It is expected to be false for this branch.

The host could not download Gradle 9.6.0 and did not have an Android SDK. The [assembleDebug attempt](android.log) stopped at the distribution fetch. Android installation, live microphone input and phone performance remain unverified. AppOnly is a source package with no APK or AAB.

## Portable tests

- The [host log](host.log) includes 36 high-register transitions, range and guide tone checks, POLY isolation, 315 daily MONO cases (259 enforced and 56 diagnostic), portable JNI serialization and all 20 legacy suites. The debug definition MODEL110_DEVICE_TRACE and production build agreed byte for byte on the transition output.
- [Legacy results](results.json) record 250 passed checks and zero failed. The 19 optional field checks that require [13 absent inputs](optional-inputs.csv) are skipped. Eleven refer to extracts from old videos and two to separately named raw samples. The three available private field recordings have an independent [complete comparison](../controls/field.csv).
- The [sanitized build](sanitize.log) ran 36 paths with 2,736 published frames using AddressSanitizer and UndefinedBehaviorSanitizer. No error was reported. Leak detection was disabled.
- The [offline viewer checks](viewer.log) exercised 183 trajectories at two chart widths, including the filters, callback selection and reference changes. JavaScript checks use Node with a simulated DOM. Android WebView rendering requires device verification.
- The [reset checks](state.log) use 32 block and state comparisons over 2,048 callbacks. The [report check](crosscheck.log) compares recorded counts, native digests, both source inventories and the AppOnly archive. The [source code of the check](../../../tests/v0.1.1-dev8/verify_report.py) can run directly from the extracted kit.
- The retained Android files include the previous local SDK path. The portable tests compile C++ with a Linux compiler. They do not link the Android libraries or measure the microphone and browser bridge on a phone.

## Runtime and replay notes

The [first run](host-loaded.log) had 249 successful checks. Its only failure was the elapsed-time budget with the other replay workers active. Continuous treble reached 20.84% of real time against a 15.50% limit. Without changing the code, fixtures or budget, the complete rerun returned 9.94%. It reproduced the transition, range, daily trial and frame tables from the first run byte for byte. A [separate timing check](sidecar-parallel.log) reached 10.59%. Both passing measurements used the normal host build with fewer jobs competing for CPU time.

The [dev7](primary-dev7.json) and [dev8](primary.json) movement identities, [off-grid run](offgrid.json), [field streams](field-driver.csv), safety drivers and seven transfer manifests identify the native archives used in the comparisons. The field driver retains its historical column names. Its sha256_18 column is the tested dev8 stream digest. The release comparison in [field.csv](../controls/field.csv) uses the two actual engine names.

The validation ran in separate stages. A missing dev7 array cache interrupted one control comparison. Restoring the corresponding bass and swell arrays allowed the comparison to complete without changing either input. Editing the working replay script during execution also interrupted the surrounding batch after the primary and off-grid captures. All reports were checked from completed stage outputs. The packaged script was syntax-checked and the individual procedures were exercised. A fresh unattended invocation of the full batch on another machine remains unverified.

After all bank workers finished, a [fresh 48 kHz run](sidecar.log) measured 0.51% idle, 6.90% on bass and middle notes, 6.57% on mixed material and 7.51% on continuous treble. All four passed the unchanged thresholds. The [final comparison](timing.csv) uses one thread, excluding input generation. Each of seven scenes ran six measured times per build with the execution order reversed after three rounds. The [raw figures](benchmark.csv) show overlap in most scenes. The largest median increase was 0.16 percentage point on the steady scene. The turn scene fell from 4.19% to 3.64%. The [earlier medians](timing-parallel.csv) and [individual times](benchmark-parallel.csv) observed while bank workers ran show why these small timing differences need independent checks on the phone. These are host measurements only.
