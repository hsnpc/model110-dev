# v0.0.8 Android source verification

The [source check](source-check.json) verified version code 8 and version name 0.0.8, the About badge and the four new release notes in English and Korean. All seven earlier entries remain available. The layout test opened the compact history dialog in Basic and Pro at four viewport sizes, scrolled to the oldest entry and checked that the heading stayed fixed. Reopening the view returned to the top. Qt WebEngine and programmatic scrolling were used for these checks.

The Gradle wrapper JAR matched the digest recorded with v0.0.7. All eight Android XML files parsed. The eight native method names in MainActivity matched the JNI bridge exports in the source. Both JavaScript files passed syntax checks. All 26 portable C++ translation units compiled and linked together as a Linux shared object with warnings treated as errors. The test used the same optimization, position-independent code and math settings specified by the Android project for the portable core.

The Android SDK, NDK, Gradle distribution and Oboe build dependencies were unavailable in this environment. No APK build, Android WebView, device touch, microphone or runtime performance test is covered by this report.

[Repeat the checks](../../../tests/history8/README.md) with both optional checks enabled.
