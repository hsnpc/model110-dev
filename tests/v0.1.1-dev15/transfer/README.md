# MONO response tests for 0.1.1-dev15

[Results](../../../validation/v0.1.1-dev15/transfer/README.md) · [Previous methods](../../v0.1.1-dev14/transfer/README.md) · [Multi-turn player](../../v0.1.1-dev11/transfer/README.md)

## Reproduction

From the Dev root, audit the published receipt, trial, direction, hold and continuity tables with Python 3.10 or later.

~~~bash
python3 tests/v0.1.1-dev15/transfer/verify.py validation/v0.1.1-dev15/transfer base
python3 tests/v0.1.1-dev15/transfer/verify.py validation/v0.1.1-dev15/transfer
~~~

For full signal replay, use the release toolchain, NumPy, SciPy, SoundFile, Python, Bash, a C++17 compiler, the expanded recording bank and the earlier tests and validation files from this package. Export AUDIO for the folder containing catalog.csv and sources.csv. Set WORK and OUT to separate fresh directories for temporary data and results. Export APP13, APP14 and APP15 for their Android project directories, CORE13 through CORE15 for their compiled core.a archives, and PRIMARY13 through PRIMARY15 for the corresponding primary captures with long/identity.json, long/inputs.csv and traces. Only the last stages use the candidate. Never overwrite earlier results.

~~~bash
export JOBS=2
runner=tests/v0.1.1-dev15/transfer/replay.sh
bash "$runner" render historical extension baseline
bash "$runner" mirror series unseen boundary timbre branch hold reserve new final
~~~

To reuse archived dev13 and dev14 captures, set CACHE14 to the final dev14 transfer scratch tree, then replace historical with cache. This is the path used in the published evaluation. Each reused native stream is rehashed from the captured samples and checked against the dev14 receipts. The mirror stage uses the legacy reflection driver's candidate slot and renames it to the actual build. For exact historical archive checks, compiler and dependency versions must match those used for the original runs. Raw snapshots, native libraries and audio files are external inputs to the full run.

## Schedule

| Folder | Streams per build | Design |
| --- | ---: | --- |
| series | 1,728 | Two to five successive adjustments on 96 recordings with both final directions and hold |
| unseen | 864 | Additional 48 recordings introduced in dev13 |
| timbre | 864 | Pitch movement and spectral balance changes with corresponding controls |
| boundary | 1,296 | Harp and accordion, three alignments, six target grids per recording, release tails |
| mirror | 2,016 | All 1,440 reflected shifts on the original 96 recordings plus 576 dry and gain-dip controls |
| hold | 576 | Matched control that stops before each reversal |
| branch | 648 | No-pause, brief and full-pause branches on 24 of the dev13 recordings |
| reserve | 864 | Multi-turn test on 48 additional recordings |
| fresh | 774 | Final adjustments on 43 transfer-disjoint recordings with a stop in place of the last turn |
| release | 1,152 | Eight signal conditions on 16 familiar recordings with a second reversal, continuation and plateau |
| **Total** | **10,782** | **8,856 historical streams and 1,926 additional streams** |

All tables count correlated observations. The 1,440 corresponding original shifts are already in the primary evaluation and are not counted again here. Every schedule includes Standard, Pro Strong and Basic. The profiles are repeated measurements on the same audio.

The reserve set excludes 432 distinct upstream file hashes used by the primary, relative, direction, long-pause, series, timbre and dev13 unseen rosters. Disjointness is scoped to those rosters. The broad all-bank detection tests can include these recordings. The selection excludes files flagged for review and allows up to 31 cents of reference drift in all families so the remaining free-reed recordings can qualify. It chooses six upstream files per family by a reproducible ranking that favors less represented instruments and pitch bands. Each file uses an original-register and an octave-lowered schedule. The final step is 0.4, 0.75, 1.5, 3, 6 or 12 cents. The paired arms share a byte-identical prefix including the earlier adjustments.

