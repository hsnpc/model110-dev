# v0.0.13 About and project checks

Run from the extracted development kit with Python 3 and Node.js. The optional layout check uses Slicer 5.12 and its Qt WebEngine. The portable build requires a Linux C++17 compiler.

~~~sh
python3 tests/history13/check.py --app ../InstrumentTuner110_Android --out build/history13.json --qt --java --portable
~~~

The script copies the relevant project files into a temporary directory and runs the existing About tests with updated release expectations. It checks release order, Gradle versions, wrapper integrity, XML, Java and JNI method names and signatures, JavaScript syntax, English fallback text, Korean translations and dialog navigation. The JSON includes the latest notes and SHA-256 digests of the tested web assets and app Gradle file.

With --java, a JDK 17 or later parses the app sources as Java 17. This checks syntax only. Android classes are unavailable to this parser.

With --qt, Basic and Pro each run once per language. Each viewport checks the exact translated text of every new entry, dialog bounds, the fixed header, scrolling to the oldest entry and resetting to the top. Layout uses programmatic scrolling. Touch gestures, Android WebView and APK packaging require separate Android validation.

With --portable, the host links the CMake list of portable DSP sources with strict warnings. This excludes the Android JNI bridge, debug device trace and Oboe.
