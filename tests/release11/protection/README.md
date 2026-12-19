# Release 11 MONO protection checks

Compare the same stimuli and clocks against v0.0.10. This directory covers pitch changes, fixed beating sources, strobe bands, earlier phone recordings and the release 10 harmonic controls. The three later recordings have their own field test. [Results](../../../validation/v011/protection/README.md) · [Compact metrics](../../../validation/v011/protection/summary.json)

## Review without private material

From the development kit root, use Python 3.11 or later. This command reads the numerical archives, checks the stored build and player identities, verifies the four motion trace pairs at exported precision and rebuilds the compact report. No recording or native build is required.

```sh
python3 tests/release11/protection/report.py validation/v011/protection > /tmp/protection.json
cmp /tmp/protection.json validation/v011/protection/summary.json
```

## Native replay

Use Linux with a C++17 compiler, GNU ar, NumPy, SciPy and SoundFile. The validation used GNU g++ 14.2 and NumPy 2.3.5. Preserve the original audio hashes. Output digests can differ with compiler, math library or platform changes. Recheck both builds on the same platform before attributing discrepancies to the algorithm.

Set APP and OLD_APP to the unmodified app roots for v0.0.11 and v0.0.10. AUDIO points to the separate InstrumentTuner110_RealAudio corpus. PCM points to the six original decoded float32 recordings and PCM89 to the directory containing 89.f32. See [earlier recordings](../../motion9/field/README.md) and [clip 89](../../release10/field/README.md) for preparation. Keep all audio and work folders outside the development and app packages.

```sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
LAB="$(mktemp -d)"
python3 tests/range/native.py --app-root "$OLD_APP" --out "$LAB/bin010"
python3 tests/range/native.py --app-root "$APP" --out "$LAB/bin011"
python3 tests/release11/protection/run.py \
  --old-app "$OLD_APP" --old-build "$LAB/bin010" --app "$APP" --build "$LAB/bin011" \
  --audio "$AUDIO" --pcm "$PCM" --pcm89 "$PCM89" --jobs 3 \
  --work "$LAB/work" --out "$LAB/results"
```

For the entirely generated release 10 controls, run a subset without any external audio.

```sh
python3 tests/release11/protection/run.py --panels thirds beat3 bass output \
  --old-app "$OLD_APP" --old-build "$LAB/bin010" --app "$APP" --build "$LAB/bin011" \
  --jobs 2 --work "$LAB/generated-work" --out "$LAB/generated"
```

The other panel names are `motion` and `field89`. Each replay uses a fresh work directory and an empty destination. To re-score a completed motion capture, use `--panels motion --score-motion` with the original work directory, matching build, input arguments and a fresh output directory. Each panel records changes and retained errors. Check comparative results even when the scripts finish successfully.

## References and scoring

- **Historical inputs.** The v0.0.10 motion report certifies that all four decompressed traces match the full archived v0.0.9 CSVs. The wrapper verifies SHA-256 digests and case counts before reusing those numerical references. For clips 41 and 84–88 it applies the v0.0.10 row deltas by sample ID and verifies all 18 reconstructed trace digests. Temporary directory aliases provide these v0.0.10 inputs to earlier scorers. The clip 89 reference uses the separate v0.0.10 final manifest and replay. In this comparison, `old` and `baseline` mean v0.0.10, while `new` and `candidate` mean v0.0.11. A historical UI column describes only the original recording.
- **[Controlled trajectories](../../motion9/synthetic/README.md).** Acquisition requires three consecutive readings within 50 cents before 500 ms. Late frames begin at 650 ms. Missing, outside 50 cents and outside 200 cents are separate measures, with the latter a subset of outside 50 cents. The midpoint delay uses the beginning of a three-frame crossing and one-cent settlement uses the end of a qualifying three-frame run. Medians include successful cases only. Overshoot is measured after the final trajectory segment on voiced frames within 50 cents. Each comparison retains reverse turns, both MIC suppression modes and pickup. The original pickup trajectory set uses 48 kHz. Output probes cover pickup and MIC at 44.1 and 48 kHz.
- **Beat minima and strobe.** A valley is a late frame whose smallest modeled partial envelope is at most 20% of its constructive peak. For a single fixed pitch with amplitude modulation, `stationary_am_valleys` counts deviations over one and five cents from the known carrier. In the stationary 60-case holdout, `below` and `above` count excursions over 0.5 cents outside the interval between the two known component frequencies. The maximum uses the distance to the interval without subtracting this threshold. A mixed signal can produce a momentary phase derivative beyond either source without a physical change. This test measures the resulting display risk. For each frame the change counts compare every logged band, including weak or unavailable ones, independently for tracking, phase, pitch and confidence. Absolute phase residuals use eligible pairs from the original scorer. The overlap panel records MONO pitch and target only.
- **[Recorded motion](../../motion9/recorded/README.md).** Pitch trajectories are imposed on 82 source clips. The 738 trials reuse the matched original controls. A strict midpoint needs three consecutive qualifying frames. Strict settlement uses three late paired frames within the smaller of one cent and one quarter of the commanded final change. Timing and error metrics are conditional on success. Retain missing and wrong counts separately.
- **Phone replays.** Each clip runs continuously in both modes, preserving its original audio timestamp offset. The 428 earlier onset windows can overlap, so per-window counts and unique anchored frame counts can differ. Clips 86–88 also have time-aligned pitch trajectories, crossings, fine steps and an observed amplitude-dip interval. Acoustic labels in recordings are approximate. Clip 89 has its own fixed windows. Omit the two duplicate clip 89 bass rows from the synthetic totals. Logged frequency, confidence and native phase do not measure Android rendering latency.
- **Release 10 controls.** See [third partials](../../release10/thirds/README.md), [beat stress](../../release10/beat3/README.md), [bass entries](../../release10/bass/README.md) and [output checks](../../release10/output/README.md). The third-partial beat stress uses its own 25% dip criterion. The output probe reruns both native builds for reset, mute, harmonic target consistency, preset, manual lock, reference changes and pickup. Each output comparison covers the entire published probe record.
