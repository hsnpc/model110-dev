# MONO response and beating regression replay

Run from the extracted development root in a clean shell. Use the matching Android source packages and the expanded recording bank. The playback harness runs on a Linux host with GCC 14, GNU ar, Python 3.12, NumPy, SciPy and libsndfile. The repository supplies its audio adapter. The published checksums use the original compiler and numerical environment.

~~~bash
export APP6=/path/to/dev6/InstrumentTuner110_Android
export APP7=/path/to/dev7/InstrumentTuner110_Android
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=3
bash tests/v0.1.1-dev7/safety/replay.sh
diff -qr --exclude=README.md "$SCRATCH/report" validation/v0.1.1-dev7/safety
~~~

Use a new scratch directory on every replay. The first stage builds the exact release cores, renders every historical and expanded beat waveform on both, and compares the baseline against the archived native results. The second stage captures the dev7 trajectory and settling controls. It uses the previous report's keyed dev6 observations for comparisons. A native directory containing a prebuilt core.a can be supplied to an individual arm through NATIVE. Leave this variable unset for the paired shell script.

## How to interpret the files

* The historical generators and scoring definitions are preserved. The scripts under earlier version folders have positional column names such as dev2 or dev5. The comparison maps those positions to the actual input builds. The native SHA-256 files identify the two cores. Input identities, callback counts and note or strobe data are cross-checked when recorded by the driver.
* The three-way reversal comparison joins the dev5 and dev6 rows from the dev6 report with fresh dev7 trials on the identical input, path, alignment, sign and mode. Both older columns use the existing unaltered guide. Common response times and losses use only trials with observations on all three versions. The separate per-build columns include all trials with support in that build.
* The dual replay in changed.py regenerates every reversal stream with a changed output digest. It checks the exact input and both full native outputs, asserts equality of all captured non-pitch fields and writes each changed callback. The per-window analysis reuses identical hashes elsewhere. The historical early count must equal the sum of the first two windows. The additional spectrum guide can shift conclusions on moving or weak source tones.
* For deterministic pitch and beat controls the production probes reuse the original oscillators. The cancellation replay preserves the 48 deterministic parameter variations and checks every PCM and baseline output digest against the dev6 report. The historical release panel retains the same 384 second movements inside the larger 992-trial schedule. Late and early errors on the response controls refer to their own scheduled windows.
* Panels share sources, settings and sometimes entire waveforms. They should be read separately. More and less are directions of numerical change, independent of whether a larger value is desirable. Missing support is counted separately. Ages and timing are measured from PCM sample clocks. The report does not include hardware, UI or audio pipeline latency.

## Follow-up on moving notes

The nearby.py diagnostic was added after inspecting every changed reversal. It shifts the two recordings with changes before the stop by ninths of a callback. Both directions and three microphone settings use the same direct waveform as the original driver. The control guide follows a fresh untreated dev6 replay at the same alignment. The spectrum guide follows the independent pitch estimate through the same sample warp. The historical flag identifies trajectories that were already in the original reversal schedule. Only rows marked 0 add new measurements. Keep this targeted check separate from the three-way aggregates.

## Isolating the two safeguards

The ablation.py script restores the preliminary plateau rule in a temporary translation unit, checks both source and native archive hashes, and compares all six initially changed reversal streams against dev6 and the guarded dev7. The selection.csv file pins those input and output hashes. The separate cancel_check.py procedure disables only the second-to-third partial ratio check for the 147 cancellation trials. These temporary objects are created outside the app. No modified source or binary is distributed.

Short-turn callbacks are paired against the archived fixed trajectory and its complete sequence of published pitch differences. Unchanged dev4 to dev5 channels require no patches. To double-check the reconstruction, run the short arm against the dev6 core before compare.py. It asserts equality of all available fields when those fresh frames exist.
