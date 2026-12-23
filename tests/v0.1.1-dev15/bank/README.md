# Natural pitch, short reversals and acquisition on recorded instruments

[Measurements](../../../validation/v0.1.1-dev15/bank/README.md) · [Host prerequisites](../../v0.1.1-dev6/README.md)

## Protocol

1. Verify 12,988 rendered buffers against 3,247 source excerpts. Verify dev13 and dev14 separately against their archived table and native callback hashes with [history.py](history.py). Recompute overlapping windows and the two natural-direction baselines before candidate playback. The archive uses dev9 as a shared key for storing edits. The comparison reports the actual dev13, dev14 and dev15 frequencies.
2. Run every dev15 input in a new host tuner with [play.py](play.py). Batches containing previously edited streams run first. The scorer reads batches in the fixed catalog order. Standard, Basic Strong and Pro Strong use their original gain and gate settings at 44.1 and 48 kHz. Direct and gain-emulated microphone playback use the same tuner input profile. These tests omit phone acoustics, operating system preprocessing, rendering and UI latency.
3. Compare all 69,390 starts with the acquisition and late-decay scorer. Re-run all 24,693 auxiliary trials covering transformed audio, pitch reference, attack, overlap, late decay, repeated offsets and treble input levels. Capture two additional sets with 324 ocarina and 864 muted trumpet starts.
4. Recapture every stream that has a different MONO digest on any primary build, including restored baseline frequencies. [recapture.py](recapture.py) checks every recaptured MONO digest against its original capture and verifies the four optical strobe channels. The primary recapture includes dev9 for reversible storage. Repeat the three-way comparison on edited extra and level replays. A MONO edit must preserve the sample number, tracked flag, target, clarity and RMS.
5. Pair adjacent steps, three-point reversals, per-clip direction classifications, spectral-reference errors and first-lock timing. [verify.py](verify.py) cross-checks aggregate deltas against individual samples without access to source recordings.

## Full callback and strobe coverage

The MONO and strobe streams use separate digests. [play.py](play.py) now records every dev15 output, including four strobe channels at every callback. The MONO format remains compatible with the historical scorer. Each strobe row contains detection, order, target, frequency, cents, amplitude, confidence and phase per harmonic. Floating-point values use hexadecimal print format. A single hash covers the rows in sample order for one start. This permits a full strobe comparison in subsequent builds.

Historical archives include all MONO streams and a subset of strobe streams. The additional [strobe baseline](strobe_sample.py) selects one native replay on each route for every excerpt independently of the candidate's response. The SHA-256 hash of the recording identifier assigns opposite sample rates to the routes and selects a supported noise mode on each. The replays must reproduce each of the archived dev13 and dev14 MONO digests and any prior strobe digest on the corresponding input. The sample contains 6,494 starts and overlaps the changed-stream panel.

## Short windows and paired reversals

[span.py](span.py) extends the adjacent reversal test using the same continuous-target windows. Exclude missing readings, changes of target and any incomplete window. Keep each valid start, sample and threshold fixed across all versions. Time intervals are about 23.8 ms per hop.

- For a retreat, begin with one step, then sum the next one, two, three or four steps. If their net displacement opposes the first step, use the smaller of the two magnitudes. Otherwise record zero. A multi-hop return can trigger this measure even if no single step is large.
- For opposing travel, sum the positive and negative step magnitudes separately over two, three or four hops. Take the smaller total. This measures cumulative direction changes even if several weak movements obscure the original one-step reversal.
- The [independent check](test_windows.py) tests missing samples, target changes, monotonic drift and random reversals. A one-hop retreat and two-hop opposing travel both reproduce the historical three-reading reversal counts. Windows overlap. Neither metric identifies intention or distinguishes vibrato from an incorrect turn on its own.

