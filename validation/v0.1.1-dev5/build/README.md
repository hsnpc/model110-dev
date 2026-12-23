# Build provenance

[Source inventory](dev5.sha256) · [Previous inventory](../../v0.1.1-dev4/build/dev4.sha256) · [App archive](package.sha256) · [Portable build](build.json) · [Native digests](native.sha256) · [Rebuild from the ZIP](unpacked.log)

The app source archive has 95 files. Relative to dev4, app/build.gradle sets versionName to 0.1.1-dev5 with versionCode 19. The in-app badge matches. The only production code change is app/src/main/cpp/mono/settling.cpp. The public version history, POLY, application ID, icon, SDK settings, privacy text and interface are unchanged. The requested D-drive SDK path is in local.properties. Git ignores this file and app/release. All tests and recordings remain outside the app.

The [app check](app.log) exercises the dialogs and version history in English, Korean and the fallback locale. The [offline viewer check](viewer.log) exercises SVG creation at two widths and trial selection on a simulated Node DOM. It checks the controls, without a physical Android screen. The [Android assembleDebug attempt](gradle.log) stopped while fetching Gradle 9.6.0 because this host could not reach the distribution service. No APK or AAB was produced. NDK compilation, installation, live microphone response, on-device display, latency and power remain unverified.

## Native host

The portable C++17 core used GCC 14.2. The reference_sources_match flag in build.json compares against a much older release. The extracted final app reproduces all four core and driver digests. The debug observer build compiles 31 translation units and reproduces the same 36 [treble transitions](transitions.csv). Dev4 and dev5 match byte for byte on those transitions, [range and isolation limits](limits.csv), [daily trials](trials.csv) and [daily frames](frames.csv). All 259 guarded daily checks passed. The other 56 are diagnostics and include known failures. [AddressSanitizer and UndefinedBehaviorSanitizer](sanitize.log) covered 2,736 published frames across 36 scenarios. Leak checking was disabled.

The [first full host run](host.log) and [suite table](suites.json) retain the failed wall-clock limit during heavy concurrent playback. The 249 non-skipped checks that passed include the audio assertions. Nineteen optional legacy recordings were unavailable in the historical suite. These skips are separate from the three available private field recordings. The original sidecar check alone exceeded its timing budget. Its bass/mid, mixed and continuous-treble wall times consumed 23.41%, 22.06% and 24.39% of audio duration.

The [standalone sidecar rerun](sidecar.log) passed with no competing audio jobs. The four measured loads were 0.81% for idle, 9.32% for bass and midrange, 9.41% for mixed and 10.94% for continuous treble. The subsequent [full serial run](recheck/host.log) passed [all 20 suites](recheck/suites.json), with 250 checks passed, 19 legacy skips and no failures. All four daily CSV files matched the original run byte for byte.

## Processing cost

The [first thread timing comparison](timing.csv) and [individual observations](benchmark.csv) were collected while other workloads were running. The [repeat comparison](recheck/timing.csv) and [repeat observations](recheck/benchmark.csv) use the same alternating build order after the other audio jobs finished. Each of the seven scenes has six timed repetitions per build. The repeat median for a steady input increased from 7.25% to 8.10% of one host thread. For the turn it went from 4.90% to 4.79%, compared with 5.56% to 6.66% under concurrent load. The repeated ranges overlap. These runs do not establish an exact change on a phone.
