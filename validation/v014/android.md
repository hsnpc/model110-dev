# MODEL 110 v0.0.14 · Android compatibility

**Source checks passed. Android build, Play acceptance and device behavior remain unverified.** The Gradle wrapper started under OpenJDK 21, then the distribution request for Gradle 9.6.0 failed with “Network is unreachable” before project configuration. This host has no cached Gradle distribution, Android SDK platform, NDK or emulator. There is no APK or AAB from this run.

## Package settings

| Property | v0.0.13 | v0.0.14 |
|---|---|---|
| Application ID | com.model110.tuner | com.model110.tuner |
| compileSdk / targetSdk / minSdk | 34 / 34 / 26 | 36 / 36 / 26 |
| Version code / name | 13 / 0.0.13 | 14 / 0.0.14 |
| Native ABIs | arm64-v8a, armeabi-v7a, x86_64 | Unchanged |
| Android Gradle plugin / wrapper | 9.5.3 / 9.6.0 | Unchanged |
| CMake / Oboe | 3.22.1 / 1.9.3 | Unchanged |

Android Studio needs the Android 16 SDK Platform for API 36 on the build machine. The [AGP 9.5 compatibility table](https://developer.android.com/build/releases/agp-9-5-0-release-notes) gives Build Tools 36.0.0, Gradle 9.6.0, JDK 17 and a default NDK of 28.2.13676358. The existing D-drive SDK location in the ignored local.properties is unchanged. The app ID and signing workflow are preserved.

## Behavior changes

- The activity applies system bar and cutout padding to the native root. On API 30 and later it now clears those handled insets before passing the remaining information to the WebView, including keyboard changes. This avoids applying safe-area padding a second time in CSS. Android 15 and above draw the theme behind the system bars with system icon appearance set by the existing controller. Older versions keep the legacy color path. See [Android 16 behavior changes](https://developer.android.com/about/versions/16/behavior-changes-16), [WebView inset guidance](https://developer.android.com/develop/ui/views/layout/webapps/understand-window-insets) and [edge-to-edge system bars](https://developer.android.com/develop/ui/views/layout/edge-to-edge).
- The manifest explicitly enables the modern Back callback for the activity. On API 33 and later the existing dispatcher now changes registration only on actual interception changes. Destruction unregisters any active callback. Standard system Back remains available when the WebView has nothing to close. The older Back path is retained. See [predictive Back](https://developer.android.com/guide/navigation/custom-back/predictive-back-gesture).
- A USB or line routing callback used to be able to reopen the recording stream while paused. Routing now waits for a resumed activity. A WebView capture request arriving while paused waits for resume and retries through the existing permission callback. Stop cancels the deferred request. The app keeps its foreground microphone permission and existing native audio implementation.
- The native target now passes both common and maximum 16 KB page flags to the linker. The existing flexible page argument remains. NDK r28 and [Oboe 1.9.3](https://github.com/google/oboe/releases/tag/1.9.3) already support 16 KB builds. The final binaries, packaged dependencies and generated APKs still need independent inspection. See [Android page size guidance](https://developer.android.com/guide/practices/page-sizes).

## Host checks

- Parsed all eight Android XML files, verified the package ID, SDK values and version fields, and matched the ten JNI signatures. Compared the wrapper, root build script, Gradle properties, README, local.properties and ignore file against v0.0.13.
- Compiled the activity with Java 17 source and target settings against temporary Java stubs. Replaced JNI calls with counters in a disposable test copy. Simulated API branches 26, 30, 33, 34, 35 and 36 passed checks for insets, callback registration, permission denial and grant, pause and resume, USB changes, stop and failed start. This exercises Java control flow only. Android API linkage, asynchronous callback timing and WebView rendering require actual Android runs.
- The [alignment checker](../../tests/release14/android/check_alignment.py) passed three [synthetic test groups](../../tests/release14/android/test_alignment.py) covering ELF headers, dependency alignment, APK offsets, absent libraries and AAB configuration responses. A separate tiny Linux x86_64 shared object linked with both page flags had four load segments at 16,384-byte alignment according to readelf and the checker. This host probe does not establish packaged Android compliance.

## Verify the final Android release

1. In the Android project, run `gradlew.bat :app:assembleDebug :app:bundleRelease`. Use the existing upload key for the Play release. Inspect the final manifest for the expected package, SDK and version fields.
2. Check the actual release AAB and a universal APK generated from that bundle. The example runs from the development archive with the artifacts and bundletool JAR in the current directory.

```powershell
python -B tests/release14/android/test_alignment.py -v
java -jar bundletool.jar build-apks --bundle=app-release.aab --output=release.apks --mode=universal
python -m zipfile -e release.apks generated
python -B tests/release14/android/check_alignment.py --bundletool bundletool.jar app-release.aab generated/universal.apk
& 'D:\Android\SDK\build-tools\36.0.0\zipalign.exe' -c -P 16 -v 4 generated/universal.apk
```

The checker expects all three project ABIs and the tuner and shared C++ runtime in each. It inspects any additional native libraries present, including shared Oboe when packaged. It checks each 64-bit ELF load segment, stored APK library offsets and the bundletool alignment request. Compressed entries are reported separately. A single device-specific split lacks the full ABI set. Use a universal APK for this check. The checker performs no signing or uploads.

3. On a 16 KB emulator or device confirm `adb shell getconf PAGE_SIZE` returns `16384`. Install and test a release build. Repeat on a 4 KB device and an older supported Android version.
4. Check portrait and landscape cutouts, gesture and three-button navigation, light and dark themes, the keyboard inside a preset editor, Back from nested dialogs, and normal Back with all dialogs closed. Include resize and split-screen behavior.
5. Exercise permission denial and retry, start and stop, USB attach and detach with the tuner open and paused, resuming to the intended input, and background microphone state. Verify MIC and LINE capture, strobe, guide tone and mute on hardware. Check release startup after shrinking and debug-only trace separation.
