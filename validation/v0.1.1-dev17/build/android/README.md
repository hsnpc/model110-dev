# Android build verification · 0.1.1-dev17 A9

[Gradle log](gradle.log) · [Source audit](source.log) · [Debug APK](debug.log) · [Release APK](release.log) · [Release bundle](bundle.log) · [Bundle validation](bundletool.log)

## Build

The dev16 reference and dev17 candidate used the project's Gradle wrapper 9.6.0, Android Gradle Plugin 9.5.3, Temurin 25.0.3, Android SDK 36 revision 2, Build Tools 36.0.0, NDK 28.2.13676358, CMake 3.22.1 and Oboe 1.9.3 on Linux x86-64. The [toolchain digests](toolchains.sha256) match those of dev16. A local launcher limited Ninja to two jobs. The build kept the original flags, ABI filters, min SDK 26 and target SDK 36. The app archive retains the original Windows SDK path in local.properties. All builds used ANDROID_HOME in a working copy that omitted this file.

The [reference build](reference-gradle.log) executed 102 tasks on an unmodified copy of the archived dev16 sources, excluding the local SDK path. This log lists tasks and selected warnings from the verbose online build.

The [A8 build](previous-gradle.log) and A9 have the same Android version labels. The sole source change from A8 to A9 is the second-harmonic confidence taper in settling.cpp. All six objects for that file and the working build's package outputs were removed before the offline A9 build. Gradle executed 25 of 102 tasks and reused 77 up-to-date outputs. The [link audit](relink.csv) compares source and object digests, checks the new objects' timestamps and verifies the build IDs from the linker through both APKs and the release bundle. The [A8 to A9 comparison](a8-a9.csv) confirms that all six tuner binaries changed, including their executable and read-only data fingerprints. DEX, WebView assets, Oboe and C++ runtime binaries remained byte-identical between candidates. Use [the artifact hashes](artifacts.sha256) to identify A9. Both APKs and the app bundle passed inspection. The [source manifest](dev17.sha256) and [app inputs](inputs.sha256) identify the exact source tree. The digests identify this run only. No signing credentials or Android build tools are included.

The app kept versionCode 19 and release history 0.1.0. Relative to dev16 the only changes outside MONO are the versionName and visible version label. The Node smoke test exercises Basic and Pro settings, history, navigation and privacy handlers in English, Korean and the fallback locale.

## Package checks

Both APKs use the same application ID, launcher and two audio permissions. The audit confirms DEX and exact WebView assets, ZIP integrity, 16 KiB ZIP alignment, the CPU architecture and expected JNI exports of each native library. The Debug APK has 10 JNI exports and 16 runtime WebView interface methods. Release keeps 8 and 15 respectively. The trace observer is Debug-only. All tuner binaries and all packaged 64-bit dependencies passed 16 KiB minimum ELF load alignment. The NDK's 32-bit armeabi-v7a C++ runtime has 4 KiB minimum alignment.

The [native comparison](native.csv) records the digests of all nine native libraries in each APK and in the dev17 bundle. On all three ABIs only the tuner library changed from dev16 in both build types. The corresponding release APK and app bundle libraries are byte-identical. The comparison includes a separate digest of the ELF .text and .rodata sections to exclude changes to build IDs or debug info. Each section is prefixed with its length as an unsigned big-endian 64-bit integer. The tuner binaries from the local dev16 build differ in file digest from those in the archived dev16 report. Their source and toolchain digests match. This comparison uses the same local build path for dev16 and dev17.

Bundletool 1.18.3 validated the release bundle. Its [base manifest](base-manifest.xml) and [configuration](bundleconfig.json) match the release APK defaults and require 16 KiB alignment for uncompressed native libraries. The primary DEX matches the release APK byte for byte. The Release APK and bundle are unsigned. The Debug APK uses a temporary Android debug signature that can differ from a previously installed copy.

Gradle reported missing optional Platform Tools and deprecated features affecting a future Gradle 10 migration. The reference build also flagged deprecated Android API use in MainActivity.java. Bundletool produced a JDK deprecation warning for the protobuf implementation. The Release lintVital check completed.

## Repeat the checks

Use a clean source tree for the first check. Set ANDROID_HOME and include Build Tools and readelf in PATH. Set APP to the extracted Android project and KIT to the extracted development kit, each as an absolute path. Run from this evidence directory. Move the Windows local.properties outside the working copy if its path does not apply. With cached dependencies, add --offline to Gradle. The manifest and bundle checks assume bundletool is installed.

```sh
python3 source_check.py "$APP" "$KIT"
(cd "$APP" && bash gradlew --no-daemon --max-workers=2 :app:assembleDebug :app:assembleRelease :app:bundleRelease)
OUT="$APP/app/build/outputs"
python3 apk_check.py "$APP" "$OUT/apk/debug/app-debug.apk" debug
python3 apk_check.py "$APP" "$OUT/apk/release/app-release-unsigned.apk" release
python3 bundle_check.py "$APP" "$OUT/bundle/release/app-release.aab"
TMPDIR=$(mktemp -d)
AAB="$OUT/bundle/release/app-release.aab"
bundletool validate --bundle="$AAB"
bundletool dump manifest --bundle="$AAB" --module=base > "$TMPDIR/manifest.xml"
bundletool dump config --bundle="$AAB" > "$TMPDIR/config.json"
python3 bundle_manifest.py "$APP" "$TMPDIR/manifest.xml" "$TMPDIR/config.json"
python3 relink.py "$APP"
```

With the earlier build available, run the native comparison as follows.

```sh
python3 compare_revision.py "$OUT16/apk/debug/app-debug.apk" "$OUT/apk/debug/app-debug.apk" \
  "$OUT16/apk/release/app-release-unsigned.apk" "$OUT/apk/release/app-release-unsigned.apk" \
  "$OUT/bundle/release/app-release.aab"
```

These checks do not measure live microphone capture, rendering, latency, thermal behavior, battery use or device compatibility. No device, emulator or distribution upload was used.
