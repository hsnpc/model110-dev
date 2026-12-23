# Replaying Instrument Tuner 110 · 0.1.1-dev12

[Results](../../validation/v0.1.1-dev12/README.md) · [Build and package](../../validation/v0.1.1-dev12/build/README.md) · [Engineering notes](../../docs/v0.1.1-dev12/DEVELOPMENT.md)

## Check the evidence offline

Extract the cumulative development ZIP. From the InstrumentTuner110_Dev directory, run the following with Python 3.12 and assertions enabled. The archive test uses the intact separate source ZIP, not a re-compressed project. Omit that argument to check the tables alone.

~~~bash
sha256sum -c validation/v0.1.1-dev12/checksums.sha256 --quiet
python3 -B tests/v0.1.1-dev12/verify_report.py /absolute/InstrumentTuner110_Android_v0.1.1-dev12_AppOnly.zip
~~~

The check [recomputes the main aggregates](verify_report.py) from trial-level records and runs the three specialized verifiers. It does not require a network, Android SDK, raw audio or a third-party Python package. Opening the [offline viewer](../../validation/v0.1.1-dev12/index.html) requires JavaScript.

## Rebuild and play the waveforms

Use Linux, Bash, GCC with C++17, GNU binutils and coreutils, Python 3.12, NumPy, SciPy, soundfile and libsndfile. Node is used to exercise the offline reader. FFmpeg is needed for the optional video replays. Use the same versions and x86-64 toolchain as the archived comparisons for byte-exact identities. Floating point libraries, compilers and resamplers may alter digests. The included [earlier protocol](../v0.1.1-dev11/README.md) documents the reference data. You need the extracted source trees and separate audio bank. Use a dedicated empty work location with ample space for PCM caches.

~~~bash
export APP6=/absolute/dev6/InstrumentTuner110_Android
export APP9=/absolute/dev9/InstrumentTuner110_Android
export APP10=/absolute/dev10/InstrumentTuner110_Android
export APP11=/absolute/dev11/InstrumentTuner110_Android
export APP12=/absolute/dev12/InstrumentTuner110_Android
export AUDIO=/absolute/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=3
bash tests/v0.1.1-dev12/replay.sh build baseline
bash tests/v0.1.1-dev12/replay.sh primary alignment response state controls offgrid
bash tests/v0.1.1-dev12/replay.sh bank transfer safety neighbors isolate
bash tests/v0.1.1-dev12/replay.sh viewer sanitize host timing
~~~

Use the same scratch directory for all stages. The [runner](replay.sh) writes measurements under its report directory and retains stage-specific work trees. It does not regenerate editorial notes, packaging receipts or the original environment. The delivered comparisons used the stages separately, with authenticated earlier captures reused where available. Keep other CPU-intensive work idle for timing. Full individual rebuilds of [bank](bank/README.md), [transfer](transfer/README.md) and [safety](safety/README.md) are documented separately. Preserve their prior reference requirements and their relative links.

For the private field replays, set FIELD_PCM to the directory containing the three [48 kHz mono float32 little-endian inputs](../../validation/v0.1.1-dev12/build/field.sha256). OLD_MEDIA points to the 12 original videos, named with prefix 100003 and the [four-digit clip ID](../../validation/v0.1.1-dev12/controls/older.csv), e.g. 1000032541.mp4. With those variables exported, run the field and older stages. Both are automatically included when no explicit stages are requested and the variables are set. Neither the MP4s nor any recordings are included in this kit.

## Measurement order

- [Historical baselines](receipt.py) compare re-scored key tables with the archived versions. [Timbre](timbre.py) crosses level changes with known signed frequency shifts and compares all builds by input hash. [Recorded timbre](transfer/timbre.py) uses a centered spectral shelf. [Unisons](safety/unisons.py) and [interference during adjustment](safety/turns.py) include stationary and moving components.
- [Settlement](settlement.py) preserves the previous 100–600 ms clock, [diagnostics](diagnostics.py) retain internal stage outcomes, and [comparison](comparison.py) joins all three builds by input, path and mode. [Sensitivity](evidence.py) compares only callbacks that changed from dev11. It must follow [acoustic fits](acoustic.py) and the main comparison.
- [Alignment](alignment.py) deliberately broadens the cases that changed. It uses the local dev11 control at each pad. [Mirrored shifts](signcheck.py) compare negative and positive gestures on the affected muted horn. The observed frequencies are compared byte for byte with production output before any diagnostic fields are interpreted.
- [Matched returns](turns.py), [release windows](retirement.py) and [artificial continuations](extended.py) keep the dev11 gesture and timing definitions. [Neighbors](neighbors.py) checks the full 270-case sweep and needs the stationary reference from the safety stage.
- [Component isolation](isolate.py) substitutes one object in a copy of the candidate archive, disables exactly one new behavior at a time and compares complete stream hashes. Only the temporary work tree contains modified code. This stage needs the primary and neighbors panels.
- [Block splits and state reuse](state.py) and [sanitized paths](sanitized_paths.py) cover edited routes. [Private trace comparison](field_delta.py) uses dev11 playback with dev10 identity confirmation. Flags, targets, levels and four harmonic channels are checked separately from frequency.

Never add denominators across these studies. Some reuse recordings, simulated trajectories, source positions or modes. The file names inherited from dev9 comparisons often describe dev9 to dev12. Use the three-way tables and explicit dev11 deltas for the incremental effect.
