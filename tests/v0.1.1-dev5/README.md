# Replaying the 0.1.1-dev5 comparison

[Report](../../validation/v0.1.1-dev5/README.md) · [Engineering notes](../../docs/v0.1.1-dev5/DEVELOPMENT.md) · [Offline viewer](../../validation/v0.1.1-dev5/index.html)

Use a clean directory on Linux. The reference run used GCC 14.2, C++17, GNU ar, Python 3.12.16, NumPy 2.3.5, SciPy 1.17 and Node 24.24. Use the supplied adapter or SoundFile with libsndfile for audio. The full bank also needs FFmpeg with Rubber Band. Keep Python assertions enabled. Use a dedicated scratch directory for each of the four groups below and leave the shipped results untouched. Allow several GB of temporary space. Run the wall-time check with no other workers. A different compiler, math library or Python environment can change exact digests.

## App, generated tones, recorded holdouts

Extract the final Android project and the matching previous Android project in separate parents. Run from the current Dev directory. All arguments are absolute paths. The default groups in [replay.sh](replay.sh) use no recordings.

~~~bash
export APP4=/absolute/dev4/InstrumentTuner110_Android
export APP5=/absolute/dev5/InstrumentTuner110_Android
export SCRATCH="$(mktemp -d)"
export JOBS=2
t=tests/v0.1.1-dev5
bash "$t/replay.sh" build baseline
bash "$t/replay.sh" curves
bash "$t/replay.sh" host
bash "$t/replay.sh" sanitize
bash "$t/replay.sh" sidecar timing
~~~

For the live-recording holdouts add the external bank. The historical controls and old assessment clocks come from this Dev package. The temporary captures stay in SCRATCH. Fresh measurements appear in SCRATCH/export.

~~~bash
export AUDIO=/absolute/path/to/InstrumentTuner110_RealAudio
bash "$t/replay.sh" hold4 hold5
~~~

- The baseline step rebuilds the dev4 eight-hop boundary panel. Its 992 rows must be identical to the frozen table. The confirmation, large sweep and previous stress inputs reuse the archived dev4 controls. The current schedule adds long carriers, a second adjustment, muting and pitch switches. The observer replays the same PCM and checks its public stream digest against the normal binary. The generated controls are exact trajectories. Recordings need independent reference checks.
- The previous generator and scoring rules remain available in [dev4](../v0.1.1-dev4/holdout/README.md). The [new roster](holdout/new.py) adds the previous plans to the used-source pool, changes the deterministic draw and preserves the old shape and timing rules. The generator hash in builds.csv identifies the imported source. The current wrapper, plan and PCM digests identify the new draw. Compare the two plans and the actual PCM hashes when reproducing a trial.
- The plateau generator uses three unmodified historical slots. [The label script](holdout/label.py) renames them to dev4, expiry and dev5 in the exported tables after scoring. The three sets of four rows in callbacks.npz retain this order. The expiry build contains the new post-limit path alone. The helper checks all 48 dev4 streams against the earlier manifest.
- Host runs write their daily trials and raw suite logs under SCRATCH/host. The original single-core budget is included in the suite and is also runnable by itself. Record an overloaded run separately if it misses the wall-clock limit.

## Recorded motion, beat guards and broad bank

1. Follow [the long recorded panel](real/README.md), including the reflected movement check. Use CORE4 from SCRATCH/base/core.a and CORE5 from SCRATCH/native/core.a. Point REAL_WORK to the long panel work folder with dev4, dev5 and results subfolders. Run the viewer step after the generated and recorded panels.
2. Follow [the safety checks](safety/README.md) for beating, short and long tuning movements, troughs, follow-up turns, strobe speeds, prerecorded field streams and reset checks. FIELD_PCM is required only for the three private field captures. The historical controls in the scripts are explicitly versioned.
3. Follow [the instrument bank](bank/README.md) for primary starts, alternate reference settings, range edges, tail overlap, false harmonics and acoustic controls. The records cover all eight families. Input waveforms and private recordings are external.

~~~bash
export REAL_WORK=/absolute/path/to/long-panel
bash tests/v0.1.1-dev5/replay.sh viewer
~~~

## Reconstruct the provisional engine

The [inverse patch](pilot.diff) goes from the shipped implementation back to the first combined candidate. Apply it only to a fresh temporary copy. Its measurements are diagnostics for a rejected build. The A, B and AD stage extractor in [real](real/README.md) works on either copy.

~~~bash
PILOT="$(mktemp -d)"
cp -a "$APP5" "$PILOT/src"
patch --directory="$PILOT/src" -p1 < tests/v0.1.1-dev5/pilot.diff
python3 tests/range/native.py --app-root "$PILOT/src" --out "$PILOT/native"
echo "12f67fe1dfb79d13d6c321b5fedcd2c0581d243ec518eb5ff0c772a9c8e642c4  $PILOT/native/core.a" | sha256sum -c -
~~~

## Verify the supplied records

~~~bash
sha256sum --check --quiet validation/v0.1.1-dev5/checksums.sha256
~~~

The two previous index pages are preserved in [the dev4 inventory](../../docs/inventories/v0.1.1-dev4/). Earlier digests refer to their corresponding pages at the time of release. The entire source and test package are separate from either audio collection.
