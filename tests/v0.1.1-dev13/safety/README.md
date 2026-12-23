# MONO safety and direction replay

Run the ten panels with Linux, Bash, GCC 14, Python 3.12, NumPy, SciPy and SoundFile. The extracted development kit supplies the existing native drivers, test renderers and frozen inventories. The separate expanded recording bank supplies the recorded cancellations. Use one untouched Android tree for each version. Build the native archives with the same GCC options as the reference builds.

```bash
# Run from the root of InstrumentTuner110_Dev.
export APP11=/absolute/path/to/dev11/InstrumentTuner110_Android
export APP12=/absolute/path/to/dev12/InstrumentTuner110_Android
export APP13=/absolute/path/to/dev13/InstrumentTuner110_Android
export AUDIO=/absolute/path/to/InstrumentTuner110_RealAudio
export SCRATCH=/absolute/path/to/new/safety-work
export OUT="$SCRATCH/report" JOBS=2
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p "$SCRATCH"
for v in 11 12 13; do
  app="APP$v"
  python3 tests/range/native.py --app-root "${!app}" --out "$SCRATCH/native$v"
  export "CORE$v=$SCRATCH/native$v/core.a"
done
bash tests/v0.1.1-dev13/safety/replay.sh baseline
bash tests/v0.1.1-dev13/safety/replay.sh candidate
```

Once the baseline stage is available, individual candidate stages can be replayed in the same scratch directory. Start with `build` and follow with one or more of `mirror fixed held beats unisons recorded late deep trough expanded`. Use `score` for all comparisons after capture. The three historical builds are expected to use the same compiler and numeric environment. Byte-for-byte checks will flag a changed reference. The rapid screening script accepts an isolated scratch path, app path and native archive. It tests only the 136 original movement streams and 270 stationary streams against existing records.

## Methods

- **Fixed.** Two sample rates × five frequency offsets × three ratios × nine input alignments. Both earlier versions are replayed and every output is checked against the dev12 inventory. Adjacent supported readings contribute to the window of the later reading. Dip means within 48 ms of a minimum, late begins at 1.813 seconds. Step thresholds are absolute cents. Total variation is the sum of absolute steps.
- **Mirror.** Eight stationary prefixes selected for dev11 motion. Each prefix has a fixed control and 24 movements. The lower stack alone, upper stack alone, or both move by ±0.25, ±1, ±2 or ±5 cents over 75 ms. Swapping the entire level and decay profile between lower and upper components doubles the 200 inputs. The 136 original control, lower-only and both-moving streams must reproduce the old input and output hashes. All changed and unchanged trials remain in the result.
- **Held.** Twelve separately selected pairs from 173.17 to 1,552.33 Hz, with varied rate, phase, spacing, reference and onset timing, both envelope orders, fixed or ±1 and ±5 cents. These 312 transfer checks were kept separate from the targeted tuning trials. Their base waveform design is shared. Generalization to a new acoustic family requires additional evidence.
- **Contrast.** Matched displacement equals half the difference between upward and downward responses. Only a coordinated pair has a single known displacement. Bias is the absolute difference between the midpoint of those responses and the fixed control. Physical bounds are the lower and upper component frequencies at each callback. Both controls leave ordinary estimator delay visible. A stationary carrier that has not moved yet can be outside the interval on a fast change.
- **Directional displacement.** For a coordinated pair, subtract the pitch of the fixed control from the moving output, then subtract the imposed change. A positive signed error lies ahead of the target. A negative value trails the target. Absolute error is averaged separately by direction and pooled across both. This score exposes common bias that can cancel in a matched contrast.
- **Signed response.** The first 240 ms are scored against the identical fixed control at each callback. Negative displacement is a signed disagreement relative to that control. A backward step is a raw change opposite the imposed direction, including the return from an overshoot. Active steps have both readings inside the 75 ms ramp. Stop steps include the interval that crosses the ramp end. Midpoint timing requires three consecutive supported callbacks and records the third. Values for one moving component are diagnostics because the stationary component remains valid.
- **Historical beat panel.** The dev1 native renderer and scorer retain 2,640 trials and four strobe rows per trial. Verification regenerates PCM hashes and recomputes scores from every packed frame. The extra step table covers multi-string trials. Its anchor window is centered on the scheduled minimum, with both samples of each pair required inside the window. Raw steps include true motion and octave errors. They must be interpreted alongside the original scores.
- **Other panels.** The dev12 unison suite spans 864 cases over 12 frequencies. The dev11 replay adds 864 cancellations on recordings across eight instrument families and 120 late accordion/harp trials. The dev10 suite supplies 1,728 matched trough probes and 432 deeper cancellations. Dev6 contributes 1,152 extended synthetic cases. Physical-interval departure counts on cancellation tests are separate from the recorded-source long-stop metric.

Native outputs were collected offline. Older beat and cancellation panels reuse verified captures. New mirror, independent pair and fixed sweeps were run on both prior native archives. The candidate is run on all panels. Repeated modes, sources and shared controls are correlated. The number of trials is a playback count.

## Follow-up on one-hop corrections

The branch replay compiles temporary objects using the same GCC flags and native source order as the main benchmark. The script expects the archived object names and exact dev12 and dev13 implementation text. It removes the split predictor, the phase transition change, the masked movement check, the fading-root correction or the slow crossing adjustment separately. For phase it restores the entire dev12 branch including the entry conditions. For split it restores the dev12 publication clamp as well. Event selection uses all changed historical streams. The reported branch is the omission that changes the final observed pitch. All archived dev12 and dev13 observations remain available in the comparison. The conclusion is restricted to the edited callbacks. Fixed trials have zero commanded movement irrespective of the generator's stored amount parameter.

The signed historical audit covers coordinated ramps and reversals on two and three components. It counts raw steps opposite the final imposed sign while crossing and after the stop. A backward step after a stop can be a correction toward the proper value. Its absolute error columns are against the programmed center and include alternate components and octave errors. The historical score for a stationary mixture uses the physical component interval.

To validate the delivered report without rebuilding native code, run this command from the development root.

```bash
python3 tests/v0.1.1-dev13/safety/check.py validation/v0.1.1-dev13/safety
```
