# MONO response tests for 0.1.1-dev14

[Results](../../../validation/v0.1.1-dev14/transfer/README.md) · [Source-clock method](../../v0.1.1-dev13/transfer/README.md) · [Multi-turn player](../../v0.1.1-dev11/transfer/README.md)

## Reproduction

From the Dev root, audit the published receipt, trial, direction, hold and continuity tables with Python 3.10 or later.

~~~bash
python3 tests/v0.1.1-dev14/transfer/verify.py validation/v0.1.1-dev14/transfer base
python3 tests/v0.1.1-dev14/transfer/verify.py validation/v0.1.1-dev14/transfer
~~~

For full signal replay, use the release toolchain, NumPy, SciPy, SoundFile, Python, Bash, a C++17 compiler, the expanded recording bank and the earlier tests and validation files from this package. Export AUDIO for the folder containing catalog.csv and sources.csv. Set WORK and OUT to separate fresh directories for temporary data and results. Export APP12, APP13 and APP14 for their Android project directories, CORE12 through CORE14 for their compiled core.a archives, and PRIMARY12 through PRIMARY14 for the corresponding primary captures with long/identity.json, long/inputs.csv and traces. Only the last stages use the candidate. Never overwrite earlier results.

~~~bash
export JOBS=3
runner=tests/v0.1.1-dev14/transfer/replay.sh
bash "$runner" render historical extension baseline
bash "$runner" mirror series unseen boundary timbre branch hold reserve final
~~~

To reuse archived dev12 and dev13 captures, set CACHE13 to the final dev13 transfer scratch tree, then replace historical with cache. This is the path used in the published evaluation. Each reused native stream is rehashed from the captured samples and checked against the dev13 receipts. The mirror stage uses the legacy reflection driver's candidate slot and renames it to the actual build. For exact historical archive checks, compiler and dependency versions must match those used for the original runs. Raw snapshots, native libraries and audio files are external inputs to the full run.

## Schedule

| Folder | Streams per build | Design |
| --- | ---: | --- |
| series | 1,728 | Two to five successive adjustments on 96 recordings with both final directions and hold |
| unseen | 864 | Additional 48 recordings introduced in dev13 |
| timbre | 864 | Pitch movement and spectral balance changes with corresponding controls |
| boundary | 1,296 | Harp and accordion, three alignments, six target grids per recording, release tails |
| mirror | 2,016 | All 1,440 reflected shifts on the original 96 recordings plus 576 dry and gain-dip controls |
| hold | 576 | New matched control that stops before each reversal |
| branch | 648 | New no-pause, brief and full-pause branches on 24 of the dev13 recordings |
| reserve | 864 | New multi-turn test on 48 additional recordings |
| **Total** | **8,856** | **577,674 native callbacks per build in the baseline** |

All tables count correlated observations. The 1,440 corresponding original shifts are already in the primary evaluation and are not counted again here. Every schedule includes Standard, Pro Strong and Basic. The profiles are repeated measurements on the same audio.

The reserve set excludes 432 distinct upstream file hashes used by the primary, relative, direction, long-pause, series, timbre and dev13 unseen rosters. Disjointness is scoped to those rosters. The broad all-bank detection tests can include these recordings. The selection excludes files flagged for review and allows up to 31 cents of reference drift in all families so the remaining free-reed recordings can qualify. It chooses six upstream files per family by a reproducible ranking that favors less represented instruments and pitch bands. Each file uses an original-register and an octave-lowered schedule. The final step is 0.4, 0.75, 1.5, 3, 6 or 12 cents. The paired arms share a byte-identical prefix including the earlier adjustments.

Together the new reserve schedules cover 44.1 and 48 kHz, A4 references from 390 to 490 Hz, detuning offsets on both sides of ±50 cents, direct, microphone and pickup routes, flat levels and level dips. The branch schedules use lower-octave playback to leave enough tail for a 600 ms pause. The same first offset is followed by a hold, another adjustment in its direction, or a reversal. Delays of 0, 100 and 600 ms separate the first movement from the last. Each hold and its two moving alternatives share a common waveform until the branching instant. A change of playback rate transposes every partial and affects the envelope and vibrato rate. Octave-lowered clips are treated separately from recordings made in their original register.

## Direction and timing

