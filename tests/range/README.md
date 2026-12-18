# Reproduce the expanded MONO baseline

This kit uses Linux, Python 3.12, a C++17 compiler and GNU ar. The recorded build used g++ 14.2.0, NumPy 2.3.5, SciPy 1.17.0 and SoundFile 0.14.0. All replay inputs are in the expanded audio ZIP. The Android SDK is unnecessary. Place the three extracted folders in one parent. Run these commands in Bash. Use a fresh directory for each experiment. Do not mix an old player or manifest with the expanded clips.

## Unmodified reference run

Run from the development kit root. Set APP to the folder containing app/ if the default differs. A candidate checkout can be substituted for the app. The results stored in validation/range are the frozen v0.0.6 baseline.

~~~sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install numpy==2.3.5 scipy==1.17.0 soundfile==0.14.0
APP=../InstrumentTuner110_Android
AUDIO=../InstrumentTuner110_RealAudio
R=tests/range
OUT=build/full
B=build/range
python3 "$R/native.py" --app-root "$APP" --out "$B"
mkdir -p "$OUT"
cp validation/range/{catalog,native,probes}.csv "$OUT/"
for bank in native probes
do
  python3 "$R/run.py" --build "$B" --audio "$AUDIO" --plan "$OUT/$bank.csv" --out "$OUT/$bank"
done
python3 "$R/controlled.py" --build "$B" --out "$OUT/controlled"
python3 "$R/report.py" --root "$OUT" --compare validation/range
python3 "$R/verify_run.py" --root "$OUT" --audio "$AUDIO"
python3 "$R/browser.py" --root "$OUT" --html "$AUDIO/replay.html"
~~~

The template identifies the v0.0.6 baseline. Update the caption before distributing a candidate-version page. The initial browser is `index.html`. The optional `changes.csv` contains one-to-one comparisons for the same input and configuration. Positive first-hit changes are slower. Keep the original input files for cross-version comparisons. The suite takes minutes on a multicore host. The runners support `--jobs` to vary replay parallelism. For one failing case, save the header and the matching row from the plan to a new CSV and run `run.py` with that file. Each row produces both modes.

`native.py` uses the shared host compiler and an isolated driver derived from `tests/real/play.cpp`. It runs the unmodified app's CMake core sources and records the release source match and driver hash. The driver sets a per-trial A4 and optional locked frequency. No label is sent to automatic MONO. Each file starts a fresh tuner with microphone profile, standard response, direct input in 256-sample blocks, no string preset, Standard at −66 dBFS or Strong at −68 dBFS. Input files are mono float32 after decoding. The expanded tests use no JNI boost. The earlier quiet-input test remains in validation/real.

## How the plans work

`design.py --audio "$AUDIO" --out "$OUT"` regenerates both plans and the catalog. Use Python 3.12 for identical seeded sampling. The primary plan covers all unique clips at their recorded level, A4 = 440 Hz and 48 kHz. Five batches were joined by case ID and mode. The prior 657 clips matched the old direct 48 kHz run for all 1,314 trials on acquisition, no pitch, wrong frame, octave, first hit and third hit.

The 79-clip matched set uses one recording per instrument/technique label plus the 8 Meta G#6 and G#7 recordings. Selection uses seed 110006 and sorted IDs, available audio, a plausible independent spectral reference, and key range. Engine performance does not influence selection. The eight focus clips give this panel extra upper-piano weight.

| Plan group | Input and comparison |
|---|---|
| reference | 13 settings between 390 and 490 Hz. Audio and tuner move by the same ratio. Paired to 440 Hz. |
| detune | 38 nonzero offsets from ±1 to ±200 cents at 440 Hz. Reuse the unshifted reference condition for zero. |
| locked | ±51, ±100 and ±200 cents with the original target locked. Paired to the matching automatic cases. |
| rate | 44.1 kHz at 390, 440 and 490 Hz. Compare to the same file and reference at 48 kHz. |
| random | 384 trials per mode. Rotate across the eight families. Vary A4 in whole hertz from 390 to 490, shift within ±150 cents, level within −30 to 0 dB, onset within 0–24 ms and sample rate. |
| tail | 128 of the random inputs paired with another recorded note beginning about 360 ms earlier. Its first 160 ms of overlap aim for −12, −18 or −24 dB relative RMS with a 3× gain cap and peak protection. The lower or higher note is real and may remain audible. |

