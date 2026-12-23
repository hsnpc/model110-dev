# Replaying Instrument Tuner 110 · 0.1.1-dev11

[Results](../../validation/v0.1.1-dev11/README.md) · [Design and tradeoffs](../../docs/v0.1.1-dev11/DEVELOPMENT.md) · [Offline reader](../../validation/v0.1.1-dev11/index.html)

## Audit the delivered package

From the root of an extracted development kit, run the following with Python assertions enabled. The archive audit takes an optional path to the unmodified AppOnly ZIP. Audio and Android tools are unnecessary for these checks.

~~~bash
sha256sum --quiet -c validation/v0.1.1-dev11/checksums.sha256
python3 tests/v0.1.1-dev11/verify_report.py /absolute/InstrumentTuner110_Android_v0.1.1-dev11_AppOnly.zip
node tests/v0.1.1-dev11/check_viewer.cjs validation/v0.1.1-dev11/index.html
~~~

The Node check uses a simulated document. For a separate visual layout and navigation check use check_viewer.py with Playwright and a working Chromium binary on PATH.

## Native measurements

Use a Linux host with Bash, GNU utilities, GCC with C++17, binutils, Node, Python 3.12, NumPy 2.3.5, SciPy, SoundFile, libsndfile and FFmpeg. Use the same compiler and floating-point environment when comparing binary hashes. The historical suite uses byte-level checks, including outputs of some probes and deterministic rendering. A mismatch requires investigating toolchain or source differences. Do not edit the checks to suppress a mismatch.

Use an empty scratch directory outside the development kit. The comparison uses separate extracted Android sources and the expanded recording bank. Use archive-relative links in the reports after extraction. The [previous replay notes](../v0.1.1-dev10/README.md) give the historical context for the fixed guide and driver versions.

~~~bash
export APP6=/absolute/dev6/InstrumentTuner110_Android
export APP9=/absolute/dev9/InstrumentTuner110_Android
export APP10=/absolute/dev10/InstrumentTuner110_Android
export APP11=/absolute/dev11/InstrumentTuner110_Android
export AUDIO=/absolute/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=3
bash tests/v0.1.1-dev11/replay.sh build baseline
bash tests/v0.1.1-dev11/replay.sh primary response state controls offgrid
bash tests/v0.1.1-dev11/replay.sh transfer safety neighbors bank
bash tests/v0.1.1-dev11/replay.sh viewer sanitize host timing
~~~

Use the same scratch location for the sequence. Running the script without stage names invokes these groups in order. Results go to the scratch report directory and group-specific work trees. It creates measurements, not a copy of the entire packaged report. Run host and timing when competing audio jobs have stopped. The [bank](bank/README.md), [transfer](transfer/README.md) and [safety](safety/README.md) suites can also run independently. The historic dev6 project is used by these controls.

For the optional private replays, supply FIELD_PCM containing the three 48 kHz, mono, little-endian float32 files named in the [input manifest](../../validation/v0.1.1-dev11/build/field.sha256). Set OLD_MEDIA to the directory containing the 12 original MP4s in [the additional replay](../../validation/v0.1.1-dev11/controls/older.csv), named by prefixing each four-digit clip ID with 100003, e.g. clip 2541 maps to 1000032541.mp4. Neither set is included. Run the optional stages with the same scratch directory.

~~~bash
bash tests/v0.1.1-dev11/replay.sh field older
~~~

### What each panel measures

- **Baseline and primary** compare all 2,772 stream hashes, separately reporting the 1,440 recorded turns, two types of control and generated sources. The native host driver receives float PCM. The dev9 and dev10 primary panels used for this release came from previously captured streams and were rescored. A clean rebuild replays all three. The paired input and output checks in turns.py enforce the frozen dev9 and dev10 movement definitions.
- **Response** uses a mirrored pair with the same history. It subtracts the programmed move from each measured curve, interpolates onto a shared source clock and measures half their difference. Delay is relative to the start of the second adjustment. The primary accordion and harp clips are short and naturally detuned. Small response errors on these inputs cannot establish a general calibration.
- **Exits and retirement** check both the fixed dev10 boundary and the internal estimate state. The latter uses a temporary instrumented copy linked into the host harness. Every output prefix must match the ordinary driver. A return requires adjacent tracked frames on the same target. Silence and a new target terminate a track and are recorded separately. The extra sustained tails reuse the final part of the recording or crossfade into a harmonic fit. This is a continuity stress test with artificial content and no exact natural pitch reference.
- **Alternatives** uses logged dev10 measurements to estimate simple replacements. It does not change the filter trajectory or train any feature. The first stage metrics and the alternative scores use the same consecutive-frame criterion.
- **Neighbors** varies the 478 Hz two-line example by ±8 and ±35 cents, sample rate, amplitude ratio and nine start positions. It rechecks the original output hashes and verifies unchanged detection, target and four strobe traces. Its counts overlap the original example and are reported separately.
- **Private replays** compare identical inputs on different versions. They do not assign ground truth to an unlabelled performance. A matching output hash establishes reproducibility only. The 12 additional files use Pro Standard with no leading pad and the archived microphone gain emulation. Their hashes include reported Hz, detection, target, amplitude, clarity and four harmonic frequencies. The three existing recordings have nine starts and three modes each.
