# Replaying Instrument Tuner 110 · 0.1.1-dev4

[Validation report](../../validation/v0.1.1-dev4/README.md) · [Engineering record](../../docs/v0.1.1-dev4/DEVELOPMENT.md) · [Offline reader](../../validation/v0.1.1-dev4/index.html)

Use a Linux host with Bash, g++, GNU ar, Python 3.12, NumPy, SciPy, SoundFile or the bundled libsndfile adapter, and Node.js. The recorded conversion jobs also require FFmpeg and the companion dependencies documented in [bank](bank/README.md). Keep assertions enabled. The archived hashes use GCC 14.2 on Debian and NumPy 2.3.5. Binary or floating-point stream hashes may differ on a different toolchain. Investigate such differences before comparing scores.

## Core and synthetic tests

Run in the extracted Dev directory. Use an external scratch directory. Keep the two Android trees in separate locations. The prior app is available in the earlier AppOnly package.

~~~bash
export FINAL_APP="$(realpath ../InstrumentTuner110_Android)"
export BASE_APP=/absolute/path/to/dev3/InstrumentTuner110_Android
export SCRATCH="$(mktemp -d)" JOBS=2
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export BASE_CORE="$SCRATCH/prior/native/core.a" FINAL_CORE="$SCRATCH/native/core.a"
T=tests/v0.1.1-dev4
V=validation/v0.1.1-dev4
sha256sum -c "$V/checksums.sha256" --quiet
bash "$T/replay.sh" build host sweep
bash "$T/replay.sh" prior additional bass timing
~~~

The build, host and sweep stages use the dev4 app and previously archived observations. The other stages need both engines. The slow comparison emits dev1, dev2 and dev4. The published slow tables also contain the unchanged dev3 rows from the previous report. The 729-case replay reads the original trajectories and dev3 outputs and verifies each freshly generated input. The first-100ms and equal-time reports include the entire first 600 ms. An additional 204 trials insert a second adjustment, a new note or silence at frozen post-stop times from the discarded five-hop build. Both new stress panels run on each core. The label blind denotes a separate random seed bank, with no tuning against the results.

## Recordings and field checks

Use the separate RealAudio expanded bank and the same private recordings as in dev3. See the [earlier field procedure](../v0.1.1-dev3/motion/README.md) for preparation of 1000032594, 1000032607 and 1000032608. Input hashes are listed in [inputs.sha256](../../validation/v0.1.1-dev4/build/inputs.sha256). These assets are not distributed in either ZIP.

~~~bash
export AUDIO=/absolute/path/to/InstrumentTuner110_RealAudio
export FIELD_PCM=/absolute/path/to/decoded_private_pcm
bash "$T/replay.sh" guards observe motion
SCRATCH="$SCRATCH/recorded" bash "$T/holdout/replay.sh"
BASE_TRACES="$SCRATCH/recorded/old/dev3/traces.npz" bash "$T/replay.sh" rings
APP="$FINAL_APP" SCRATCH="$SCRATCH/bank" bash "$T/bank/run.sh"
~~~

The optional eight-recording plateau probe and the prototype checks have a separate command in the [recorded replay guide](holdout/README.md). The separate [recorded panel](holdout/README.md), [long-motion audit](settle/README.md) and [bank](bank/README.md) guides document their input selection and auxiliary checks. The main script writes to verified/ in the scratch directory. It leaves the actual native traces alongside the comparison. The checks are CPU intensive. Independent stages can run in separate work directories when their declared inputs have already been built.

## How paired comparisons work

- The dev3 host artifacts from the prior experiment serve as the first capture. The replay procedure recreates those artifacts before comparison. The archived manifest, trial table and control columns are checked again where applicable. The older runners internally call the app under test dev2, and some retain a dev1 column. Use the paired dev3/dev4 exports for this revision.
- The original 738 short trials had a dry reference that could change with the candidate. The fixed comparison replaces that column in a separate copy of the original frame table. It verifies the same voicing, paired mask, sample time and source data. The script recalculates the response, occupancy and delay on the frozen reference. The original dry changes and their effect on the score are exported separately.
- The 2,640 beat traces reproduce dev3, which itself matched the prior reconstruction. The ring integration uses the archived dev1 samples plus the verified changes, then checks every field against the new trace. An additional player independently repeats the oscillator and previously affected recordings through the original gain path. The viewer uses a separate offline plot with no microphone access.
- The 270 earlier off-grid movements include the original extended-release checks. Dry and moving stream digests are compared directly with the archived dev3 outputs. Additional instrumented observations replace a single object in a temporary archive. The final observer checks its complete raw output against the production digest before emitting a decision. The observer never enters the app.
- The dev3 boundary table freezes the previous output differences relative to dev2. A change at a fixed boundary can displace the jump into another pair. The union includes all adjacent pairs touched by either version relative to dev2. The complete sweep independently counts the remaining steps as well.
- The [screening variants](../../validation/v0.1.1-dev4/pilots/README.md) are development evidence. Reconstruct any variant in a disposable copy of the dev4 sources by applying its diff at app/src/main/cpp with patch -p1. Build it in another directory. All variants use the same version label. Rely on engine hashes.
