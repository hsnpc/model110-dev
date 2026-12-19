# v0.0.13 MONO regression against v0.0.12

This runner uses the v0.0.12 production archive as the paired reference and a fresh v0.0.13 native build for the candidate. The [results](../../../validation/v013/regression/README.md) cover direct and transformed recordings, the legacy two-rate panel, the analysis boundaries, the original motion checks, the host suites and POLY compatibility.

## Reproduce the comparison

Run from the Dev directory with Python 3.10 or later, NumPy, SciPy, SoundFile, Bash, GNU ar and a C++17 compiler. Leave assertions enabled. Supply the original audio library with its clips.csv manifest. Use fresh absolute paths outside validation. The archived reference uses GCC 14.2.0 and corresponding host libraries. If a build or renderer differs, establish a local paired baseline before interpreting any change.

~~~sh
export APP="$(realpath ../InstrumentTuner110_Android)"
export OLD_APP="$(realpath ../InstrumentTuner110_Android_012)"
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
export BIN="$PWD/build/production13" OLD_BIN="$PWD/build/production12"
export OUT="$PWD/build/regression13" REGRESSION_BASE="$PWD/build/restored12"
export JOBS=2 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
R=tests/release13/regression
python3 tests/range/native.py --app-root "$OLD_APP" --out "$OLD_BIN"
python3 tests/range/native.py --app-root "$APP" --out "$BIN"
bash "$R/replay.sh" restore
bash "$R/replay.sh" all
python3 "$R/timing.py"
python3 "$R/isolated.py"
~~~

The timing command compares all successful trials with the subset acquired by both builds. The [isolated legacy replay](isolated.py) runs each changed source again on both drivers at both rates and routes. The restore stage verifies the compressed reference data. The reference stage checks v0.0.12 binary identities and replays 48 direct and 128 transformed trials from original audio. Every trial and frame field must match. All candidate outputs come from the supplied build.

For an optional PCM cache, set CACHE to an absolute scratch directory and run this before the full replay.

~~~sh
export CACHE="$PWD/build/range-audio"
bash tests/range8/replay.sh cache
~~~

The [priority runner](prioritized.py) evaluates the 128 tail mixtures and upper-register cases early. It uses the original renderer, native jobs driver and scoring function. It verifies the plan, catalog, renderer and PCM hashes when using the cache. The two result streams retain the original trial order. [Paired comparisons](../../release10/regression/compare.py) use the same case, mode and sample identities in both releases. The [audit](audit.py) verifies output completeness, reports new errors and reloads every changed direct or transformed input from source audio for both builds and both modes. This last step checks every field again without the cache.

For staged execution, run reference first. The independent stages are native, probes, controlled, legacy, dynamics, edges, daily, live, poly, overtones, strikes and gemini. Run audio after the three range stages, summary after all independent stages, and audit last. On Linux, creating an empty `$OUT/.workers` before launching stages enables duplicate suppression through flock and build-specific receipts. Remove only those temporary receipts after audit. Start each candidate in a separate output directory.

## Diagnostics

The fast subsets leave the release result tables untouched. The first command uses all 500 screened direct C6–C8 inputs. The next two inspect the 128 overlapping tails and three previously sensitive recordings. To replay changed or manually selected cases on a different host build, supply a CSV with a case column and optionally a panel column. The last command re-renders native cases in both profiles and prints the corresponding changes relative to v0.0.12.

~~~sh
bash "$R/replay.sh" preview all
bash "$R/replay.sh" overlap
bash "$R/replay.sh" struck
python3 "$R/prioritized.py" native --diagnose "$OUT/native-changes.csv" --jobs-driver "$BIN/jobs"
~~~

## Measurement definitions

- Direct recordings cover 3,247 inputs, including 56 original label exclusions. The screened panel has 3,191 per mode. It includes 500 C6–C8 inputs and 185 pianos within that register. Transformations cover 5,252 renderings from 409 source IDs. Renderings and repeat alignments are correlated. The older 657-clip suite overlaps the broad collection.
- The first 500 ms after onset are scored against the rendered guide. A correct frame is less than 50 cents away. Stable acquisition requires three consecutive correct readings. A clean acquisition also requires zero wrong readings in that window. No output means every frame was blank. Wrong only means there were voiced estimates with no correct frame. Missing frames include initial waiting. On overlap mixtures, a competing pitch may be audible.
- Tracks use + for correct and - for missing. Lowercase u or d indicate an octave up or down within 100 cents. Uppercase U or D indicate two octaves. The x symbol marks remaining wrong estimates.
- The integer-run audit checks wrong frames within 50 cents of the rendered guide times or divided by 2, 3, 4, 5 or 9. Three consecutive readings in the same band count as a run. Count each affected trial once per direction. A new run requires an order with a qualifying streak only in the candidate. A previously clean trial had a stable reference match and zero wrong readings. Overall counts exclude the 56 flagged direct guides. New integer runs include separate label review markers. A harmonic relationship alone cannot establish the acoustic cause of an error.
- The headline C6–C8 subsets follow original note labels. The integer-run table also groups by rendered frequency relative to the actual A4 setting. Its outer groups include pitches rounding through C2 or from C6. The middle group contains the remainder.
- [Paired timing](timing.py) separates each release’s marginal first-hit and acquisition distributions from comparisons restricted to identical successful cases. Timing measures the first correct frame and the third frame completing the first stable run. Positive paired time changes mean later detection. Joint stable and clean subsets exclude acquisitions present in only one release. Counts of gains and losses are reported separately.
- The legacy recording comparison uses two rates and direct or attenuated MIC input. It scores early and late windows independently. POLY covers 232 compatible native rows. Host measurements exclude Android capture, hardware gain, JNI polling and UI hold. The release-specific field and tuning studies use separate signals and definitions.

## Verify archived results without audio

~~~sh
bash tests/release13/regression/replay.sh verify
python3 tests/release10/regression/storage.py --archive validation/v013/regression --restore "$PWD/build/restored13"
~~~

The storage index validates uncompressed SHA-256 digests. For compact storage, identical payloads and sparse changed rows can refer to the v0.0.9 archive. The measured baseline remains v0.0.12. To package a new completed comparison, use the same storage script with `--pack "$OUT" --archive "$PWD/build/archive13"` and an empty archive directory.

## Optional historical fixtures

Both builds use the same portable Gemini configuration. The [excluded checks](../../../validation/v013/regression/skipped-checks.csv) comprise 17 checks linked to [11 historical recordings](../../gemini/fixtures-sha256.txt) and two optional harp checks. See the [Gemini instructions](../../gemini/README.md) for separate fixture-enabled replay.
