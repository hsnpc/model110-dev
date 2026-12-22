# App, build and verification

[App inventory](dev4.sha256) · [Prior inventory](../../v0.1.1-dev3/build/dev3.sha256) · [App ZIP digest](package.sha256) · [External inputs](inputs.sha256) · [Portable build](build.json) · [Host digests](native.sha256)

The 95-file source archive uses version code 19 and version name 0.1.1-dev4. The existing Windows SDK location is present in local.properties. Git ignores that file and app/release. The version label and badge, core source list and five MONO source or header files are the only changes from dev3. There is one public closed-test entry per language. The source archive excludes the test kit, validation data, native build products and recordings.

The [app check](app.log) exercises the existing dialogs and version history in English, Korean and the fallback locale. The [viewer check](viewer.log) uses simulated DOM elements in Node to generate both widths, navigate between trials and select the focused examples. These checks do not include a physical screen or browser rendering.

The original native builder compares source hashes with the early validation/results.json manifest. Its reference_sources_match flag is false for this development release. The portable C++17 archive was built with GCC 14.2 from 30 source files. The extracted app ZIP reproduced the final core, play and jobs hashes. The development trace build includes device_trace.cpp in addition to the portable core. Trace instrumentation used for the internal cycle analysis was compiled separately outside the app.

The [Android assembleDebug attempt](gradle.log) stopped while retrieving the Gradle 9.6.0 distribution. This host had no cached copy and the network route to services.gradle.org failed. No Android package was produced. NDK compilation, installation, microphone capture, phone power consumption, end-to-end latency and on-device rendering remain unverified.

## Host results

The [host run](host.log) passed all 36 treble transitions, MONO range and POLY isolation checks, guide tone tests, pre-gain and JNI frame checks. All [315 daily trials](trials.csv) ran, with 259 guarded and 56 diagnostic cases. The [20 historical suites](suites.json) passed 250 individual checks. Nineteen optional legacy recordings were unavailable and explicitly skipped. Their results are unknown. The three field performances in the movement test use separate inputs. The [48 kHz sidecar](sidecar.log) passed its original timing limits. The wall-clock timing test shares the host with other processes. A preliminary run of the discarded five-hop version exceeded the timing limit during concurrent playback. These wall-clock measurements are load-sensitive.

The host and trace-enabled binaries produced identical [treble transitions](transitions.csv). The transitions, [range results](limits.csv), daily trial table and [daily frames](frames.csv) all match dev3 byte for byte. The [sanitizer replay](sanitize.log) ran 36 scenarios and 2,736 published frames under AddressSanitizer and UndefinedBehaviorSanitizer. Leak detection was disabled.

## CPU measurements

The [thread CPU experiment](benchmark.csv) divides measured CPU time by the five-second duration of each 48 kHz input. There are six timed repetitions per scene per build in two blocks with reversed order and a warm-up at the start of each block. Input construction is excluded. The benchmark records a simple sum of published frequencies to expose changes in the workload. [Median costs and ranges](timing.csv) are percentages of one host core. No Android device cost or thermal conclusion follows from these numbers.

Two runs show substantial variation. The first overlapped the last bank scoring jobs. Median modulation cost rose from 5.167% to 6.228%. In a second run after the heavy playback, it fell from 5.151% to 4.607%. Only the delayed 2.2 Hz cycle changed the sum of output frequencies. On that signal the two pairs were 5.320% to 5.313% and 4.919% to 4.999%. The direction did not repeat. The tests do not support a consistent speedup or a precise estimate of added cost. [Second run](repeat-benchmark.csv) · [Second medians](repeat-timing.csv)
