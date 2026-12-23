# Replaying Instrument Tuner 110 v0.1.1-dev8

[Engineering record](../../docs/v0.1.1-dev8/DEVELOPMENT.md) · [Results](../../validation/v0.1.1-dev8/README.md) · [Offline explorer](../../validation/v0.1.1-dev8/index.html)

## Verify the archive

Run from the extracted Dev root. These checks require no audio. Omit the final ZIP argument to check only the report.

~~~bash
sha256sum --quiet -c validation/v0.1.1-dev8/checksums.sha256
python3 tests/v0.1.1-dev8/verify_report.py /absolute/InstrumentTuner110_Android_v0.1.1-dev8_AppOnly.zip
~~~

## Run the portable suite

Use the original Android source packages extracted side by side. The inventory includes the Windows local.properties file. Verify it before adjusting the path for another machine. The native harness compiles the portable production sources on Linux. The original host used GCC 14.2 in C++17 mode, ar, Bash, GNU utilities, Python 3.12, NumPy, SciPy, SoundFile or its bundled adapter, libsndfile, FFmpeg with Rubber Band and Node. Keep assertions enabled. Exact binary and floating-point reference checks depend on a matching compiler, math libraries and resamplers. Allow tens of gigabytes for the audio and scratch files.

Use an expanded RealAudio bank. Check catalog.csv and sources.csv against the [input digests](../../validation/v0.1.1-dev8/build/audio.sha256). Keep the clips directory beside them. The private field phase separately requires the three verified 48 kHz float32 recordings listed in the [PCM manifest](../../validation/v0.1.1-dev8/build/field.sha256). Neither archive embeds recordings.

~~~bash
export APP5=/absolute/dev5/InstrumentTuner110_Android
export APP6=/absolute/dev6/InstrumentTuner110_Android
export APP7=/absolute/dev7/InstrumentTuner110_Android
export APP8=/absolute/dev8/InstrumentTuner110_Android
export AUDIO=/absolute/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=3
t=tests/v0.1.1-dev8
bash "$t/replay.sh" build baseline
bash "$t/replay.sh" primary
bash "$t/replay.sh" controls offgrid transfer bank safety
bash "$t/replay.sh" response viewer
bash "$t/replay.sh" sanitize host timing

# Optional private inputs
export FIELD_PCM=/absolute/verified-pcm
# python3 tests/release17/field/decode.py "$RECORDINGS" "$FIELD_PCM"
bash "$t/replay.sh" field
~~~

Keep one clean scratch directory for the entire comparison. Running the script with no stages includes the field phase. The response examples check the focus and crest manifests, so run transfer and safety first. The historical host suite reports unavailable optional fixtures separately. Use an otherwise idle machine for timing. The script writes new numeric outputs under SCRATCH/report and leaves the published validation tree untouched.

## Measurement sequence

- Build checks the app inventory, public label and closed-test history. Four native identities are checked. Dev5 is used only in the offset replay. Dev6 anchors the response recovery checks. Dev7 supplies the candidate comparison.
- Baseline records the primary panel and verifies the frozen dev7 manifest. The temporary observer records internal evidence on all affected paths and their paired dry controls. The published run reused the verified historical native traces and independently remeasured every observer path.
- Primary checks output hashes, arrival, departure, strict holds, final agreement and sensitivity. The endpoint sweep varies the last scoring time. The acoustic analysis fits independent sinusoids on the actual changed recordings. Reset tests interrupt the active path. The tail check uses available source samples. Continuations beyond the real signal are explicitly modeled.
- Controls and offgrid check the expanded pitch range and include independent stationary mixtures. [Transfer](transfer/README.md) covers alternate recordings and schedules. [Bank](bank/README.md) covers the full instrument catalog. [Safety](safety/README.md) covers beats, reversals and negative controls. The safety step also recreates the earlier plateau condition in scratch for the 27-start harmonica example. It then runs [another 14 harmonica recordings](reeds.py) in both directions at three offsets per setting. The published transfer, safety and response totals refer to the final source. The supplied stage names support fresh builds even where the published comparison reused immutable earlier outputs.
- Response checks the original clocks and displaced starts and recaptures the examples. The viewer uses only embedded numeric data. The Node check exercises filters, SVG generation, chart widths and readout controls.

An input hash proves which recording and timing were used. A matching output digest proves equal native results for those inputs only. The reports retain paired cases and denominators wherever a changed score needs interpretation.
