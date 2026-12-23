# Replaying MONO beats and tuning through interference

The 11 panels give 9,022 native playbacks per version. They use the native MONO engine and the saved development drivers. Tests on recorded instruments require the separate expanded recording bank. The remaining tests synthesize their own phase-continuous inputs.

## Reproduction

Run in the unpacked development kit on Linux with Bash, GCC 14, Python 3.12, NumPy 2.3.5, SciPy and libsndfile. Use clean source directories for all three releases. Reproducible stream and archive hashes depend on using the original host toolchain. Keep output separate from the reference tables.

```bash
export APP12=/absolute/path/to/dev12/InstrumentTuner110_Android
export APP13=/absolute/path/to/dev13/InstrumentTuner110_Android
export APP14=/absolute/path/to/dev14/InstrumentTuner110_Android
export AUDIO=/absolute/path/to/InstrumentTuner110_RealAudio
export SCRATCH=/absolute/path/to/new/safety-work
export OUT="$SCRATCH/report" JOBS=3
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p "$SCRATCH"
for v in 12 13 14; do
  app="APP$v"
  python3 tests/range/native.py --app-root "${!app}" --out "$SCRATCH/native$v"
  export "CORE$v=$SCRATCH/native$v/core.a"
done
bash tests/v0.1.1-dev14/safety/replay.sh baseline
bash tests/v0.1.1-dev14/safety/replay.sh candidate
```

With native baselines already captured, `cached` authenticates their archived reference data and reruns scoring. Use `build` followed by individual panel names to resume the dev14 run. Use `score` after all three arms are available. The packaged report requires no recording bank to check.

```bash
python3 tests/v0.1.1-dev14/safety/check.py validation/v0.1.1-dev14/safety
```

The reported comparisons reuse authenticated dev12 and dev13 captures on the ten pre-existing panels. Both reference engines ran on the new modulation panel before the candidate was evaluated. The original streams and the earlier validation tables retain their own identifiers and hashes. This directory contains no recordings.

## New modulation controls

Sixteen pitch and start-time combinations yield 48 groups. The first eight lie near the difficult two-line split and vary pitch, sample rate, alignment, duration and relative strength. The remaining eight run from 32.52 to 2,147.3 Hz, including two- and three-line interference. Each group has an idle comparison and four turns of ±2 or ±5 cents. Movement is common to all components and takes 60, 90, 110 or 165 ms. Reference frequencies include 390 and 490 Hz. Each moving waveform is bit-identical to its matched control before movement, including the engine response up to the first changed sample. The three disturbance types are listed below.

- **Crossfade** changes even and odd harmonic amplitudes in opposite directions, with a raised-cosine excursion of 70%.
- **Trough** puts a common Gaussian dip at the midpoint of the imposed turn, down to 3% of the usual amplitude.
- **Vibrato** adds a 4.95 Hz oscillation at up to ±4 cents to every component. It begins before the turn and tapers after it. The control has this same oscillation.

The movement window ends when the ramp stops. The brake window covers the next 160 ms and the tail extends from 160 through 430 ms after stopping. Each adjacent pair must have both tracked readings within that window. The signed response subtracts the matched control and orients downward turns as positive. Negative responses below −0.1 cent, excess displacement above 1 cent and shortfalls exceeding 1 cent are counted separately. The error is relative to the imposed change at the current sample. Reported support counts require valid readings in both streams. Absolute step residuals subtract programmed motion, including vibrato. Reverse steps use the raw response and can include a legitimate correction toward the final value. Control displacement against itself is zero by definition. Use its residual variation and jump counts to assess stability. Control trials with vibrato have zero commanded turn but their pitch varies.

## Established panels

