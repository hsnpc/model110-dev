# Android build verification · 0.1.1-dev16

All three Gradle tasks passed. The debug APK, unsigned release APK and release AAB passed the package inspections described below. The offline revision build executed 27 tasks and reused 75 up-to-date tasks from the earlier candidate. It rebuilt the native library for all three ABIs in both build types. See [Gradle task summary](gradle.log), [source checks](source.log), [Debug](debug.log), [Release](release.log) and [bundle](bundle.log).

The app kept versionCode 19, minSdk 26 and compile/target SDK 36. The frozen inventory covers all 97 packaged source files. Compared with dev15, only four MONO implementation/header files and the two version labels changed. The JavaScript smoke test exercised the settings, history and privacy handlers for English, Korean and fallback locales. It runs in memory.

The build used the original Gradle wrapper 9.6.0, Android Gradle Plugin 9.5.3, Temurin 25.0.3, Android Build Tools 36.0.0, API 36 revision 2, NDK 28.2.13676358, CMake 3.22.1 and Oboe 1.9.3 on Linux x86-64. Tool downloads were cached outside the project. A scratch project omitted the Windows-only local.properties, taking its SDK path from ANDROID_HOME. Ninja used two jobs. The project, version labels, source files, ABI filters and build options were unchanged. The build directory already contained a dev15 Debug build, a partial dev15 Release warm-up and the first dev16 candidate. The final revision removed the extended handoff after a clamp. The inventory preserves the original local.properties and CRLF line endings in gradlew.bat. Gradle checked the revised sources and reran native compilation. To repeat with the listed tools and cached dependencies, set the SDK location for that machine and run the following from the app root. Omit --offline when fetching dependencies for the first time.

```sh
bash gradlew --offline --no-daemon --max-workers=1 :app:assembleDebug :app:assembleRelease :app:bundleRelease
```

Each APK audit checks its package, version, SDK range, launchable activity, three ABI directories, exported JNI names, DEX presence, exact WebView assets, ZIP integrity and 16 KiB ZIP alignment. The Debug APK uses an ephemeral Android debug key. It may require a separate test device if a differently signed package already occupies the application ID. Release outputs lack production signing. APK digests identify this run only.

All three tuner shared objects in both APKs use 16 KiB minimum load alignment. All packaged 64-bit dependencies passed the same alignment check. The NDK's 32-bit armeabi-v7a libc++_shared.so has 4 KiB alignment. JNI checks found all 10 expected Debug and 8 Release exports per ABI. The AAB passed a ZIP integrity check and contained the expected native libraries, DEX, resources, manifest and original WebView assets.

[Native digests](native.csv) confirm that every Release APK native library matches the corresponding AAB library byte for byte. In the Debug APK all three tuner libraries changed from the first dev16 candidate. The six Oboe and C++ runtime libraries stayed identical. The optional comparison script takes the previous Debug APK, revised Debug APK, revised Release APK and revised Release AAB in that order. The first candidate is not distributed here.

Gradle reported missing optional Platform-Tools and deprecated features affecting a future Gradle 10 migration. Release R8 reused its existing output, and Release lintVital ran again successfully.

The checks can be repeated after building, with SDK Build Tools and readelf on PATH. Run from this evidence directory, using absolute paths for APP, the extracted Android project, and KIT, the developer kit.

```sh
python3 source_check.py "$APP" "$KIT"
python3 apk_check.py "$APP" "$APP/app/build/outputs/apk/debug/app-debug.apk" debug
python3 apk_check.py "$APP" "$APP/app/build/outputs/apk/release/app-release-unsigned.apk" release
python3 bundle_check.py "$APP" "$APP/app/build/outputs/bundle/release/app-release.aab"
```

A build cannot verify device installation, microphone capture, end-to-end latency, rendering, power use or compatibility with a user's installed signature. No physical device, emulator or distribution upload was used.
