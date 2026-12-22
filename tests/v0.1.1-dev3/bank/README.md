# Natural bank and controls · 0.1.1-dev3

The host test takes the complete [dev1 key list](../../../validation/v0.1.1-dev1/bank/runs.csv.gz) and the [dev2 reference](../../../validation/v0.1.1-dev2/bank/README.md). It plays all 69,390 keys and 24,693 auxiliary cases on the candidate. An early check on known changes is available separately. It never selects which inputs the full test runs.

## Reproduce the comparison

Use a Linux host with Bash, GCC 14.2, GNU ar, Python 3.12, NumPy, SciPy, SoundFile, libsndfile and FFmpeg with Rubber Band. The archived native core and audio checks are exact and depend on the original toolchain. Keep Python assertions enabled. Allow about 7 GB in a fresh folder. Run from the Dev root with the original dev2 app, the candidate app and the expanded audio bank in separate directories.

```sh
export APP=/path/to/InstrumentTuner110_Android
export BASE_APP=/path/to/dev2/InstrumentTuner110_Android
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=6
bash tests/v0.1.1-dev3/bank/run.sh
```

The raw trial tables remain in `$SCRATCH/results`. The export in `$SCRATCH/compact` pairs dev2 with dev3. A and B in `paired-change.csv` designate dev2 and dev3. The host runner keeps the historical auxiliary filenames. This includes `tails/dev2-*.csv` and `v018.csv` inside the scratch results for the newly linked engine. The native core digest in `probes/run.json` identifies the candidate.

A stage list after `run.sh` runs only those stages. The default order is `prepare compile main controls range tails score levels compare`. Use the same app sources and working directory through the stages. The primary replay requires an empty output cache. It always runs the full input plan. The score stage can start during playback and waits for each completed batch. The levels stage uses the players from the tails stage. It requires the native score table to check 1,560 duplicate inputs at −42 dB.

### Reference verification

The dev2 kit stores compact differences. The baseline script recovers its complete comparison tables in scratch space. It applies the 65 archived stream hash changes and 11 guide changes to the previous tables. It checks the SHA-256 digest of every recovered table, including the unchanged labels, first locks, bass guides and late runs. All 16 auxiliary result tables matched dev1 byte for byte after decompression. Their archived digests are checked again before pairing. The historical dev2 development run inferred part of its primary output by the [recorded reduction](../../../validation/v0.1.1-dev2/bank/README.md). That reduction applies only to the reference.

Optional environment variables let an existing lab verify its original caches. Set `BASE_CORE` to a previously built dev2 core.a, `DEV1_CACHE` and `DEV2_CACHE` to the respective directories containing native archive digest subdirectories, and `DEV2_RESULTS` to the full prior results folder. These variables are independent. The prepare stage can read an existing `$SCRATCH/lab/pcm` directory or symlink. It verifies the 3,247 source excerpts and regenerates all 12,988 transformed buffers for comparison. The range and acoustic controls also validate their PCM if cached. No prior candidate stream is an input to the new player.

### Early diagnostic

After preparing the audio and compiling a trial build, run the following for a quick look at the dev2 changes. Use a separate destination per candidate.

```sh
python3 tests/v0.1.1-dev3/bank/preview.py \
    --app "$APP" --core "$SCRATCH/native/core.a" \
    --pcm "$SCRATCH/lab/pcm" --out "$SCRATCH/preview" --jobs 2
```

The preview tests 65 existing streams. It evaluates the 229 fixed positions in the dev2 change log. First and last use only the 55 multi-reading runs with a guide at both ends. These observations include repeated rates, gains and starts of the same recording. The full comparison reads those positions again from the complete replay.

## Interpreting the exported tables

