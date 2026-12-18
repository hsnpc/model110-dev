# Frame parity across the C++ refactor

This test compares the original v0.0.5 core with the modular core **before** the four intentional MONO fixes. The final v0.0.6 core changes phase and note decisions. Evaluate that version with `python3 tests/verify.py`.

## Reproduce the checkpoint

Run from the development kit root on Linux with Python 3.8+, g++, GNU ar and GNU patch. Set `OLD_APP` to the extracted v0.0.5 Android project. Set `APP` if the v0.0.6 project is outside the default location. The commands copy the release sources to a temporary directory and reverse `mono_changes.diff` only in that copy. Use an unmodified release as input.

```bash
set -eu
app="${APP:-../InstrumentTuner110_Android}"
old="${OLD_APP:?Set OLD_APP to the v0.0.5 Android project}/app/src/main/cpp"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cpp="$work/split"
cp -R "$app/app/src/main/cpp" "$cpp"
patch -R --batch -p1 -d "$cpp" < tests/parity/mono_changes.diff
g++ -std=c++17 -O3 -Wall -Wextra -Werror -I"$old" -c "$old/tuner.cpp" -o "$work/original.o"
ar rcs "$work/baseline.a" "$work/original.o"
mkdir "$work/objects"
find "$cpp" -type f -name '*.cpp' ! -name 'android_jni_bridge.cpp' | sort |
while IFS= read -r source
do
    object=$(printf '%s' "$source" | tr / _)
    g++ -std=c++17 -O3 -Wall -Wextra -Werror -I"$cpp" -c "$source" -o "$work/objects/$object.o"
done
ar rcs "$work/split.a" "$work/objects/"*.o
python3 tests/parity/compare.py "$work/baseline.a" "$work/split.a" --app-root "$app" --out build/parity
```

With two compatible host archives already built using the same toolchain and flags, run `python3 tests/parity/compare.py baseline.a split.a --out build/parity`. The driver uses one object compiled against the app's public header, then links each archive separately. `CXX` can select a compiler. The archive hashes may vary with object names. The test compares trace data.

## What the trace covers

- `once` and `chunks` feed identical seeded audio, including overlapping bass and high piano notes, in a single call and in blocks of 1 to 4,097 samples. The two push overloads must agree.
- `standard` and `strong` cover 44.1 and 48 kHz microphone input, beat minima, peg turns, resets, impacts and treble notes with lower-octave interference, weak tones, missing-fundamental C0, E1 and C2.
- `switch` covers pickup, reference pitch, thresholds, manual targeting, a 49-target set, MONO and six- and eight-string POLY, mute state, configuration, rate changes, clipping and non-finite samples.
- `bridge` selects a channel from interleaved float and int16 data and polls the newest result. It uses a controlled call order on one thread. Live scheduling and race conditions require separate device testing.

The first three columns identify the rate, stream and input segment. A window can contain audio from an earlier segment. The following 82 fields comprise 14 metadata fields, four MONO values, 32 harmonic values and 32 string values. Hexadecimal floating-point strings preserve signed zero. Parse them with `float.fromhex`.

Exit status zero requires matching traces and all coverage checks. With `--out`, the runner writes `baseline.tsv`, `candidate.tsv` and `summary.json`, replacing same-named files. It reports per-field differences and the first eight examples. Omitting `--out` discards temporary traces. The reference run has 3,396 direct frames and 100 bridge snapshots. See [parity-before-fixes.json](../../validation/parity-before-fixes.json).
