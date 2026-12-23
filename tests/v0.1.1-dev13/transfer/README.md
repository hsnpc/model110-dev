# MONO transfer tests for 0.1.1-dev13

[Results](../../../validation/v0.1.1-dev13/transfer/README.md) · [Original multi-turn and release design](../../v0.1.1-dev11/transfer/README.md) · [Shelf design](../../v0.1.1-dev12/transfer/README.md)

## Portable audit

From the Dev root, run the following command with Python 3.10 or newer. It checks archived baseline receipts, per-replay hashes, amounts of direction evidence, native output changes, midpoint timing and mirrored stop counts.

~~~bash
python3 tests/v0.1.1-dev13/transfer/verify.py validation/v0.1.1-dev13/transfer
~~~

## Reproduction

The full pipeline uses Python 3.10+, NumPy, SciPy, SoundFile, Bash, a C++17 compiler, the expanded audio bank and versioned native archives built with the settings of each release. Set APP9, APP10, APP11, APP12, APP13 to their respective Android project roots and CORE9 through CORE13 to their corresponding native core.a files. Use paths without spaces. Set AUDIO to the directory containing catalog.csv and sources.csv. Set PRIMARY11, PRIMARY12 and PRIMARY13 to the corresponding long-stop scratch folders with long/inputs.csv and traces/*.npz. The dev13 primary capture is needed at the final step only. Set WORK and OUT to separate new scratch and results directories. Leave the historical tests and results in this package at their original relative paths.

~~~bash
export JOBS=2
runner=tests/v0.1.1-dev13/transfer/replay.sh
bash "$runner" render historical extension baseline
bash "$runner" series mirror unseen timbre boundary final
~~~

For a cached historical replay, replace the historical stage with cache. Set CACHE11 and CACHE12 to the original transfer scratch roots with the captured series, boundary, timbre and legacy/reflect/dev6 folders. These caches are optional. The dev9 frozen control, the dev10 release check and the historical arm and error definitions stay the same. The dev11 and dev12 captures are authenticated against previously published outputs. Each version uses the same player for the series, unseen, boundary and timbre panels. The reflected shift replay uses the distinct historical capture driver. Its dev6 scratch slot is renamed immediately after each run.

## Independent multi-turn panel

The additional roster selects six different upstream recordings from each of eight families. It excludes the 384 source hashes in the primary, relative, direction, long-pause, previous multi-turn and shelf rosters combined. This separation applies to those panels only. Other experiments including recognition may use the same source files. Selection uses catalog availability and drift criteria, then kind and register balance and a deterministic hash. No tuning output contributes to the selection.

For each of 48 excerpts, replay a two- to five-turn sequence both at its chosen pitch and an octave down, using the MIC path. The last shift is 0.25, 0.5, 1, 2, 5 or 10 cents in either direction or zero. The sequence before the last shift is byte-identical across the three arms. The schedules retain the earlier cross-register playback code, both sample rates, off-grid transposition, level minima and gap patterns. The 96 schedules and three modes give 864 captures. A shift size is tied to a source within each family. Different modes, shifts, branches and sample times are correlated. Treat the counts as observations.

## Scoring the direction and the size of the response

- The original per-arm tests use the dev9 frozen neutral branch on historical movements and the dev11 neutral branch on new recordings. A fixed-guide error compares the output to the recorded drift plus imposed motion at that source position. Halfway confirmation requires two consecutive supported readings. The same-target opposite step counts compare the actual output change with the imposed final direction. They can also reflect the pitch motion of the recording.
- For each matched pair, compare the rising and falling outputs at equal source positions on the neutral control clock. The desired displacement is half the difference between programmed shifts. The measured displacement is half the difference between the corresponding outputs. Their difference is the response error used in the historical matched MAE. The average of the two residuals minus the neutral residual measures common bias. The latter requires all three signals.
- The direction tables use raw polarity at positive requested displacement. The common tables require common support across the compared builds. For programmed displacement of at least 0.1 cent, they separate a response below −0.1 cent, within ±0.1 cent, and above +0.1 cent. Thus an unchanged pitch and movement in the wrong direction have different outcomes. The threshold applies only to analysis. All original response metrics remain available. The common tables count changes in absolute response error larger than 0.1 cent against dev12.
- The principal time windows cover 0–100 and 100–240 ms from the start of the final adjustment. The direction tables also cover 240–300 ms where samples remain. The release check uses all common dev10 through dev13 positions in addition to the per-build tables. It excludes the final 16 ms before the source ends from response scores. Separate same-target release checks still include this period.
- The mirrored panel negates each of the historical shifts on 96 recordings. The window and strict tolerance are unchanged. A case is unresolved if it had a run of three above 1 cent after arrival and lacks a strict terminal triple. The shelf panel changes the relative level of partials without changing the imposed pitch trajectory.

The optional smoke.py takes the app root, core.a, audio root and cached transfer root as positional arguments. It replays the affected chromatic harmonica sequence and the two horn directions. Set PYTHONPATH as in replay.sh. The smoke result alone cannot demonstrate generalization.


## Full opposite-sign decomposition

The cross tables under mirror compare the primary response with the reflected response on the same nominal source time, using linear interpolation and no bridging of missing detections. The unshifted control shares an amplitude minimum for a through turn. Both signs must have valid support within 50 cents of recorded drift plus the programmed shift. Bias also requires the corresponding control. Every comparison uses the same valid positions across versions, and exposes coverage per version.

The early and turn windows cover the first 100 ms and 100–240 ms from the start of the last segment. Subtract the displacement at the last sample before that segment from both requested and observed displacement. A reversal can start on the opposite side of the original note. The settled and tail windows measure total displacement 100–600 and 450–600 ms after the final stop, respectively. The bias column always uses the mean of the two residuals minus the unshifted reading at the same source time. This measure can reflect vibrato phase, time warping and nonlinear tracking response. Neither the recorded guide nor bias establishes ground-truth absolute tuning.

The priority and all_loss subsets are fixed by dev12. They contain 19 and 78 trials respectively, including repeated modes. The common direction threshold and ordered levels are identical to those used for the multi-turn common tables. A correct sign by itself does not establish correct movement size or stable settling.


The neighbors tables expose the steps into and out of each changed multi-turn callback. Unrestricted columns include valid same-target readings before the final turn and after 240 ms. The net and variation columns give their signed sum and sum of absolute sizes. A lower single-step peak can coexist with unchanged net movement. A change affecting several adjacent frames can contribute to more than one neighborhood.
