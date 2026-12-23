# Replaying 0.1.1-dev7

[Changes](../../docs/v0.1.1-dev7/DEVELOPMENT.md) · [Results](../../validation/v0.1.1-dev7/README.md) · [Offline explorer](../../validation/v0.1.1-dev7/index.html)

## Inputs and environment

Use the original dev5, dev6 and dev7 Android source projects, extracted in separate folders. Use a clean Linux working directory outside those projects and outside this Dev tree. Source inventories include local.properties. Verify the inventory before editing local settings. Allow tens of gigabytes of temporary disk space for the expanded bank and replays.

The native checks use Bash, GNU core utilities, ar, GCC 14.2 in C++17 mode, Python 3.12, NumPy, SciPy, libsndfile with SoundFile or the bundled adapter, Node and FFmpeg with Rubber Band. Several historical comparisons assert exact SHA-256 hashes of binaries and numeric streams. Different compilers or resamplers can change them. Keep assertions enabled.

The recording input is the expanded InstrumentTuner110_RealAudio tree with its original catalog.csv. The three private PCM extracts are a separate optional input. Neither ZIP contains waveforms. Existing reports and the local HTML viewer do not need any external inputs.

## Command sequence

From the root of this Dev archive, set absolute paths. The full script accepts one or more stages. With no names it runs all stages including the field recordings. Keep the same SCRATCH for all steps of a comparison.

~~~bash
export APP5=/absolute/dev5/InstrumentTuner110_Android
export APP6=/absolute/dev6/InstrumentTuner110_Android
export APP7=/absolute/dev7/InstrumentTuner110_Android
export AUDIO=/absolute/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=3
t=tests/v0.1.1-dev7
bash "$t/replay.sh" build
bash "$t/replay.sh" baseline primary response viewer
bash "$t/replay.sh" controls offgrid
bash "$t/replay.sh" transfer bank safety
export FIELD_PCM=/absolute/verified-pcm
# If starting with the original movies, first decode and verify them.
# python3 tests/release17/field/decode.py "$RECORDINGS" "$FIELD_PCM"
bash "$t/replay.sh" field
bash "$t/replay.sh" sanitize
bash "$t/replay.sh" host timing
~~~

Run host and timing on an idle machine. The legacy treble suite includes a wall-clock cost check. Timing results are specific to the host. A separate Android Studio installation and matching SDK, NDK and Gradle distribution are needed for an Android build. The installed SDK path in the AppOnly ZIP is the original Windows path.

## How the stages fit together

- **build** validates the label, languages, source inventory and all three native builds. **baseline** replays the dev6 long panel and checks the diagnostic observer against public stream hashes. **primary** replays the final build on the same clock and follows changed paths through their available tails.
- **response** reconstructs dev5 using archived identical streams and reruns changed inputs with the original core. It measures early errors at common times, shifts the two reversal clocks and varies primary timing and polarity. **viewer** exports and checks a self-contained HTML file.
- **controls** runs the paired bass, swell, synthetic, unequal-pair, sweep and trajectory checks. **offgrid** verifies 2,688 archived input identities before comparing output digests. **field** requires the 2594, 2607 and 2608 extracts and compares callback hashes.
- [Transfer](transfer/README.md), [bank](bank/README.md) and [safety](safety/README.md) have their own staged commands and output layouts. The top-level runner leaves their working files in SCRATCH. The transfer stage consumes the original dev6 panel. The other two use fresh native build directories and checked historical records.
- **sanitize** runs AddressSanitizer and UndefinedBehaviorSanitizer. **host** checks trace-enabled versus production transitions, range, POLY isolation, guide tone and historical suites. **timing** runs the sidecar check and alternating CPU measurements.

Most summaries appear under SCRATCH/report. See SCRATCH/safety/report and SCRATCH/bank for the other reports. The shipped reports omit intermediates and temporary paths. Compression timestamps and timing results vary between runs.

## Optional diagnosis before the candidate

The [prestudy](prestudy/replay.sh) reproduces the original dev6 experiment. Copy the contents of the prestudy directory to a new folder with the siblings dev5/InstrumentTuner110_Android, dev6/InstrumentTuner110_Android, InstrumentTuner110_Dev and InstrumentTuner110_RealAudio. In that folder run bash replay.sh. The exploratory programs use relative paths and write under spot7 and diagnostics. Their temporary experimental core variants are excluded from both deliverables.

## Check the published results without the recordings

From the Dev archive root the commands below verify the current files against their manifest, compare the recorded outcomes against the underlying trial tables and optionally validate every AppOnly member. Omit the ZIP argument to check the report alone.

~~~bash
sha256sum --quiet -c validation/v0.1.1-dev7/checksums.sha256
python3 tests/v0.1.1-dev7/verify_report.py /absolute/InstrumentTuner110_Android_v0.1.1-dev7_AppOnly.zip
~~~

The primary stage also writes a row per previous departure and a sensitivity sweep using the original dev6 arrivals. This diagnostic varies the number of consecutive misses and the threshold while keeping each timing anchor fixed.
