# Android source checks for v0.0.8

Run from the Dev root with the Android project in the usual sibling directory. Override the location with `--app`. The checker reads the Gradle settings, verifies the wrapper JAR, parses resource XML, compares JNI method names with the corresponding Java declarations, and checks the two JavaScript assets. It runs the v0.0.7 history tests against the new release using updated expectations in disposable copies. The original test scripts and the project stay untouched.

~~~sh
python3 tests/history8/check.py --out build/source-check.json --portable --qt
~~~

Python 3.10 or later and Node.js are required. Omit either optional switch when its dependencies are unavailable.

- `--portable` compiles all files from the portable CMake manifest together into a Linux host shared library using GNU C++17 with warnings as errors. The command accepts CXX for the compiler path. JNI, Oboe and Android-specific linking require the Android toolchain.
- `--qt` opens the bundled assets in Qt WebEngine through 3D Slicer. See the [original layout check](../history/README.md) for requirements. This verifies the history window in both languages and modes, checks scroll position programmatically and tests navigation with the existing handler checks.

These source checks do not build an Android package. Repeat the Android build and test on hardware to verify Android WebView, touch input and microphone behavior.