Together the dev14 reserve schedules cover 44.1 and 48 kHz, A4 references from 390 to 490 Hz, detuning offsets on both sides of ±50 cents, direct, microphone and pickup routes, flat levels and level dips. The branch schedules use lower-octave playback to leave enough tail for a 600 ms pause. The same first offset is followed by a hold, another adjustment in its direction, or a reversal. Delays of 0, 100 and 600 ms separate the first movement from the last. Each hold and its two moving alternatives share a common waveform until the branching instant. A change of playback rate transposes every partial and affects the envelope and vibrato rate. Octave-lowered clips are treated separately from recordings made in their original register.

## Close turns and release

The fresh set excludes 480 upstream hashes from the seven rosters above and the dev14 reserve. It selects up to six hashes per family using instrument and pitch-band diversity, with a deterministic hash of the upstream recording SHA-256 as the tie breaker. Eligible excerpts have at least 1,198 ms available, MIDI 24–106, no review flag and reference drift within 35 cents. One free reed met all conditions. The other seven families supply six sources each. Both the original and octave-lowered variants stay together. The 43 sources provide 86 schedules with one per rate of 44.1 and 48 kHz per source. A4 values run from 390 to 490 Hz. The imposed waveform defines motion. Nominal notes give a coarse support check.

Freshness has a defined scope. The additional [exposure audit](exposure15.py) checks the older movement and holdout rosters listed in the dev10 test scripts, including the early dev2 reversal experiments. Fourteen sources in six families have no match even under this wider definition. The full bank tests and unrelated studies can use these recordings. The release set deliberately reuses two series recordings per family. It is a controlled stress test.

The command moves away for 70 ms starting at 155 ms, reverses back over 90 ms starting at 255 ms, then waits 0, 24, 48, 72, 120 or 185 ms. The last branch remains still, continues in the same direction or makes a second reversal over 65 ms. Fresh commands move 8 cents before branching and 0.5 to 20 cents after. Release uses two schedules, ±12 cents before branching with 5 cents after 24 ms or 14 cents after 72 ms. Every schedule includes the same three profile configurations on the three branches. Direct means microphone input profile with external gain processing bypassed. Pickup uses its dedicated input profile. The microphone path includes block-based gain processing.

Eight release conditions apply to the same scheduled movement. Flat is the untreated motion. The shallow and deep cosine-squared dips centered on the branch reach 65% and 8% amplitude. Vibrato has a 9-cent peak there and runs at 5.5 Hz. Tremolo cycles at 6.5 Hz between 40% and 100% amplitude. A centered low-pass subtraction reduces the lower partials by up to 80% from 20 to 120 ms. The pluck condition mixes a new attack from the same recording 180 ms into the branch. This is controlled re-excitation and can introduce real overlap. A dropout removes 82 ms of audio centered at 105 ms, with 6 ms ramps. This tests an input interruption. No silent extension or pitch padding supplies a longer follow-up.

The handoff tables measure one-callback excursions and two-, three- and four-step net retreats at 0–100, 100–240, 240–400 and 0–400 ms. Consecutive readings must remain tracked on the same target and within 50 cents of the expected grid plus imposed curve. A one-callback excursion needs two opposite steps both strictly larger than the threshold. A retreat uses the net movement between its endpoints and can contain a smaller step in the other direction. Measurements overlap. On plateau branches only, the last nonzero direction defines a retreat.

The follow tables evaluate a separate set of holds on the moving arms. They use source-clock residuals relative to the fixed dev14 plateau control for the same shape and schedule. Three consecutive readings inside ±min(1 cent, absolute shift / 4) confirm an arrival. Three later consecutive readings outside confirm a departure. The study starts 100 ms after motion stops and uses 600, 900 and 1,200 ms endpoints. Truncated tails and missing terminal support are counted separately. Only the lowered schedules extend to those endpoints. A run over 1 cent with an incomplete ending stays separate from both confirmed returns and complete unresolved cases. The attack condition and dropout can violate the single-carrier assumption. These outcomes characterize stress under replay. The 1,440-shift historical scores retain their original definitions.

## Direction and timing