A matched hold for each primary and opposite-sign reversal reproduces its first offset, holds it for 100 ms and continues to hold after 385 ms. The moving arm reverses over the next 105 ms. Input prefix equality and native callback equality are mandatory through the split. The two arms are aligned to the same source position with invalid observations excluded. Each sign's reversal minus its own hold is oriented toward the commanded shift. The mean of the two signed responses gives the paired effect. The direct comparison uses the original callback clock. A difference from the hold measures the effect of adding the movement, including interactions with source timing and the estimator. It cannot establish the absolute pitch of an instrument playing with vibrato.

The historical displacement subtracts the most recent paired output before the turn. It can remain negative while the response relative to the hold is positive. Both are measured at 0–100 and 100–240 ms from the branch. At 100–600 and 450–600 ms after the stop, the historical measure uses total displacement from neutral. Its target then differs from the hold-relative target. The matched-hold table first requires a historical target of at least 0.1 cent and a finite historical observation. It reports additional missing comparisons explicitly. Measured responses below −0.1 cent oppose the command, those within ±0.1 cent are weak, and those above 0.1 cent agree. These thresholds only apply to analysis.

Timing tables use the first 240 ms after the turn and require at least 0.1 cent of requested hold-relative motion. Two consecutive supported readings confirm a crossing. The reported latency is the time of the second reading. Correct refers to hold-relative movement above +0.1 cent. Net correct measures movement from the last pre-turn position. Recovered requires a prior net lag below −0.1 cent and a later net confirmation. Halfway requires reaching half the full move. Overshoot counts supported readings more than 1 cent beyond the full shift after motion stops. Each arm retains its own coverage and crossing counts. Missing or late responses are excluded from timing medians and remain visible in the counts.

For the multi-turn panels, the frozen per-arm neutral is the dev12 control. Each build's own neutral is also scored. Matched error is half the difference in residuals for the positive and negative arms at the same source instant. Common tables use all compared versions' supported positions. A fixed-target step is the change between two valid successive readings with the same target. Opposing steps can include natural movement of the recording. Changes in direction and thresholds are summarized separately from error and latency. The boundary test excludes the last 16 ms before release from its response window and retains the separate release measures. The historical mirror uses the original frozen control and strict tolerance. The fixed dev13 groups in the cross tables contain 74 prior departures and 16 unresolved cases.

## Audit files

- The files prefixed with baseline- were computed before scoring the candidate. Receipts contain digests of the ordered PCM and native output hashes. Each per-stream table provides the underlying records.
- Visibility counts changed streams, selection fields and harmonic-channel fields between each pair of builds. For the hold and mirror captures, the counts use the historical probe format. For other captures the native player records 30 fields and the scripts attach source and playback coordinates.
- Polarity counts transitions between response classes on common historical support. Changed readings identify individual movement differences above numerical tolerance. Response and changed arms track the per-arm effects by source, family, direction, delay and mode.
- The historical series, branch, unseen and reserve summaries include opposing steps, support, latency, arrivals, departures and terminal runs. These use shorter and different windows than the primary settling panel. They must stay separate from its departure counts.
- The mirror native-step tables retain both individual directions. They count consecutive same-target callbacks with raw movement against the requested direction, in 0–100, 100–240 and 240–480 ms windows. This can reveal a jump or a premature release hidden by combining the signs. The step ledger reports both increases and removals against dev13. The combined 100–480 ms window includes a backslide measure, the largest cumulative movement against the command over consecutive strictly opposing same-target steps.

## Development checks

Run `python3 tests/v0.1.1-dev14/transfer/selection.py validation/v0.1.1-dev14/transfer` to check the archived candidate summaries and compare the seventh candidate’s focused observations with the final full replay. The exploratory binaries are identified by hashes and are excluded from the app and Dev packages. These comparisons are diagnostic. They do not isolate one parameter because the candidate builds changed more than one part of the estimator. The screen covered the full historical reversal roster for the third and fifth candidates. The focused subset used the muted horn and chromatic harmonica. The seventh candidate was frozen, then superseded during verification because of an independent safety finding. The final candidate added a prior-window consistency check on bass reversals. The new reserve was already running on candidate seven at this point. Those results did not inform the change. All panels were replayed on the new core. The screen and focused observations overlap the formal evaluation.