The exact offsets are in probes.csv. Resampling uses a rational polyphase Kaiser filter with beta 8.6. The nominal pitch moves by `1200 log2(A4 / 440) + shift` cents. A pre-pad aligns the source onset to an integer output sample. The exact realized ratio is retained and used for scoring. If the denominator cap of 8,192 yields an error of 0.06 cent or more, the code increases it to 32,768 and rechecks. One randomized item required this fallback. The run resumed at the beginning of its unfinished batch. The final checks cover every planned pair. Resampling can change attack and decay duration. It preserves the recording's inherent detuning and cannot replicate every physical response to tension or fingering.

## Scoring and scope

A hit is a tracked frame less than 50 cents from the shifted nominal label during [0, 500) ms. Three consecutive hits count as acquisition. Near a semitone boundary, pitch in Hz and the chosen target are separate tests. A ±100-cent displacement of the source should move the automatic target to the adjacent key. The locked target should remain fixed. At an exact ±50-cent tie either adjacent automatic target is accepted in the synthetic controls. Boundary and target results use the emitted reference frequency. No cent tolerance is claimed for a recording whose true pitch varies.

- `track` encodes correct (+), missing (−, ASCII hyphen), other error (x), or octave offsets (d, u, D, U for −1, +1, −2 and +2 octaves). Octave flags use a 100-cent neighborhood. Missing and wrong-only trials are disjoint. Any wrong frame can coexist with eventual success. Clean means acquired without a wrong frame.
- `late_full` requires a correct pitch on every frame in [200, 500) ms. `late_nearest` counts targets within 50 cents of the moving aim and `late_original` counts the intended original target. Latency statistics exclude trials without a hit. Paired latency considers acquisitions common to both settings.
- `controlled.py` synthesizes a decaying harmonic series on E1, A2, A4, C6 and C7 at 48 kHz with exact known input frequencies. It runs all offsets, the reference sweep, both modes and both target routes. It supplies separate evidence for the 48–52 cent boundary. Keep synthetic trials separate from recorded results.
- `report.py` weights each clip equally in summary.csv. Balanced scores average within each category first. The eight groups are practical testing categories based on excitation or registration. They include a separate piano group. Pizzicato counts as plucked and arco as bowed. The 52 instrument categories collapse playing methods and related banks. We do not weight each recorded key equally across instruments.

## Independent experiments

[Dynamic tests](../dynamics/README.md) cover real and synthetic pitch motion, beating, phase and release gaps. [Endpoint tests](../edges/README.md) compare three temporary builds on identical signals. Run the following additional comparison against the unmodified **v0.0.6** source to reproduce the full guarded replay. The earlier commands must have created the stock driver, plans and results.

~~~sh
python3 "$R/guard.py" --app-root "$APP" --build "$B" --root "$OUT" --audio "$AUDIO" --out "$OUT/guarded"
python3 "$R/guard_report.py" --root "$OUT"
python3 "$R/verify_run.py" --root "$OUT" --audio "$AUDIO"
~~~

The saved guarded run reused the same host archive as the endpoint experiment, verified by SHA-256. The prototype is temporary. The real comparison includes all 3,247 clips at 440 Hz and the paired panel at 390, 415 and 490 Hz.

## Source rebuild

The bundled clips suffice for testing. To reconstruct them, start from the original 657 clips or use [the original import instructions](../real/README.md) with an empty working folder. Follow the bank notes in `sources`, in order [FreePats](sources/plucks/FREEPATS.md), [VSCO 2](sources/orch/VSCO2.md), [Iowa](sources/iowaplus/IOWAPLUS.md), [VCSL](sources/extra/VCSL.md). From the kit root run `python3 tests/range/import_bank.py /path/to/new/manifest.csv --audio recordings/derived --out build/import/BANK` for each bank in that order. Use a different BANK folder each time. The importer appends clips to an existing corpus and skips duplicates by cropped FLAC digest. The 43 skipped files are listed in validation/range/duplicates.csv. Upstream sources and codecs can change. Use the supplied hashes to verify consistency. The original frozen 657 tests need the original clips.csv when checking manifest equality. Their IDs and audio hashes are unchanged in this edition.