- **Fixed.** Two sample rates × five frequency offsets × three ratios × nine input alignments. Original scores are checked against their archived inputs. Adjacent supported readings contribute to the window of the later reading. Dip means within 48 ms of a minimum, late begins at 1.813 seconds. Step thresholds are absolute cents. Total variation is the sum of absolute steps.
- **Mirror.** Eight stationary prefixes selected for dev11 motion. Each prefix has a fixed control and 24 movements. The lower stack alone, upper stack alone, or both move by ±0.25, ±1, ±2 or ±5 cents over 75 ms. Swapping the entire level and decay profile between lower and upper components doubles the 200 inputs. The 136 original control, lower-only and both-moving streams use the historical inputs. All changed and unchanged trials remain in the result.
- **Held.** Twelve separately selected pairs from 173.17 to 1,552.33 Hz, with varied rate, phase, spacing, reference and onset timing, both envelope orders, fixed or ±1 and ±5 cents. These 312 transfer checks were kept separate from the targeted tuning trials. Their base waveform design is shared. Generalization to a new acoustic family requires additional evidence.
- **Contrast.** Matched displacement equals half the difference between upward and downward responses. Only a coordinated pair has a single known displacement. Bias is the absolute difference between the midpoint of those responses and the fixed control. Physical bounds are the lower and upper component frequencies at each callback. Both controls leave ordinary estimator delay visible. A stationary carrier that has not moved yet can be outside the interval on a fast change.
- **Directional displacement.** For a coordinated pair, subtract the pitch of the fixed control from the moving output, then subtract the imposed change. A positive signed error lies ahead of the target. A negative value trails the target. Absolute error is averaged separately by direction and pooled across both. This score exposes common bias that can cancel in a matched contrast.
- **Signed response.** The first 240 ms are scored against the identical fixed control at each callback. Negative displacement is a signed disagreement relative to that control. A backward step is a raw change opposite the imposed direction, including the return from an overshoot. Active steps have both readings inside the 75 ms ramp. Stop steps include the interval that crosses the ramp end. Midpoint timing requires three consecutive supported callbacks and records the third. Values for one moving component are diagnostics because the stationary component remains valid.
- **Historical beat panel.** The dev1 native renderer and scorer retain 2,640 trials and four strobe rows per trial. Verification regenerates PCM hashes and recomputes scores from every packed frame. The extra step table covers multi-string trials. Its anchor window is centered on the scheduled minimum, with both samples of each pair required inside the window. Raw steps include true motion and octave errors. They must be interpreted alongside the original scores.
- **Other panels.** The dev12 unison suite spans 864 cases over 12 frequencies. The dev11 replay adds 864 cancellations on recordings across eight instrument families and 120 late accordion/harp trials. The dev10 suite supplies 1,728 matched trough probes and 432 deeper cancellations. Dev6 contributes 1,152 extended synthetic cases. Physical-interval departure counts on cancellation tests are separate from the recorded-source long-stop metric.

The signed historical audit covers coordinated ramps and reversals on two and three components. It counts raw steps opposite the final imposed sign during a turn and after the stop. Its absolute errors use the programmed center and include alternate components and octave errors. The original beat score uses the physical component interval for stationary mixtures. Sources, modes and shared controls are correlated. Pooling step counts across panels would mix incompatible definitions and double-count inputs.

The additional `microsteps.csv` tables measure raw absolute cent steps in the fixed-control subset of three cancellation panels. Adjacent tracked samples are assigned by pair midpoint to half-open windows relative to the scheduled minimum. Minimum spans −48 to +48 ms, recovery spans +48 to +168 ms, and late spans +168 to +398 ms. On synthetic signals, `false_upper` moves an upper partial while holding the nominal fundamental fixed. Recorded controls have no programmed turn and can still exhibit natural fluctuations.

The paired `matched.csv` tables count added and lost three-reading midpoint crossings. Earlier and later timing use the retained subset, so a new hit cannot make an unchanged retained hit appear faster. In `beats/direct.csv`, each row is one changed stream. Added and removed threshold crossings use the intersection of consecutive tracked readings in the 1.01–1.51 s window and retain the number of strings, direction and mode.

## Bass confirmation ablation

This optional diagnostic reproduces the pre-confirmation trial using a temporary copy of the final native archive. It recompiles the settling translation unit once with the preceding-hop check removed and once per arm with diagnostics. Neither app sources nor the clean archive are modified. To generate the two bass CSV files separately, run the command below with the same environment as above.

```bash
python3 tests/v0.1.1-dev14/safety/bass_reversal.py \
  --app "$APP14" --core "$CORE14" --audio "$AUDIO" --out "$OUT"
```

The two synthetic pairs come from historical beat indices 1752–1754 and unison scene 11. The recorded tuba uses the long-panel quick and reverse trajectories with the original signed displacement inverted. Each of four waveforms runs in Standard, Pro Strong and Basic. The script requires byte-identical native output from instrumented and clean builds. It exports the clean core hashes and driver output hashes. These 12 diagnostic streams are separate from the 9,022-playback count.

A marker identifies a call to the bass reversal adjustment that satisfied all current-hop criteria. At the selected guide, the diagnostic evaluates the level, cent offset and slope spread for each harmonic order 3 through 6 at the current hop and the preceding hop. Hop numbers are one-based. Levels are relative to the current gate. Velocity is the signed filter velocity used for direction. The adjustment field is the unclamped request. The measured output can differ after the 1.4-cent clamp and subsequent output processing. A marker passes the prior-hop check only if all four offsets have the same sign as velocity, all spreads are at most 1.20 cents and each level meets the gate.

## Unison step audit

An optional follow-up checks every stationary stream on which the count of steps over 1 cent changed between dev13 and dev14. Both drivers must reproduce their original stream hashes. The table retains each changed step on these streams with the pair's physical frequency interval. The count includes any supported step with the later observation at or after 120 ms. This is a diagnostic subset of the unison panel.

```bash
python3 tests/v0.1.1-dev14/safety/unison_deltas.py \
  --app13 "$APP13" --core13 "$CORE13" --app14 "$APP14" --core14 "$CORE14" --report "$OUT"
```
