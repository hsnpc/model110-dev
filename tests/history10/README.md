# Version 0.0.10 metadata and About history check

Run with Python 3, Node.js and the app project extracted alongside the Dev kit:

```sh
python3 tests/history10/check.py --app ../InstrumentTuner110_Android --out build/history10.json --qt --portable
```

The static checks cover Gradle versionName/versionCode, the wrapper JAR, XML, JNI name parity, JavaScript syntax, English and Korean navigation, release ordering and scroll declarations. The optional Qt WebEngine check uses the existing Slicer-based test with four viewport/language/mode combinations. The optional portable build compiles and links the 26 core sources with strict C++17 warnings. Neither option builds an Android APK or executes the Android WebView on a device.
