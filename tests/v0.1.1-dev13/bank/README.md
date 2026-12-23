# MONO acquisition and fine motion on recorded instruments

[Measurements](../../../validation/v0.1.1-dev13/bank/README.md) · [Historical pipeline](../../v0.1.1-dev12/bank/README.md)

## Capture order and inputs

1. Validate every resampled audio buffer against its source. [History](history.py) verifies full native recordings against the archived table and stream hashes. Dev11 and dev12 each have 69,390 primary starts across all 3,247 excerpts. The acquisition labels and event times match on the two historical builds. Seventeen dev12 starts include pitch edits. The earlier dev9 cache is an exact common reference only for dev11 on this bank. The different controlled pitch-change inputs elsewhere in the suite are outside that equivalence.
2. Measure natural direction on the historical recordings. Record per-interval support as well as aggregate scores. Recompute small-step statistics on each native baseline independently of the candidate.
3. [Play](play.py) runs the candidate on all direct and simulated-microphone inputs with exact leading sample offsets. The first batch groups include previously changed streams. Then a rotating combination of rate, route and mode covers the complete catalog before repeating each source under the other conditions. Every input creates a new tuner. Ordering cannot carry engine state across inputs. Each 20-item batch is written atomically and scored in the original frozen order.
4. Replay 24,693 auxiliary inputs across reference shifts, transformed recordings, treble levels, overlaps, decay and other controls. Separate panels recapture all four harmonic channels for the ocarina and muted trumpet.
5. Measure fixed-time pitch errors, same-target steps, isolated excursions, crossed thresholds, and acquisition and continuity for every instrument. Recapture the union of streams changed in dev12 or dev13 across **all three cores** with the strobe recorder. The MONO hash must agree with the corresponding native recording for every stream being recaptured. Each strobe observation includes all four channels.

## Natural direction check

[Direction](direction.py) evaluates 100 ms movements within natural recordings independently of the controlled pitch-shift panels. Both centered 100 and 160 ms spectral estimates must support both endpoints. The archived spectral test requires agreement within 5 cents, sufficient cycles, a local peak and a relative level of above −14 dB in both windows. Movement requires at least 1 cent in the same direction on both estimates. Still intervals require movement no larger than 0.25 cent on both. The amplitude of the expected change comes from the geometric mean of both frequency estimates at each endpoint.

For each interval, compare the change in published cents between the callbacks nearest to those endpoints. Repeat with each callback selected 1.5 hops later, about 36 ms. This checks sensitivity to estimator latency. The lagged view is an alternative alignment of the same audio. Neither view is an independent ground truth. Flag absent readings, target switches and intervals beyond 50 cents from either reference on any build. Classify the rest as opposite when the measured change exceeds 0.25 cent in the other direction and flat when its magnitude is at most 0.25 cent. Report the count of absolute movement errors larger than 1 cent and the mean absolute error on all valid pairs. Intervals from the same source are correlated. Natural vibrato, beating and a difference in temporal smoothing can all produce disagreement with these references.

[Fixed errors](signals.py) compares the same changed callbacks against four source-waveform estimates. The comparison uses identical callback positions, with a secondary reference centered 1.5 hops earlier. All frame edits retain the old and the new frequency so a restored historical output can be verified byte for byte. The natural-direction and fine-motion panels complement the separate controlled tuning and beating benchmarks.

## Paired checks

[Publication paths](limits.py) creates a temporary instrumented build from each archived source and links it with that version's host library. Every changed dev11-to-dev13 stream must recover both production MONO hashes. The two recorders must match on the input gain counters and every recorded stage through the shared Kalman output. The trace distinguishes a candidate that was proposed from the measurement that ultimately reached MONO. An earlier common-reference build supplies the dev11 bank output, whose archived digests were checked independently. Diagnostic source files stay in the scratch directory.

[Direct comparisons](direct.py) reconstructs the dev12 and dev13 readings on the union of all changes against dev11. It pairs every 100 ms reference reading and every adjacent step or single-frame reversal at its exact sample. Added minus removed crossings must match the separately measured total for each instrument group. One table weights all edited callbacks equally and another gives every supported clip equal weight regardless of repeated alignments. The guide scores describe the edited subset. The all-start tick table covers the bank regardless of whether a correction fired.

## Replay

Use the host toolchain in [dev6](../../v0.1.1-dev6/README.md), the expanded recording bank and the archived Android projects. Run from the developer-kit root. Python assertions must be enabled. Allow at least 10 GB for a clean scratch build.

~~~bash
export PROJECTS="$(cd .. && pwd)"
export APP6="$PROJECTS/dev6/InstrumentTuner110_Android"
export APP9="$PROJECTS/dev9/InstrumentTuner110_Android"
export APP11="$PROJECTS/dev11/InstrumentTuner110_Android"
export APP12="$PROJECTS/dev12/InstrumentTuner110_Android"
export APP13="$PROJECTS/dev13/InstrumentTuner110_Android"
export AUDIO="$PROJECTS/InstrumentTuner110_RealAudio"
export SCRATCH="$(mktemp -d)"
export JOBS=4 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$PWD/tests/release18/prestudy/utils:$PWD/tests/release16:$PWD/tests/v0.1.1-dev12/bank"
dir=tests/v0.1.1-dev13/bank
bash "$dir/run.sh" prepare build restore oca_base mutes9
python3 tests/range/native.py --app-root "$APP11" --out "$SCRATCH/core11"
python3 tests/range/native.py --app-root "$APP12" --out "$SCRATCH/core12"
export CORE11="$SCRATCH/core11/core.a" CORE12="$SCRATCH/core12/core.a"
bash "$dir/run.sh" main score controls range tails levels mutes13 oca assess receipt
~~~

If the raw historical host captures are available, run these commands after restore and before candidate playback to repeat the preflight checks and include the independent direction baseline. Otherwise the fixed historical digests and MONO edits bundled with the developer kit allow paired comparisons after playback.

~~~bash
old11="$PROJECTS/bank11/next"
old12="$PROJECTS/bank12/next"
python3 "$dir/history.py" "$SCRATCH/next" "$old11" "$old12"
python3 "$dir/direction.py" "$old12" "$SCRATCH/next/direction-baseline.csv"
for i in 11 12
do
    python3 tests/v0.1.1-dev12/bank/microsteps.py "$PROJECTS/bank$i/next" "$SCRATCH/next/microsteps-dev$i.csv"
done
~~~

The host run used the same candidate archive as the other validation panels and reused only baseline data, the prepared audio and source-derived references. Core hashes depend on the host compiler and flags. To check the bundled results without the recordings, use the following command.

~~~bash
python3 tests/v0.1.1-dev13/bank/verify.py
~~~
