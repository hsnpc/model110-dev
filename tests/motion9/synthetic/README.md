# Expanded native MONO motion tests

These controlled signals complement original recordings and continuous field replays. They are not instrument-specific simulations. The reference is defined by construction, allowing strong claims about a single carrier's pitch. A close two-source mixture has two actual physical frequencies; its midpoint is a diagnostic reference only. A valid lock to either physical source must not automatically be classified as unwanted tuning motion.

## Reproduce

From this directory, point to the required app root and a new validation directory. App code is unchanged. Python needs NumPy and a C++17 host compiler.

```sh
python3 run.py --app-root "$APP8" --core-lib "$CORE8" --out "$OUT/synthetic008"
python3 score.py "$OUT/synthetic008"
python3 overlap.py --app-root "$APP8" --core-lib "$CORE8" --out "$OUT/overlap008"

python3 run.py --app-root "$APP9" --core-lib "$CORE9" --out "$OUT/synthetic009"
python3 score.py "$OUT/synthetic008" "$OUT/synthetic009" --out "$OUT/compare"
python3 overlap.py --app-root "$APP9" --core-lib "$CORE9" --out "$OUT/overlap009"
python3 overlap.py --compare "$OUT/overlap008" "$OUT/overlap009" --out "$OUT/overlap-paired.csv"
```

`--core-lib` optionally links the supplied archive instead of compiling the core sources. Use the exact version-matched headers and archive; source and archive SHA-256 digests are written to `run.json`. The v0.0.8 baseline archive was independently rebuilt from its app source ZIP and byte-compared with the release archive in previous validation. The `--quick` option selects a focused bass subset. `--ids PATH` reads one planned trial ID per line to focus on explicit cases. An intentionally reduced comparison requires `score.py ... --subset`. The full comparison rejects unequal trial sets.

Each run starts with a fresh native MONO tuner, with automatic chromatic targets and Standard response, 256-sample blocks, 500 ms of silence and no microphone pre-gain. Microphone or pickup profiles and Standard or Strong suppression are explicit trial dimensions. This measures native publication times, not Android UI latency.

## Waveforms

546 cases cover eight nominal notes (C0, E1, E2, A2, A4, C6, G7 and C8), 44.1/48 kHz, A4 = 390/440/490 Hz and the two profiles/modes. Conditions are selected for coverage and differ in sample count; this is not a fully crossed factorial design. Inputs use continuous phase integration through 0.5-, 1-, 3-, 10-, 42- and 105-cent ramps, reversals, late turns or a constant reference. Both directions occur in the matrix, though some directions are omitted on individual notes. Guarded terminal-note movements stay in the supported interval for both reference extremes. Every harmonic above 42% of the sample rate is omitted. Attack time is 6 ms, with varying exponential decay and harmonic level proportional to the order raised to −1.17.

- **clear** and **tail** contain a harmonic series without modulation, with and without slow decay.
- **sparse** and **solo** contain first-two or first-only partials, respectively, with 97% shared amplitude modulation and decay. The exact carrier is stationary in the still controls even when nearly inaudible.
- **partial** independently modulates partials 1, 3 and 4 with different envelope phases. Partials 2 and 5 are unmodulated and continue to decay.
- **missing1** carries harmonics 2–6 with the same partial modulation rules.
- **pair**, **pair_sparse** and **pair_unequal** sum phase-continuous partials of two sources symmetrically spaced in Hz around the tuning path. The sources have equal or unequal weights and two or more harmonic orders. In the equal case, each harmonic reaches a genuine interference zero accompanied by a phase reversal. Higher-order troughs occur at order-multiplied beat rates. Unequal sources produce partial-dependent shallower minima. Relative phases and spacings vary across selected trials.

The physical pair waveforms are exact sums of phase-integrated source trajectories f(t) ± Δf/2. Amplitude-only controls deliberately leave the carrier phase unchanged. They are separate test classes. The pair cases describe one nominal-note area and cannot prove a single exact expected strobe phase.

The separate 32-case overlap supplement starts with one source and enters a distinct new note at 1.15 s without stopping the older source. Its fundamental moves ±10 cents later. The fifth, fourth, semitone and octave intervals cover common-divisor and shared-partial ambiguities, with residual level at −18 or −9 dB relative to the new source's nominal initial amplitude. The old and new tones are explicitly both allowed when counting large ghosts; `successor_acquired` and `prior_frames` describe the preference for the newest attack. A preference is diagnostic and does not imply the older source has stopped.

