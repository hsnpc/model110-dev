# Natural recordings and control panels

Compare 0.1.1-dev4 with 0.1.1-dev3 on the full historical roster. Use the same Linux host environment as the earlier kit, with Bash, GCC 14.2, GNU ar, Python 3.12, NumPy, SciPy, SoundFile, libsndfile and FFmpeg with Rubber Band. Leave Python assertions enabled. Reserve about 7 GB in a new scratch directory. The audio bank is a separate input.

## Replay

Run from the Dev root with absolute paths to both app trees and the expanded audio folders.

```bash
export BASE_APP=/path/to/dev3/InstrumentTuner110_Android
export APP=/path/to/dev4/InstrumentTuner110_Android
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=6
bash tests/v0.1.1-dev4/bank/run.sh
```

The stages are `prepare compile main controls range tails score levels compare`. Pass specific stage names after `run.sh` to run them separately in the same scratch directory. The main stage needs an empty candidate output cache. The score stage can run concurrently and wait for completed batches. The levels stage needs the native score table and the players from the tails stage. An optional shared PCM cache in `$SCRATCH/lab/pcm` is checked against each original excerpt and its transform. A range input cache in `$SCRATCH/work/cache` is supported by the earlier replay scripts. Both caches hold input audio only.

The dev3 archive can be restored using the exact table differences since dev1. Set `DEV3_RESULTS` to the original results directory to check a live copy instead. Optional `DEV3_CACHE` names the native replay cache with its hash-named subdirectory. The prepare stage checks each original callback stream digest when this cache is supplied. The baseline and candidate inputs and comparison tables use the same keys. The auxiliary control files retain the host players' historical filenames. The build identity comes from the linked core, verified in the acoustic, range and tail stages.

## Reports

The detailed scorer writes to `$SCRATCH/results`. The paired reports are under `$SCRATCH/compact`. In paired-change.csv the A columns describe dev3 and B columns describe dev4. The primary stream key includes panel, ID, sample rate, gain route, profile and leading sample count. A direct feed bypasses the simulated automatic gain stage but still selects the native microphone input profile. The level sweeps include 1,560 exact duplicates from the primary panel as a consistency check. Natural clips and controls overlap.

- The paired summary compares complete classification sequences, first lock times and frequency changes independently. It also retains the bass, late-gap and upper-partial tables. Hashes of compressed CSV files cover decompressed bytes.
- The change audit replays both apps on every key with a new stream digest. It checks the two original digests and compares all four harmonics in hexadecimal including target, phase, confidence and amplitude. It requires the same native fields outside MONO frequency. Changes are listed at their exact sample indices.
- The local guide uses 100 and 160 ms windows on the source. The short guide requires the fundamental and at least one upper order to agree within five cents after 36 and 60 ms checks. Both center times are reported, once at the callback and once 1.5 hops earlier. Missing estimates remain blank. A sharper guide can be more sensitive to adjacent partials, and neither estimate establishes the intended pitch.
- The edge check uses the 12/16 and 16/18 ms tests from dev3 on changed observations within 80 ms of a clip boundary. The guide requires three agreeing upper orders. Their divided frequencies must agree across the two windows and lie within five cents of their median. These short fits are exploratory. Endpoint excursions require unchanged voiced neighbors and an unchanged target throughout.
- To verify an unchanged trial ledger, compare both dev3 and dev4 source and result digests before interpreting raw callback counts. A single trial can have both a correct lock and a later wrong run.

## Optional baseline checks

With a live dev3 cache and a completed prepare stage, count recorded callback lengths or screen the clips touched by prior output corrections before full playback.

```bash
tests=tests/v0.1.1-dev4/bank
python3 "$tests/lengths.py" --root "$SCRATCH" --cache "$DEV3_CACHE" --out "$SCRATCH/dev3-lengths.csv"
python3 "$tests/check.py" --root "$SCRATCH" --cache "$DEV3_CACHE" --app "$APP" --core "$SCRATCH/native/core.a" --out "$SCRATCH/preview" --jobs 3 --expand
```

The preview covers 75 keys with previously changed pitches, or 486 keys on those recordings with `--expand`. Neither the preview nor the observed duration screen determines eligibility for the full comparison. Duration means input coverage only. The internal tracker separately tests additional evidence.

## Adjacent steps and weak bass

The `steps.csv` table separates entry, inside and exit edges of each changed run. Both ends must be voiced with the same target. A missing exit at the end of a clip cannot establish that a transition settled. The earlier 246 positions changed since dev1 are compared independently in `prior-positions.csv` using unchanged stream digests or the detailed replay of that stream.

The supplementary `bass-local.csv` guide runs on changed readings at or below 132 Hz. It combines the divided peaks of orders 2 through 10 in two centered Hann windows of 160 and 240 ms. Each order must span at least seven periods, exceed 4% of the maximum magnitude, remain within 50 cents of nominal after division, and agree across lengths within five cents. At least three upper orders must then agree within five cents of their median and include a coprime pair. The guide is the median of the accepted estimates. The fundamental is recorded separately. No interpolation fills missing rows or extends a window beyond the source. Several upper orders can move together or stretch relative to the fundamental. Sub-cent agreement with their median is weak evidence of audible accuracy.

If an acoustic output digest changes, both instrumented players repeat that control. The `acoustic-changes.csv` table retains the exact sample position, frequency difference and signed errors relative to the rendering aim. This aim is a transposition target. It cannot establish the instantaneous frequency of an acoustic recording. The shared ring digest covers all callbacks of the tested control.

## Piano sensitivity

The `piano-fit.csv` check was added after seeing divided upper partials drift progressively sharp with increasing order. It does not replace the fixed guides. It tests whether conclusions based on the upper median depend on string stretch.

At the same two time alignments as the bass check, fit a line to the square of each divided frequency against the square of its partial number minus one. Under a single stiff-string model, the square root of the intercept predicts the first partial. The median pair slope and median intercept use common, stable orders 2–10. Require five or more orders, at least one of order four or lower and a span of four or more. Refit each window with each single order removed. Every fit must have a nonnegative physical coefficient and a median absolute residual no larger than two cents. The complete set of estimates must fit within a three-cent interval and stay within 50 cents of nominal.

The central estimate is the geometric mean of the two full fits. A closer or farther sign requires agreement throughout the range of both fits and every deletion. A mixed result means the direction depends on the estimate. These sensitivity limits are descriptive. Several strings, longitudinal modes or overlapping resonances can violate the model, and the interval is not a confidence bound.

## First candidate

The archived `pilot-summary.csv` and `pilot-hashes.csv` compare the first candidate's complete native starts and 18,453 complete controls against the revised build. The historical comparison helper takes `--first`, `--final` and `--dest` with the two scratch paths and a report directory. It requires both original scratch trees. The first build stopped during the offset starts and level sweeps. Neither incomplete panel enters its comparison. The revised build starts all panels afresh and requires no first-candidate data.