[alignments.py](alignments.py) applies the same definitions to centers of the original ocarina and muted trumpet windows. It requires every input reading to be a supported center in the original alignment test. This produces fewer complete windows than the original study, which keeps a valid triple even when a neighboring reading falls outside the center range. The original one-reading counts remain the primary alignment measures.

[excursions.py](excursions.py) follows each change of threshold status across dev13, dev14 and dev15 at the same sample. A dev14 increase over dev13 can be restored or unresolved. A dev14 removal can be retained or lost. New events and removals refer to samples where the two reference builds agreed and dev15 changed the status. The event log includes the published pitch change at the preceding, center and next reading. An empty path means that dev14 and dev15 produced the same frequency on that reading. The direction of acoustic movement is unknown on this natural panel.

## Direction and response

[direction.py](direction.py) uses the frozen 100 ms and 160 ms spectral estimates from each source, centered at 100 ms intervals. Both windows must show a peak within 5 cents of one another, at least seven cycles and a relative level above −14 dB. The frequency reference is their geometric mean. The [bass study](bass_grid.py) uses longer windows and a separate upper-partial consensus because short root windows exclude the deepest notes.

A directional movement requires both estimates to move at least 1 cent in the same direction. A still interval requires both to move no more than 0.25 cent. Other intervals are excluded. For the standard comparison, use the nearest callback at both endpoints. Repeat at a delay of 1.5 hops, about 36 ms. Exclude missing endpoints, target changes and intervals where any version is more than 50 cents from the reference at either endpoint. Classify an observed change of at most 0.25 cent as flat. Above this margin, report same and opposite signs separately. The sensitivity table repeats the analysis with 0.10, 0.25, 0.50 and 1.00 cent margins, split by direction, family and movement size. The reference size groups distinguish 1 through 5 cents and over 5 cents.

[movements.py](movements.py) counts transitions between correct, opposite and flat at each exact interval. On still intervals it counts the transition between flat and moving. Added and removed refer to opposite signs, or non-flat readings on still intervals. It also counts excerpts whose net event count or mean absolute movement error increased or decreased. Multiple offsets and modes of the same clip are correlated. The two alignments measure the same audio. These results describe natural pitch movement, including vibrato and beat effects. Use the controlled tuning tests for known tuning direction and settling.

[restoration.py](restoration.py) compares each interval across all three versions. The criteria are a correct direction, avoiding an opposite direction, and remaining still on a steady reference. These criteria overlap. A prior loss means dev13 passed and dev14 failed on the original interval. Restored and unresolved split those losses according to whether dev15 passed. Retained and lost gain split the previous gains in the same way. A new loss or gain means the two prior versions agreed and dev15 changed the result. Only changed observations appear in this file. Unchanged intervals contribute no paired differences. The audit checks every net change against the full direction counts.

[margins.py](margins.py) measures strict exceedances on valid adjacent same-target samples. A reversal is the distance of the center sample outside the interval between its neighbors. The [fixed-time scoring](offsets.py) keeps each tick with an eligible reference, including missing tuner observations. An arrival requires three consecutive hits. Runs with at least six eligible 100 ms ticks use the original shared arrival for the follow-up window. A departure requires three consecutive tracked errors beyond the stated tolerance.

[edges.py](edges.py) holds the dev14 positions fixed for steps with either endpoint 44 through 56 cents from its own target. Report unchanged targets, neighboring semitones and larger target jumps separately.


## Frequency changes and the publication path

[limits.py](limits.py) instruments temporary host builds from the corresponding dev14 and dev15 projects. Every changed primary stream must reproduce the uninstrumented MONO hashes and match the input gain counters and shared pitch-filter observations at every recorded hop. The branch labels describe the selected secondary publication. The baseline label includes unchanged paths for which no secondary publication is tagged.

[plateau.py](plateau.py) checks three previously flagged 44.1 kHz offsets of a D4 trombone vibrato excerpt. It records published pitch and whether a plateau, reversal or another correction was used. The host replay must reproduce each ordinary stream digest. Compare the waveform guides and the next several readings, since a correctly timed plateau may still appear as a large single step.