## Metrics

`frames.csv.gz` contains every post-onset measurement, center pitch, resolved target, native RMS and all four harmonic order results. Missing estimates are blank. Harmonic cents are converted to base-note cents by dividing measured partial frequency by its harmonic order. The stimulus has no stiffness except the explicitly independent two-source mix. The normalized envelope columns exclude overall exponential decay and show modulation depths. `h*_present` documents spectral orders actually rendered.

`trials.csv` reports first acquisition (three consecutive within 50 cents, before 500 ms), missing frames, errors outside 50 cents, large ghosts outside 200 cents, and maximum gap or ghost-run length. A large pitch excursion in a moving scenario may reflect lag, so treat 50-cent errors and 200-cent ghosts separately. Post-acquisition summaries start at 650 ms. The stationary controls cover all post-650-ms frames; other steady summaries use only frames more than 250 ms after the last ramp. Steady error percentiles and range use the near group and must be read with its denominator and missing count.

For movement, the first three consecutive near estimates crossing the initial ramp midpoint give the first-sample time of that crossing. Delay subtracts the true crossing computed from the input envelope. The second-half settling measures time to the *third* consecutive frame within 0.5 or 1 cent of the final reference after the final ramp, or blank if never achieved. Report the settling count alongside the median. An early first crossing can result from bias. The semitone-switch metric tracks resolved-target changes separately from Hz following. The midpoint-reference and cent-level metrics on paired sources are diagnostic only, since the two physical pitches differ.

Each native ring is scored separately. Eligibility requires the order actually rendered, a tracked near fundamental, tracked partial with confidence >= 0.48, and t >= 650 ms. Opposite direction counts require abs(true detuning from the resolved target) > 1 cent and an opposing observed ring detuning of > 0.25 cent. The denominator counts eligible off-zero frames. Phase-pair residual uses the wrapped adjacent phase increment minus the known order-specific integrated carrier phase advance relative to the unchanged resolved target, excluding deep minima and ambiguous two-source cases. There is no phase assertion when the ring is absent, confidence is low, or the target changes. Ring confidence and availability must accompany the error metrics.

Pairwise results preserve individual cases and flag lost acquisition, sustained large ghosts, more outside-50 or missing frames, lost one-cent settling, delayed crossings and substantial increases in stationary error. Flags are review targets, not universal pass/fail thresholds. A major improvement on one waveform must not hide a new dropout or several-cent false adjustment on another. Examine `ring-paired.csv` for newly missing or incorrectly directed strobe bands. Keep the existing daily, guarded range and real-audio tests as independent regression barriers.

## Fixed stationary beating holdout

`beat_holdout.py` defines a separate 60-case blind-ish guard selected independently of the exposed 1.7-Hz unequal-source regression. After discovering that regression on an earlier intermediate candidate, a new grid was frozen without inspecting its outputs. It uses E2, A2 and A4, spacings 0.31, 0.71, 1.37, 2.15 and 3.85 Hz, two unequal partial-level/phase profiles, and both microphone suppression modes. Each source's fundamental remains constant. The partial amplitudes and phases differ between the two sources, with frequency-dependent exponential decay. This is a small complementary deterministic panel, not an independently sampled population of instruments.

```sh
python3 beat_holdout.py --app-root "$APP8" --core-lib "$CORE8" --out "$OUT/beat-holdout008"
python3 beat_holdout.py --app-root "$APP9" --core-lib "$CORE9" --out "$OUT/beat-holdout009"
python3 beat_holdout.py --compare "$OUT/beat-holdout008" "$OUT/beat-holdout009" --out "$OUT/beat-holdout-compare"
```

Alongside the shared score, `physical_bounds.csv` reports the actual lower and upper source frequencies in cents relative to their midpoint. It compares how much a published pitch exceeds that interval (including a count more than 0.5 cents outside the interval). A mixed waveform can have instantaneous phase frequency outside both physical frequencies during interference, so that excursion is diagnostic rather than proof of a wrong physical lock. Any increased excursion on a known stationary waveform warrants investigation. The test inputs are unchanged across versions and the whole holdout is reported.
