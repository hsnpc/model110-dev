# MONO recording comparison for v0.0.8

Run from the extracted InstrumentTuner110_Dev directory. Extract the Android source and the expanded RealAudio directory as siblings. The programs depend on Python 3.10 or newer with assertions enabled, NumPy, SciPy, SoundFile, a C++17 compiler and ar. Use fresh output paths. All path overrides must be absolute.

~~~sh
export APP="$(realpath ../InstrumentTuner110_Android)"
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
export BIN="$PWD/build/production8" OUT="$PWD/build/replay8" JOBS=4
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 tests/range/native.py --app-root "$APP" --out "$BIN"
for part in native probes controlled report legacy
do
    bash tests/range8/replay.sh "$part" || exit 1
done
~~~

To reuse rendered input across builds, set CACHE to an empty, private scratch directory outside the development kit and run the cache stage once before the loop. This optional stage uses about 1.6 GB. Each entry stores input audio only. The cached run verifies hashes of each PCM file, the plan, the clip catalog and the renderer. The report stage also verifies the original recordings against the catalog. Omit CACHE to regenerate inputs during each run. No audio belongs in the release or the development archive.

- The native stage replays 3,247 recordings per mode at 48 kHz with A4 set to 440 Hz. Keep the original 56 review cases out of the screened totals. The probes stage replays 5,252 transformations per mode, including shifted pitch and reference, sample rate and overlapping tails. Controlled adds 1,020 synthetic harmonic trials. A transformation does not add an independent source recording.
- Report checks all 18,018 paired trial keys and frame positions against v0.0.7. In the three *-changes.csv files, fields with 7 or 8 are version counts. Additions and removals count changes to the named event. Each paired-runs.csv includes individual tracks. In [0,500) ms, bad3 counts three consecutive wrong frames. Held3 also requires the same positive native target across that run. Oct3 requires a single octave displacement code for at least three consecutive frames. Late metrics use [200,500) ms. Held-to-clean requires an acquisition with no wrong frames in v0.0.8. Held-to-silent counts the old held errors with no estimate at all in v0.0.8.
- Open the generated index.html for an offline comparison with filters for held errors, octave errors, gains, losses and acquisition speed. Audio playback uses the original excerpt when the expanded corpus folder is next to the development folder and the output page is two levels below the development root.
- The outcomes.csv table separates full silence, wrong-only output, brief correct hits, and acquisitions with and without errors. Native rows use the fixed screened subset. Each probe appears in its condition and in the aggregate, so use only one level when summing.
- Legacy runs 657 earlier clips in two input conditions, two sample rates and both modes. Its changes.csv uses the original screen of 638 recordings. The extra 384 alignment and 64 handoff cases use repeated piano takes. Decay compares the 500–1,000 ms interval on the 627 screened recordings with sufficient source duration. A silent interval can reflect the natural end of a note. Do not pool the earlier panel with the expanded corpus.