A matched hold for each primary and opposite-sign reversal reproduces its first offset, holds it for 100 ms and continues to hold after 385 ms. The moving arm reverses over the next 105 ms. Input prefix equality and native callback equality are mandatory through the split. The two arms are aligned to the same source position with invalid observations excluded. Each sign's reversal minus its own hold is oriented toward the commanded shift. The mean of the two signed responses gives the paired effect. The direct comparison uses the original callback clock. A difference from the hold measures the effect of adding the movement, including interactions with source timing and the estimator. It cannot establish the absolute pitch of an instrument playing with vibrato.

The historical displacement subtracts the most recent paired output before the turn. It can remain negative while the response relative to the hold is positive. Both are measured at 0–100 and 100–240 ms from the branch. At 100–600 and 450–600 ms after the stop, the historical measure uses total displacement from neutral. Its target then differs from the hold-relative target. The matched-hold table first requires a historical target of at least 0.1 cent and a finite historical observation. It reports additional missing comparisons explicitly. Measured responses below −0.1 cent oppose the command, those within ±0.1 cent are weak, and those above 0.1 cent agree. These thresholds only apply to analysis.

Timing tables use the first 240 ms after the turn and require at least 0.1 cent of requested hold-relative motion. Two consecutive supported readings confirm a crossing. The reported latency is the time of the second reading. Correct refers to hold-relative movement above +0.1 cent. Net correct measures movement from the last pre-turn position. Recovered requires a prior net lag below −0.1 cent and a later net confirmation. Halfway requires reaching half the full move. Overshoot counts supported readings more than 1 cent beyond the full shift after motion stops. Each arm retains its own coverage and crossing counts. Missing or late responses are excluded from timing medians and remain visible in the counts.

For the multi-turn panels, the frozen per-arm neutral is the dev13 control. Each build's own neutral is also scored. Matched error is half the difference in residuals for the positive and negative arms at the same source instant. Common tables use all compared versions' supported positions. A fixed-target step is the change between two valid successive readings with the same target. Opposing steps can include natural movement of the recording. Changes in direction and thresholds are summarized separately from error and latency. The boundary test excludes the last 16 ms before release from its response window and retains the separate release measures. The historical mirror uses the original frozen control and strict tolerance. The fixed dev14 groups in the cross tables contain the unions of failures on either sign, with 222 distinct path and mode pairs having a departure and 80 pairs unresolved.

## Audit files

- The files prefixed with baseline- were computed before scoring the candidate. Receipts contain digests of the ordered PCM and native output hashes. Each per-stream table provides the underlying records.
- Visibility counts changed streams, selection fields and harmonic-channel fields between each pair of builds. For the hold and mirror captures, the counts use the historical probe format. For other captures the native player records 30 fields and the scripts attach source and playback coordinates.
- Polarity counts transitions between response classes on common historical support. Changed readings identify individual movement differences above numerical tolerance. Response and changed arms track the per-arm effects by source, family, direction, delay and mode.
- The historical series, branch, unseen and reserve summaries include opposing steps, support, latency, arrivals, departures and terminal runs. These use shorter and different windows than the primary settling panel. They must stay separate from its departure counts.
- The mirror native-step tables retain both individual directions. They count consecutive same-target callbacks with raw movement against the requested direction, in 0–100, 100–240 and 240–480 ms windows. This can reveal a jump or a premature release hidden by combining the signs. The step ledger reports both increases and removals against dev14. The combined 100–480 ms window includes a backslide measure, the largest cumulative movement against the command over consecutive strictly opposing same-target steps.

The omitted-callback sensitivity check masks one or two historical observations beginning at the first callback on or after 100 or 150 ms from the turn. A gap breaks consecutive confirmation and never joins readings on its two sides. This analysis models the consumer missing observations. The native engine still receives all input blocks. The matched-speed table compares unrounded latencies for each version against dev14 only where both arms reached halfway, with gained or lost crossings displayed independently.

## Additional vibrato measurement

