# MONO field replay for v0.0.12

The benchmark pairs full-length replays of chromaharp recordings 2592 and 2593 and piano recording 2594. Run the commands from the Dev archive root. The Python 3 scorer needs NumPy. It reuses the [frozen v0.0.11 annotations and code](../../release11/field/README.md) and [archived native replay frequencies](../../../validation/v011/field/v011.npz).

## Recheck archived results

~~~sh
python3 tests/release12/field/verify.py --release validation/v012/field
python3 tests/release12/field/field.py --rescore validation/v012/field --out build/field12-check
~~~

The verifier checks the baseline against its original paired results, tests a no-change comparison and uses v0.0.10 as a negative control. This detects all 16 previously recovered weak C8 starts, the five delays over one hop on louder C8s, and the known fifth-partial runs in both profiles. It then recomputes the release and compares the generated CSV files byte for byte. It allows regressions and reports them in the paired tables.

## Capture fresh traces

Use a new output directory per build and the [real-instrument host driver](../../real/README.md). A little-endian host, a C++17 compiler, the real-suite Python dependencies and the original private recordings are required. The Dev archive contains no recordings. The input fingerprints are in [inputs.csv](../../release11/field/inputs.csv).

~~~sh
mkdir -p build/field12
PYTHONPATH=tests/real python3 - <<'PY'
from pathlib import Path
from measure import build
print(build(Path("../InstrumentTuner110_Android"), Path("build/field12")))
PY
python3 tests/release12/field/field.py --play build/field12/play --video-dir /path/to/videos \
    --out build/field12/results --jobs 3
python3 tests/release12/field/verify.py --release build/field12/results
~~~

Alternatively pass `--pcm /path/to/pcm` for verified mono 48 kHz float32 files named 92.f32, 93.f32 and 94.f32. Use `--pads 0 1792 --clips 94` to test only those two offsets on the complete piano recording. Partial runs are for debugging. The release check requires all 54 combinations. FFmpeg is only needed for decoding the original MP4s. A mismatch with the expected PCM digest stops the capture.

## Interpretation

- The driver starts from a fresh MONO state per stream at A4 = 440 Hz with a MIC gain emulator and 256-sample input blocks. Standard and Strong each use nine lead-ins of 0–2,048 samples at 256-sample intervals. An output hop spans 1,144 input samples or 23.83 ms. Replays of the same soundtrack at different offsets are dependent. The original phone microphone, processing and UI are outside this comparison.
- `v012.csv` records the executable and complete native stdout SHA-256 digests. `v012.npz` stores the tracked Hz sequence or zero on untracked hops. `streams.csv` inventories exact changes. `changes.csv` lists runs where voicing differs or the two voiced pitches differ by more than 50 cents anywhere in the files. These differences include handover timing and passages with no pitch annotation.
- `piano_pairs.csv` has one row per attack and replay. A hit needs three consecutive hops within ±50 cents of the frozen pitch by the earlier of onset +500 ms or next attack +100 ms. C8 repeats stop at the next attack. The additional strict measure removes the 100 ms extension for every attack. A sustained prior reading can count. The after-gap column checks whether the two preceding readings were blank. A positive paired delta means slower first stability on a shared hit. The separate near, off and blank frame counts start 100 ms after onset and stop by the earlier of onset +500 ms or the next attack.
- `piano_audit.csv` selects gains, losses and shared hits delayed by over one hop. It includes strict-only changes. `piano_summary.csv` and `per_start.csv` show totals and matched gains and losses by band and alignment. The 212-note panel combines 176 chromatic and 36 black-key attacks. Its pitch bands refer only to the chromatic passes. Seven C8 repeats form separate controls.
- `window_pairs.csv` and `window_summary.csv` preserve the chromaharp primary fifth- and fourth-partial windows and original diagnostics. Near, off and blank are disjoint. A suspect hop is within ±50 cents of the named alternative pitch. Three consecutive suspect hops flag the window. The 43.15 Hz interval contains genuine bass energy and stays outside the primary counts. `motion.csv` compares six moving passages against measured partial frequencies. `review_pairs.csv` and `review_summary.csv` keep the earlier supplemental intervals separate.
- An early prototype produced a sustained high reading in a decaying 2592 passage outside the primary windows. `exploratory.csv` fixes a 963 Hz check at 108.35–109.10 s for subsequent builds. The local spectrum includes lines near 159, 318, 480 and 642 Hz. The nominal 159.5 Hz guide provides context in a mixed decay with uncertain ground truth. Only the change in 963 Hz occupancy is used as a warning. Another prototype briefly preferred a 366 Hz line during the 311 Hz decay on 2593, followed by a long blank. The separate 88.31–89.03 s interval tracks both effects. The `exploratory_*` tables stay separate from the historical panels.
