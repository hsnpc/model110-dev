# MONO recognition and continuity across the full recording bank

[Results](../../../validation/v0.1.1-dev11/bank/README.md) · [Historical procedure](../../v0.1.1-dev10/bank/README.md)

## Reproduction

From the developer kit root, use the [reference toolchain](../../v0.1.1-dev6/README.md), the external recording bank and an empty scratch area. Keep Python assertions enabled. Allow at least 10 GB in scratch. The acoustic controls need FFmpeg with Rubber Band support. Exact stream hashes depend on the compiler and numerical libraries.

~~~bash
export APP6=/absolute/dev6/InstrumentTuner110_Android
export APP9=/absolute/dev9/InstrumentTuner110_Android
export APP11=/absolute/dev11/InstrumentTuner110_Android
export AUDIO=/absolute/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=6
bash tests/v0.1.1-dev11/bank/run.sh
~~~

The [three-version summary](three_versions.py) joins the measurements for each of the eight families and 71 instrument groups. It pairs independently calculated acquisition, continuity and same-target stability statistics by group.

The [runner](run.sh) restores the dev9 reference tables and verifies them against the historical digests. The dev6 project supplies a historical ocarina control. The dev9 and dev10 bank runs have identical native output and control tables. [The archive check](history.py) compares both versions against those digests, then [the receipt](receipt.py) validates the candidate and its correspondence to both releases. The measurements in this directory are from the C++ engine before Android polling.

For separate stages in the same fresh scratch area, run the commands below. Run the first group once, allow all three groups to finish before reading the tables in `$SCRATCH/next/compact`, and use a new folder for another candidate. Independent panels can run in parallel. The score pass waits for completed primary batches. Levels requires the tails tools and the ordinary runs produced by the score pass.

~~~bash
t=tests/v0.1.1-dev11/bank/run.sh
bash "$t" prepare build restore oca_base mutes9
bash "$t" main score controls range tails levels
bash "$t" mutes11 oca assess receipt
~~~

With existing full dev9 and dev10 bank scratch captures, the following optional commands repeat the input and baseline checks after restore. They also compute the baseline location of each pair near a note boundary. The original recording set must contain the paths in the range catalog. The runner creates a compatible legacy `clips.csv` in scratch if necessary.

~~~bash
dir=tests/v0.1.1-dev11/bank
export PYTHONPATH="$PWD/tests/release18/prestudy/utils:$PWD/tests/release16"
export OPENBLAS_NUM_THREADS=1
old9=/absolute/dev9-bank/next
old10=/absolute/dev10-bank/next
python3 "$dir/history.py" "$SCRATCH/next" "$old9" "$old10"
cache="$old9/lab/cache/$(sha256sum "$old9/native/core.a" | cut -d' ' -f1)"
python3 "$dir/boundary_steps.py" "$SCRATCH/next" "$cache"
python3 "$dir/bass_grid.py" baseline --reference-cache "$old9/lab/cache"
~~~

The optional diagnostic [prepass](prepass.py) records branch coverage from a temporary dev10 build, then verifies each output against the production dev9/dev10 stream. The original run stopped at the candidate handoff. Each observed start contributes once per flag. Checked means control reached the estimator, proposed means it returned a candidate and used means the engine published one. This diagnostic covers a prefix of the original replay queue. It cannot estimate the rate of these events during tuning. To repeat precisely that subset after restore, use the saved batch list. The full production replay uses its own cache and player.

~~~bash
export APP10=/absolute/dev10/InstrumentTuner110_Android
export CORE10="$old10/native/core.a"
list=validation/v0.1.1-dev11/bank/prepass-batches.csv
python3 "$dir/prepass.py" "$list"
python3 "$dir/coverage.py" "$SCRATCH" "$list"
~~~

## Interpretation

- The primary bank uses 3,247 excerpts from 2,577 upstream hashes. Each run pairs the source, mode, sample rate, input gain path and sample offset. Direct input and simulated microphone gain both use the MIC profile. Strong means Basic, prostrong means Pro Strong. The three panels contain 32,470 ordinary starts, 12,160 extra offsets and 24,760 balanced starts.
- A nominal lock needs three consecutive readings within 50 cents of the label. A wrong run and an octave run require three consecutive readings in that category. A start can have more than one outcome. An empty interval contains no tracked reading. A sounding pitch may differ from the catalog note.
- [Boundary measurements](boundary_steps.py) keep a fixed set of adjacent tracked callbacks when one endpoint is 44–56 cents from its displayed target in the dev9 and dev10 baseline. This is the region touched by semitone hysteresis. A same-target pair keeps the same displayed target, an adjacent pair changes it by one semitone, and a leap changes it by more. The metric is motion in absolute Hz converted to cents. Counting a large interval does not label it a false jump. The displayed target and internal search reference can differ. The dedicated turn tests inspect the source-controlled movement separately.
- [Stability](stability.py) checks threshold crossings over all adjacent same-target readings. An excursion measures the middle of a same-target triple outside the range of its neighbors. Missing readings and target changes interrupt a sequence. The restored dev8 comparison in this table preserves the older regression history. The current comparison uses dev9, which has the same bank observations as dev10.
- [Instrument groups](instruments.py) retain acquisition deadlines, changes in labels, and loss after activation. [Timing](offsets.py) also checks the original acoustic guide at fixed 100 ms ticks. [Low notes](bass_grid.py) use two window pairs and compare root estimates separately from agreeing upper orders. These references reflect the recording's own vibrato or drift.
- The 324 ocarina and 864 muted trumpet starts preserve all four harmonic channels. Changed primary MONO streams are recaptured with those channels for both versions. The main stream hashes cover MONO and callback metadata. There is no all-channel equality claim outside the captured cases.
- The 24,693 auxiliary starts cover extreme note boundaries, amplitudes, transformed tones, polyphonic interference presented to MONO, and decay. Results for these and the focused checks are separate from the 69,390 primary starts. Conditions overlap and are not independent sources.

Use `python3 tests/v0.1.1-dev11/bank/verify.py` to check the retained counts and digest relationships after extraction without the audio cache. This is a regression check for this specific build. Replaying new versions requires a fresh comparison and a review of any deltas.
