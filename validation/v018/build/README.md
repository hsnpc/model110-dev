# Build identity

[Release build metadata](build.json) · [Host checks](checks.txt) · [Sanitizers](sanitizers.txt) · [Source files](../app-files.sha256)

The portable comparison uses GCC 14.2 on Linux x86-64, GNU ar and the unmodified 29-unit CMake core list. The v017 and v018 archive SHA-256 digests begin with 36760993 and 5888c3fc respectively. The historical reference_sources_match flag compares source files to the much earlier source inventory retained by the original host harness. A false value is expected.

The history harness runs the application handlers under Node with a minimal DOM. It checks English, Korean, fallback language, Basic and Pro navigation, version order, scroll reset and height and overflow declarations. The debug observer is compiled separately. The GCC safety probe runs address and undefined behavior instrumentation. LeakSanitizer could not enumerate processes in this environment and was disabled on the repeat. Memory leaks were not tested.

The Android Gradle wrapper failed while retrieving Gradle 9.6.0 from services.gradle.org. The host had no cached distribution or Android SDK. The installed Java runtime was OpenJDK 21. The exception occurred before Android compilation. No APK, AAB, signed artifact, WebView rendering, hardware capture or device performance claim is included. The source archive preserves the original local.properties path on drive D and the existing ignore entries.