The release vibrato and flat conditions use the same shifts and nominal gain. For each of 144 matched streams, the flat pitch residual is sampled at the vibrato stream’s source time. We remove that residual and the commanded final step from the latter output. A linear least-squares fit uses an intercept, a trend, cosine and sine at 5.5 Hz from 100 to 1,200 ms after the fork’s final motion. The imposed peak is 9 cents. A fit needs 75% common coverage, four cycles of span and a design condition number at most 20. The phase lag is the principal value, modulo a period of about 181.8 ms. Timing is reported only for fits with at least 1 cent of recovered peak in every build. These controls estimate the response to an imposed oscillation. They can retain source or interaction errors.

The vibrato statistics use the previously frozen audio, with a separate checksum for the two pre-candidate tables. The analysis was added after the main baseline and initial engineering trials on the historical harmonica. The fresh reserve was excluded from candidate selection.

## Ownership and release diagnostics

A separate diagnostic adds a scope guard to an external copy of the settling translation unit. It links an isolated native archive and replays the 576 historical reversal streams and 1,152 release stress streams. The 43 new source hashes are excluded from this diagnostic. Every output must match the production hash before it enters the report. These additional replays share the same input data and are excluded from the 10,782 count.

~~~bash
bash "$runner" inspect14
bash "$runner" inspect15
python3 tests/v0.1.1-dev15/transfer/verify_arbitration.py validation/v0.1.1-dev15/transfer
~~~

The source observer is specific to these two core revisions and assumes the original object naming used in the native validation build. The dev14 observer calls the existing plateau test on a copied candidate and restores its turn state. Dev15 records the read-only plateau proposal in the engine. The event table records a row only for a reversal candidate, proposal or prior lead, a change of target after a lead, or a plateau, carrier or cycle owner. An overlap is a qualifying plateau seen on a callback with an adjacent lead or a fresh reversal measurement. Lead and proposal are in cents. Plateau and pitch columns are frequencies. The sample number and milliseconds relative to the final fork identify the event on the native stream. The observer preserves the input turn guide, current estimate, published value and first observable condition associated with release. The release reason is a classification of the callback and can coexist with other conditions. The absence of a recorded dual write checks only captured callbacks on these panels.

### Targeted interruption

The dev14 observer found bounded reversal starts on only the historical chromatic harmonica. As an additional diagnostic, each build replays that source on both signs and all settings. At 570, 600 or 633 ms after onset, the command stays fixed or adds a 10-cent move in either direction over 65 ms. A matched control shares its prefix. Four conditions leave the input untouched, insert a shallow dip, mute 74 ms with short ramps or superpose another attack. The attack deliberately introduces competing energy. Each of the 216 scheduled streams uses a production player and an instrumented player. Their native output must match byte for byte. Identical stationary inputs repeat at the three analysis origins. The distinct count deduplicates by PCM hash and mode. This diagnostic reuses one known recording and does not enter the transfer total.

The slide and opposing-step measures use the first 240 ms of each branch and orient a stationary control to the previous command. Moving arms also report direction at 100–240 ms relative to the matched stationary arm, and the first two-reading halfway confirmation by 240 ms. Different branches share history and schedules. Repeated observations on one source do not generalize across instruments.

The observer distinguishes a hard-pluck flag from a true interruption. The flag can remain active through a sustained harmonica. It is recorded separately and never used alone to classify a lead exit. Exits are attributed in order to the new plateau, missing turn support, another ineligible state, opposite evidence, age limit, changed lag, rejected proposal or exhausted residual. No exit is inferred across an absent callback.

For dev15 the observer also evaluates the qualified plateau before measuring fresh reversal evidence. At every production arbitration check it requires the earlier and later plateau observations to match field for field. The production commit path remains unchanged. All diagnostic outputs must still agree with the original native frame hashes. This can establish order independence on exercised callbacks only.

The final paired latency comparison uses common successful crossings only. The matched latency tables list gained and lost confirmations separately. The slide ledger records changed 100–480 ms steps per direction. Both tables can be independently checked with the Python standard library.

~~~bash
python3 tests/v0.1.1-dev15/transfer/deltas15.py validation/v0.1.1-dev15/transfer
~~~
