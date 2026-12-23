# Replaying the 0.1.1-dev6 comparison

[Development notes](../../docs/v0.1.1-dev6/DEVELOPMENT.md) · [Measured results](../../validation/v0.1.1-dev6/README.md) · [Offline explorer](../../validation/v0.1.1-dev6/index.html)

## Environment

Use a Linux host with Bash, GNU core utilities, ar, a C++17 compiler, Python, NumPy, SciPy, SoundFile with libsndfile or the included adapter, Node and FFmpeg with Rubber Band. The comparison used GCC 14.2, Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and Node 24.24.0. The baseline checks include exact binary and floating-point hashes. A different toolchain may require a new reference run. Keep assertions enabled. Allow several GB of fresh temporary space. Use a new work directory for each new build.

Extract the two Android projects in separate directories. Use the original project contents, including the local machine configuration in the source inventory, for the exact inventory check. Run the following commands from this Dev root. All inputs should be absolute paths.

~~~bash
export APP5=/absolute/dev5/InstrumentTuner110_Android
export APP6=/absolute/dev6/InstrumentTuner110_Android
export SCRATCH="$(mktemp -d)"
export JOBS=3
t=tests/v0.1.1-dev6
bash "$t/replay.sh" build
bash "$t/replay.sh" curves
bash "$t/replay.sh" host sanitize
bash "$t/replay.sh" sidecar timing
~~~

The first command checks the version, changed paths, app JavaScript and both languages. It builds the two portable engines and their drivers. The generated curves can run without recordings. Run the last command on an idle machine. The timing figures measure a single host thread. They do not measure the Android microphone, power consumption or the display.

## Recording inputs

The full run needs the expanded RealAudio directory, its catalog, and three previously decoded field recordings. The WAV files, videos, raw PCM and native build products stay outside both ZIPs. The earlier [motion guide](../v0.1.1-dev2/motion/README.md) describes the field inputs. To recreate those inputs from the original videos, set RECORDINGS to their directory and run the decoder once.

~~~bash
export AUDIO=/absolute/InstrumentTuner110_RealAudio
export FIELD_PCM=/absolute/verified-field-pcm
python3 tests/release17/field/decode.py "$RECORDINGS" "$FIELD_PCM"
~~~

Skip the decode command when verified PCM is already available. In the same shell with the built cores, run the remaining stages in order.

~~~bash
bash "$t/replay.sh" baseline bank5
bash "$t/replay.sh" candidate bank6
bash "$t/replay.sh" safety viewer
~~~

The [runner](replay.sh) also accepts no stage arguments for a complete run in a new scratch directory. It writes comparison tables and the viewer under `$SCRATCH/report`. The run uses archived controls and earlier scripts in this Dev tree. Do not move an individual test folder out of the tree. Any preparation stage that creates symbolic links needs an unused destination.

## What to inspect

- `baseline` captures the original dev5 playback, validates the long score and logs the internal state around departures. It verifies 13 identities across the motion, field and safety tests. `bank5` replays the main instrument bank and auxiliary controls. The comparator checks all nine main and sixteen auxiliary table digests against the prior release.
- `candidate` replays the same inputs. [audit.py](audit.py) retains all three pitch references and an extra comparison on the original arrival clock. [reflection.py](reflection.py) reverses the imposed turns. [extension.py](extension.py) plays the remaining original samples. [continuation.py](continuation.py) models the short trumpet ending. Its generated samples are kept in scratch.
- `bank6` checks each recording, setting and start against the matched dev5 output. [bank/assess.py](bank/assess.py) independently repeats changed streams and records local partial evidence. [bank/returns.py](bank/returns.py) rechecks the old correction exits. [bank/instruments.py](bank/instruments.py) aggregates the paired note and acquisition decisions.
- `curves` uses archived clocks for the fixed confirmation, sweep, slow modulation, stress and expiry panels. The paired small-turn and long-note panels use both compiled cores. [curves/cancellation.py](curves/cancellation.py) replays the mixed-tone case and 48 controlled variations, including a build with only the new partial balance check removed. [curves/focus.py](curves/focus.py) repeats the changed stress examples with individual rules disabled. `safety` joins all paired controls, including the private field traces. [branches.py](branches.py) builds temporary host variants and disables one rule at a time on the 68 changed original beat and tuning streams.
- [holdout.py](holdout.py) draws two groups of 32 recordings while excluding the recent holdouts. Review the original file hashes and the prior-use flag in each plan. Original hashes can recur in older collections. The paired field and holdout measurements are separate from the 107-case development set.
- `viewer` embeds the display data into one HTML page. Open that file locally. The Node harness checks the generated SVG and filters without a network request. The complete release includes extra documentation, a record of the discarded builds, checksums and original host logs. The replay only regenerates measurements for the two supplied builds.

Verify the new release files from the extracted Dev root with `sha256sum -c validation/v0.1.1-dev6/checksums.sha256`. Old data remains under its original version. Some earlier drivers use historical slot names internally. Read the paired dev5 and dev6 columns in the new report.
