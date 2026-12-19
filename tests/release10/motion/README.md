# v0.0.10 MONO motion checks

The reference is v0.0.9. These tests reuse the original signal definitions, attack anchors, scoring rules, playing order and control labels under `tests/motion9`. The newly supplied chromaharp recording has its own test directory. This comparison keeps the six prior field recordings separate so a new case cannot hide changes in the old set.

## Reproduction

Use Python 3.11+, NumPy, SciPy, SoundFile, GNU ar and a C++17 compiler. Run from the development kit root in a POSIX environment. A compiler, platform or DSP library difference may change the recorded hashes or floating-point rounding. Use the same compiler options and driver for both engines. These commands assume the app folders, corpus and private 48 kHz float32 files have been prepared. If needed, see [field inputs](../../motion9/field/README.md) for the original decode procedure. Keep all private sources and temporary PCM outside release files.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
APP=/path/to/new/InstrumentTuner110_Android
OLD_APP=/path/to/previous/InstrumentTuner110_Android
AUDIO=/path/to/InstrumentTuner110_RealAudio
PCM=/path/to/field-pcm
LAB="$(mktemp -d)"
python3 tests/range/native.py --app-root "$OLD_APP" --out "$LAB/bin009"
python3 tests/range/native.py --app-root "$APP" --out "$LAB/bin010"
python3 tests/release10/motion/motion.py verify \
    --old-app "$OLD_APP" --old-build "$LAB/bin009" \
    --audio "$AUDIO" --pcm "$PCM" --work "$LAB/work" --out "$LAB/results" --jobs 3
python3 tests/release10/motion/motion.py all \
    --old-app "$OLD_APP" --old-build "$LAB/bin009" --reuse-field \
    --app "$APP" --build "$LAB/bin010" --audio "$AUDIO" --pcm "$PCM" \
    --work "$LAB/work" --out "$LAB/results" --jobs 3
```

The optional old build step checks exact v0.0.9 binary, driver and source identities and replays all six field recordings. The original field-specific build JSON lists a superseded prototype hash. For this release we used the main v0.0.9 build manifest, the release archive matching the synthetic panel, the recorded-motion play binary and newly regenerated field results. A byte match for each MONO and band trace verifies the six stored field references. With a different compiler, omit both old-build options and `--reuse-field` to use the archived reference files directly. Such a run does not independently verify the old native build.

The `all` action runs the candidate and generates comparisons. Alternatively run the `replay` and `score` actions in order with the same arguments. Start with empty candidate work and output folders. The wrapper uses a temporary copy of each old motion panel for scoring and maps the field scorer's hard-coded historical slot to the actual v0.0.9 streams. Its output labels `old` and `baseline` always refer to v0.0.9. No archived measurements are rewritten.

## Interpretation

- [Synthetic trials](../../motion9/synthetic/README.md) include 546 primary controls, 60 fixed two-source mixtures and 32 overlap cases. Read both the case reviews and the four harmonic ring comparisons. Equal compressed trace hashes are unnecessary because gzip headers vary. The paired summary checks the complete decompressed CSV bytes. Primary and beat-holdout traces include harmonic phase, while overlap traces measure MONO pitch, target and status relative to both real tones.
- [Recorded motion](../../motion9/recorded/README.md) uses 82 fixed real samples and 738 imposed pitch trajectories with matched controls. The comparator verifies every input digest, sample clock and reference value. Compare late errors only with eligibility counts, lost crossings and absolute miss/error metrics. Synthetic warps cannot establish a physical string's exact changing pitch.
- The field comparison examines 428 fixed attack anchors in each mode plus tuning changes, beat-like amplitude dips and six complete clips. Each alignment uses the original audio track offset. Native frame timing does not include phone capture or display latency. For field streams any changed rows are stored in `field/changed-frames`, indexed by input sample. All omitted rows match the v0.0.9 reference at logged precision. The original screen observations remain separate.
- Baseline and candidate hash summaries record trace identity. The v0.0.9 kit already contains full motion traces. New compressed traces are included only for panels with changed results. An unchanged panel establishes parity on those inputs. It cannot rule out errors on other inputs or eliminate an existing error.

For sparse changes in the six historical recordings, export a per-interval review using:

```sh
python3 tests/release10/motion/field_changes.py --pcm "$PCM" \
    --candidate "$LAB/work/field" --out "$LAB/results/field/changed-intervals.csv"
```

A changed interval is a contiguous run of changed numeric MONO records at the logged precision. Medians include zero for a missing pitch. The timestamps include the clip's original audio offset. The tables list up to twelve spectral peaks in descending magnitude at the central changed frame and 83.33 ms earlier. Each measurement uses the encoded audio, a centered 140 ms Hann window and a 65,536-point zero-padded FFT. Candidate peaks must be separated by 9 Hz, have at least 4 dB of local prominence and be between 30 and 5,400 Hz. The second point helps distinguish a recent onset or moving stack of partials from a prior resonance. These retrospective views have no role in the detector and are not a calibrated source label.