- `bank-pairs.csv` compares the classification of every scored callback, grouped by panel and recording conditions. The primary lock occurs on the third consecutive correct reading. A stream can produce a new digest even if its labels and lock time stay identical. The separate change tables contain the affected keys. The older scorer's historical comparisons to 0.0.18 remain in the raw results.
- `rings.csv` covers every stream with a new plain digest. Independent players repeat the two builds, verify both plain digests and compare all four harmonic observations on every callback. The comparison includes order, detection, target, frequency, cents, confidence, amplitude and phase in exact integer or hexadecimal form. Any change outside the measured MONO frequency fails this check.
- `local.csv` lists every changed pitch, its target and the nearest equal-tempered note under A4 = 440 Hz. `local-summary.csv` separates source, mode and route effects. The historical guide uses 100 and 160 ms Hann spectra. The callback time and the center of the three-hop analysis interval answer different timing questions. These are acoustic estimates with a nominal pitch prior. A missing guide stays unscored.
- `peak-detail.csv` uses the shorter 36 and 60 ms spectral checks from dev2. Frequencies for higher partials are divided by their order. Each retained partial must agree across windows within 5 cents. The short summary additionally requires the fundamental and at least one other order within 5 cents.
- `frozen.csv` evaluates the old dev2 positions. All three errors are recalculated from the same stored guide frequency. `endpoints.csv` also finds each build's own contiguous changes relative to dev1. Both builds are scored on each set of positions. An isolated callback counts as both first and last in the all group. The paired group again requires two or more readings and both endpoint guides.
- `excursions.csv` measures the excess beyond the two unchanged neighboring values of a contiguous dev2 to dev3 change. Both neighbors must exist, all pitches must be voiced and the target must be constant. A genuine crest may legitimately exceed this interval. `steps.csv` covers all affected adjacent voiced pairs on one target, including steps into and out of each change. Over-five counts use this entire set. Opposing and step-error counts require two guides and a guide movement exceeding the stated tolerance. Neither test estimates physical latency.
- `control-differences.csv` lists every changed auxiliary cell using zero-based data row numbers. `control-changes.csv` covers classification sequences. `paired-hashes.csv` checks complete bank tables, with separate rows for late blanks and upper partials. All table digests for gzip files use decompressed data.
- `families.csv` includes all eight families, even if their pitch traces were unchanged. Label counts refer to changed streams. Tick counts refer to changed callback classifications. Gaps and upper runs are the native panel's supported late events. The guide columns cover only changed readings. A blank error means that no paired guide was available.
- `nearest-changes.csv` compares the nearest measured pitch labels independently of the target fields. End times, remaining audio and following voicing in `excursions.csv` distinguish bounded changes from runs that reach a recording boundary. No later behavior can be inferred for a truncated run.
- `boundary.csv` is a retrospective sensitivity check for changed callbacks within 80 ms of a clip edge. It excludes the fundamental and tests the divided second through fifth partials. The 12 and 16 ms window pair and the 16 and 18 ms pair require at least seven cycles per order in each window. A retained peak must exceed 2.5% of the maximum spectral amplitude and agree across windows within 5 cents. A provisional guide needs three estimates within 5 cents of their median. The separate per-order votes expose disagreement. Such short windows are sensitive to leakage and transient behavior. These rows do not fill missing guides in the original tests or establish what happened beyond the excerpt.
- `context.csv` shows the surrounding output and local trajectories. A changed run is identified by stream key and first affected sample. Position zero is the first change. Up to twelve earlier and twelve later callbacks are included. Neighbors can appear more than once when two runs are close. This context table has no role in aggregate counts.

### Fixed blend pilot

The pilot and final sweeps use separate output directories. To compare them, repeat the full command with the fixed blend sources and a second scratch folder. Apply the [fixed blend patch](../../../validation/v0.1.1-dev3/pilots/README.md) to a second copy of the app. The source inventory is [fixed-mix.sha256](../../../validation/v0.1.1-dev3/pilots/fixed-mix.sha256). Use the following after both runs finish.

```sh
python3 tests/v0.1.1-dev3/bank/pilot.py --pilot "$PILOT_SCRATCH/compact" \
    --final "$SCRATCH/compact" --dest "$SCRATCH/compact"
```

The comparison checks all primary and auxiliary table digests. The summary compares each trial build to dev2. The pitch ledger takes the union of the changed callbacks and compares the two builds to each other. It requires this set of differing streams to agree with the full trace hashes.