[spot_checks.py](spot_checks.py) searches every dev14-to-dev15 crossing of the 1- and 3-cent reversal thresholds on the dedicated ocarina and muted trumpet timing panels. It uses the same diagnostic builds and verifies the input, strobe, published MONO hashes and shared measurement fields. A row records the publication choices before, during and after the center of the triple. The size of the change at the center and the size of the reversal measure different quantities.

[upper.py](upper.py) repeats all primary starts whose dev15 publication switched to the upper-partial estimate, plus three natural recordings that showed isolated excursions in the screening build. It also renders Iowa D-flat 2 on the mirrored reversal from the long panel. The temporary trace postpones the final root check until after measuring partials three to five and keeps the same accept rule. It records one row whenever the base harmonic evidence qualifies, even when the final root check excludes the reading. Every traced natural output must match the full dev15 digest. Each traced mirror output must match its normal build byte for byte. The low-frequency test covers the root level, slope spread and displacement. At least two independently stretch-compensated upper estimates must fit within one cent. The measurements describe the conditions on selected starts and do not estimate false-positive rates for all instruments.

[waveform.py](waveform.py) measures the two historical readings and the candidate at identical callbacks whenever dev14 and dev15 differ. It uses the main 100 and 160 ms windows and a separate pair of 36 and 60 ms windows that require the root and at least one supporting partial. Each guide is also evaluated 1.5 hops earlier. Per-clip mean absolute errors average the supported callbacks within each source before averaging sources. These are measurements on the changed subset. The fixed-time tick summaries include all starts.

## Replay from the developer-kit root

The source recordings, historical app projects and native build products stay outside this kit. The host toolchain must match the archived build for exact digest checks. Keep Python assertions enabled.

~~~bash
export PROJECTS="$(cd .. && pwd)"
export APP6="$PROJECTS/dev6/InstrumentTuner110_Android"
export APP9="$PROJECTS/dev9/InstrumentTuner110_Android"
export APP13="$PROJECTS/dev13/InstrumentTuner110_Android"
export APP14="$PROJECTS/dev14/InstrumentTuner110_Android"
export APP15="$PROJECTS/dev15/InstrumentTuner110_Android"
export AUDIO="$PROJECTS/InstrumentTuner110_RealAudio"
export SCRATCH="$(mktemp -d)" JOBS=4
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/tests/v0.1.1-dev12/bank:$PWD/tests/release18/prestudy/utils:$PWD/tests/release16"
dir=tests/v0.1.1-dev15/bank
bash "$dir/run.sh" prepare build restore oca_base mutes9 preflight
~~~

If the historical native caches are available, perform these additional preflight checks. The final comparisons can also be reconstructed from archived deltas and fresh recaptures when those caches are absent.

~~~bash
old13="$PROJECTS/bank13/next"
old14="$PROJECTS/bank14/next"
python3 "$dir/history.py" "$SCRATCH/next" "$old13" "$old14"
python3 "$dir/span.py" dev13 "$old13" "$SCRATCH/next"
python3 "$dir/span.py" dev14 "$old14" "$SCRATCH/next"
python3 "$dir/span.py" join "$SCRATCH/next"
python3 "$dir/direction.py" "$old14" "$SCRATCH/next/direction-baseline.csv"
python3 "$dir/movements.py" "$SCRATCH/next" --baseline
~~~

Run all candidate groups. The auxiliary and main panels may run concurrently in an empty workspace. The level panel uses both tail binaries and the scored native panel. The recapture stage uses completed primary and auxiliary outputs.

~~~bash
bash "$dir/run.sh" main controls range tails score levels mutes15 oca recapture limits report
python3 "$dir/verify.py" "$SCRATCH/next/compact"
~~~

For a standalone consistency check of the packaged results, run the following command.

~~~bash
python3 tests/v0.1.1-dev15/bank/verify.py
~~~
