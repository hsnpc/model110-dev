# MODEL 110 · v0.0.12 replay guide

[Results](../../validation/v012/README.md) · [Implementation notes](../../docs/v012/RELEASE.md) · [Offline event comparison](../../validation/v012/index.html)

## Verify an extracted release

Use the extracted development directory as the working directory. Keep the original AppOnly ZIP for the optional archive check. The regular check uses Python 3.11+ with assertions enabled. Rescoring also requires NumPy, SciPy and SoundFile. Temporary files go to a fresh directory. Run against the unchanged extracted files before editing or converting line endings.

~~~sh
python3 tests/release12/check_release.py --zip ../InstrumentTuner110_Android_v0.0.12_AppOnly.zip --rescore
~~~

The check verifies release file hashes, public app files, build identifiers and the exact archive inventory. Rescoring reconstructs numerical kalimba results and the viewer, checks injected controls, restores historical data, compares the other field recordings and regenerates the protection, octave and cost summaries. It works without private recordings. To check just the Dev inventory and stored identifiers, omit both flags. The stored digests detect accidental file changes. They provide no independent signature of authorship.

## Rerun on source

Use a Linux host with Python, a C++17 compiler and GNU ar. Install NumPy, SciPy, SoundFile, FFmpeg, Node.js and JDK 17 as needed. The actual recordings, sample libraries and local binaries stay outside this kit. To compare different code or a different compiler, rebuild both sides and keep the old results intact. The host uses a mono PCM stream and emulates microphone gain where indicated. Android HAL processing, device scheduling and display delay require separate measurement.

~~~sh
export OLD_APP="$(realpath ../InstrumentTuner110_Android_011)"
export APP="$(realpath ../InstrumentTuner110_Android)"
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
export OLD_BIN="$PWD/build/production11" BIN="$PWD/build/production12"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p build
python3 tests/range/native.py --app-root "$OLD_APP" --out "$OLD_BIN"
python3 tests/range/native.py --app-root "$APP" --out "$BIN"
~~~

| Panel | Purpose |
|---|---|
| [Kalimba](kalimba/README.md) | Verify guides and acoustic labels, re-run the complete recording on the original grid and at two other offsets, and score losses and delays |
| [Isolated changes](decisions/README.md) | Compare candidate admission, the switch, low-pitch checks and the octave path on unpadded input |
| [Independent attacks](attacks/README.md) | Test pitch changes on isolated instrument recordings, physical alternatives, weak fundamentals and multiple A4 settings |
| [Octave conflicts](octave/README.md) | Inspect the distinction between an actual higher attack, a re-strike and a changing overtone |
| [Other field recordings](field/README.md) | Compare the two chromaharps and piano on the same analysis starts as v0.0.11 |
| [Tuning and beating](protection/README.md) | Check reference motion, strobe bands, older recordings, bass, harmonics and controls |
| [Regression](regression/README.md) | Reproduce the instrument corpus, transformed sources, legacy, daily, POLY and Gemini checks |
| [CPU and storage](cost/README.md) | Inspect callback CPU time, ordinary C++ allocation calls and object size on a Linux host |
| [Version history](../history12/README.md) | Check Java, JavaScript, bilingual navigation, dialog scrolling and the portable C++ core |
| [Device trace](../release11/device/README.md) | Collect a synchronized debug capture on a real phone |

The sanitizer run uses a separate instrumented build. The archived Linux run disabled leak detection. The viewer test requires Slicer 5.12 with Qt WebEngine on Linux and supports SLICER_BIN. It checks navigation, both scoring deadlines and all six filters at four viewport sizes.

~~~sh
DETECT_LEAKS=0 bash tests/release10/output/sanitize.sh
python3 tests/release12/dashboard.py validation/v012/kalimba build/inspector.html
bash tests/release12/check_view.sh build/inspector.html
~~~
