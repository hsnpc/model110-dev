# Interference, release and strobe replay

These native MONO tests cover 9,694 trials per version. The original eleven panels contain 9,022 trials. The new panel adds 672 streams. An extra analysis of 288 vibrato and release inputs uses the original 1,152-stream extended panel and verifies exact driver output digests. These repeated inputs count once.

## Clean reproduction

Run from the development kit on Linux with Bash, GCC 14, Python 3.12, NumPy 2.3.5, SciPy and libsndfile. Use a separate copy of each Android source tree, the external recording bank and new output folders. Digest checks depend on matching the original compiler, numerical libraries and CPU floating-point behavior.

```bash
export APP13=/absolute/path/to/dev13/InstrumentTuner110_Android
export APP14=/absolute/path/to/dev14/InstrumentTuner110_Android
export APP15=/absolute/path/to/dev15/InstrumentTuner110_Android
export AUDIO=/absolute/path/to/InstrumentTuner110_RealAudio
export SCRATCH=/absolute/path/to/new/safety-work
export OUT="$SCRATCH/report" JOBS=2
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p "$SCRATCH"
for v in 13 14 15; do
  app="APP$v"
  python3 tests/range/native.py --app-root "${!app}" --out "$SCRATCH/native$v"
  export "CORE$v=$SCRATCH/native$v/core.a"
done
bash tests/v0.1.1-dev15/safety/replay.sh baseline
bash tests/v0.1.1-dev15/safety/replay.sh candidate
```

Each stage checks compiled core identity against the archive it used. The baseline stage runs dev13 and dev14. The candidate stage runs dev15. Use `build` followed by the desired candidate panel names to resume an interrupted capture. Recreate `expanded` before `vibrato`. Run `score` when all native outputs are available.

The development run authenticated both older archives and used their existing unmodified captures on the eleven original panels. It recomputed the baseline tables and required each input digest, output digest, playback count and native core digest to match the archived dev14 inventory. It also compared the historical score and strobe hashes. Both baselines ran the new 672 trials and the supplementary vibrato analysis on native code. The `refresh` and `cached` stages support these two operations when the saved native captures are already available. Full clean reproduction uses the commands above.

To check the packaged score tables without compiling code or reading recordings, run the command below. This recomputes the new trial metrics from their stored callbacks and checks the grouped counts, denominators, digest links and reference rows of the comparison.

```bash
python3 tests/v0.1.1-dev15/safety/check.py validation/v0.1.1-dev15/safety
```

## Reversal during changing interference

Twelve synthetic configurations combine non-grid pitches from 46.12 to 1,082.43 Hz, sample rates of 44.1 and 48 kHz, A4 settings from 390 to 490 Hz, two or three harmonic stacks, Standard, Pro Strong and Basic modes, microphone and pickup profiles. These factors are tied to source index. Differences between modes or directions can reflect differences in pitch, source and geometry. Each configuration runs with both amplitude orderings. The interval between neighboring components stays constant in Hz while the center moves. Fundamental phases are evenly spaced at 74% of the second turn so partial cancellation overlaps the handoff. Swapping level profiles preserves each phase trajectory.

Each of 24 configurations has seven disturbances and four paths. The clean case already includes interference. Shallow and deep cases reduce amplitude at the cancellation by 43% or 96.5%. Tremolo applies a 6.3 Hz envelope. Swap redistributes gain between even and odd orders. Crest and trough put an extremum of a 3.71–6.32 Hz vibrato with depth 7, 14 or 19 cents at the cancellation. The commands name the movement of the center before vibrato.

- **Steady** has no commanded displacement.
- **Hold** makes a first turn, stopping 130 ms before the second turn would start.
- **Return** shares the first turn and moves twice its distance in the opposite direction, ending across the original pitch.
- **Continue** shares the first turn and makes a second turn of equal size in the same direction.

For return and continue, both the waveform and native output prefix must match hold through the last common sample. Stored callbacks run from 395 ms before the second turn to 500 ms after its end. Each trace preserves time in seconds relative to the start of the second movement, the known trajectory, native tracking validity, target and observed cents relative to the initial center. Unsupported pitch values are ignored.

### Scoring

- **Signed movement.** Subtract the output on the matched hold at the same callback and orient the requested direction as positive. Between 100 and 240 ms after the second turn starts, count displacements below −0.1 cent, overshoots above 1 cent and lags exceeding 1 cent against the commanded displacement so far. A supported three-callback sequence beyond half the final displacement counts as an arrival if its third callback is within 240 ms. Time is the third callback.
- **Multi-hop retreat.** For every supported five-reading window inside 100–480 ms, compare the signed displacement at the first callback with its minimum two through four hops later. Report windows losing more than 3 or 5 cents. These windows overlap. A true reversal is scored in the new direction.
- **Absolute error.** Compare the output to the physical center plus commanded movement and vibrato. The brake window spans 0–160 ms after the end of the second turn. The late window spans 160–500 ms. Tracking a valid outer component can differ from the center. Use signed movement and absolute error together.
- **Motion and stability.** Raw steps are consecutive changes in observed pitch. Residual steps subtract movement of the true center including vibrato. An excursion requires three tracked readings of the same target and two oppositely signed raw steps, each exceeding the threshold. These scores start at the second turn and run through the end of the stored trace. An excursion can be a real vibrato extremum. Count target changes and unsupported readings separately.

## Vibrato depth and release

The extra analysis regenerates the 144 sustained vibrato and 144 release inputs of the expanded panel and checks each waveform and output digest. The handoff window is 620–1,013 ms after onset and includes the taper on release inputs. The steady window is 1.02–2.10 seconds after onset. Both ends of a pair must be tracked inside the same window. Raw excursions use equal target and opposed steps, as above.

On a sustained input with at least 24 tracked observations in the steady window, fit sine, cosine and a constant at the known vibrato frequency and phase. The fitted peak amplitude is compared with 14 cents. Lag is the signed principal phase of the fit converted to milliseconds. Positive values indicate lag. It is periodic modulo one vibrato cycle and difficult to interpret when fitted amplitude is very small. Use per-frequency summaries. Unstable phase can remain even if the median lag is unchanged. Absolute error and residual steps use the known instantaneous input with no time shifts.

## Retained panels

[Original test definitions](../../v0.1.1-dev14/safety/README.md) describe modulation, neighboring stationary inputs, targeted and independent split pairs, wide beats, unisons, recorded cancellations, late movements, deep and ordinary synthetic cancellations, and the extended sweep. The distinct arrival windows and physical bounds from these panels are retained. Core and output digests are compared with dev13 and dev14. In the historical beat audit, per-frame changes and trial edits use dev13 as the reference. The direct table reports both references. Historical dev14 bass and unison development experiments remain in that version's own report.
