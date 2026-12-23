# Replaying Instrument Tuner 110 v0.1.1-dev9

[Engineering decisions](../../docs/v0.1.1-dev9/DEVELOPMENT.md) · [Paired results](../../validation/v0.1.1-dev9/README.md) · [Explorer](../../validation/v0.1.1-dev9/index.html)

## Check an extracted archive without audio

From the root of the development kit, run the following commands using a shell with GNU utilities, Python 3.12 and Node. The integrity checker accepts the original source ZIP as an optional argument. It does not require Android Studio.

~~~bash
sha256sum --quiet -c validation/v0.1.1-dev9/checksums.sha256
python3 tests/v0.1.1-dev9/verify_report.py /absolute/InstrumentTuner110_Android_v0.1.1-dev9_AppOnly.zip
~~~

## Run the audio comparison

Use separate, unmodified Android trees, the expanded RealAudio bank and a new temporary directory. The host suite uses GCC 14.2 in C++17 mode, GNU ar, Bash, Python 3.12, NumPy 2.3.5, SciPy, SoundFile or the bundled libsndfile adapter, FFmpeg with Rubber Band, Node and GNU command-line tools. Keep Python assertions enabled. Exact binary and stream hashes depend on the compiler, math libraries and audio tools. The public Android project contains the previous Windows SDK path. Verify the source inventory before adjusting that path for a different machine.

~~~bash
export APP6=/absolute/dev6/InstrumentTuner110_Android
export APP7=/absolute/dev7/InstrumentTuner110_Android
export APP8=/absolute/dev8/InstrumentTuner110_Android
export APP9=/absolute/dev9/InstrumentTuner110_Android
export AUDIO=/absolute/InstrumentTuner110_RealAudio
export FIELD_PCM=/absolute/field-float32
export SCRATCH="$(mktemp -d)"
export JOBS=3
run=tests/v0.1.1-dev9/replay.sh
bash "$run" build baseline
bash "$run" primary response controls offgrid field
bash "$run" bank transfer safety state viewer
bash "$run" sanitize host timing
~~~

Allow tens of gigabytes of working space. All generated traces go under SCRATCH. Each command uses results from the earlier stages. With no stage argument the driver runs the entire sequence. If the private recordings are unavailable omit only the field stage. The [bank digests](../../validation/v0.1.1-dev9/build/audio.sha256) and [field digests](../../validation/v0.1.1-dev9/build/field.sha256) identify these separate inputs. The source ZIP and developer ZIP both omit recordings. Run elapsed-time benchmarks after other CPU-heavy jobs finish.

## Stage guide

- Build verifies the Android project and the source bank, creates portable archives and checks the reference versions. Dev6 anchors historical ocarina results. Dev7 supplies the harmonica control and the three-way response check. Dev8 is the primary comparison.
- Baseline checks all dev8 native digests. The public run reused the verified dev8 long captures, replayed every affected path and associated control for strobe observations, and independently replayed all affected turns for the pre-correction survey. A clean run recaptures the historical panel. Observer sources are compiled from temporary copies.
- Primary preserves the original timing and tolerance definitions, including recorded controls from the v0.0.17 panel. The endpoint, consecutive-reading, independent acoustic and supported-timing tables use the same results. The remaining-case table marks guide disagreements and retains every counted departure.
- Response compares the recorded trajectories, 378 low-register starts, and both legs of three C6 harmonica clips. The other-reeds screen deliberately overlaps the direct C6 panel.
- Controls compares the fading bass, companion mixtures, shapes, synthetic turns and separate weak-root experiments. The low-note stimuli randomize register, level, pitch and partial stretch using fixed seeds. Offgrid tests 192 recordings with nonstandard tuning references. Field verifies three native recordings on different start positions.
- [Bank](bank/README.md) checks detections, phase, dropouts and isolated excursions. [Transfer](transfer/README.md) adds direction and pause probes to independent schedules. [Safety](safety/README.md) compares beat troughs, subsequent turns, stationary companions, timing sensitivity and harmonic perturbations. Full replay is the default. Where the recorded run used equivalent cached inputs or distributed CPU work, the individual reports describe the identity checks.
- State cuts an input just before, at and after an edited output, resets the tuner and replays the full input. It also changes the block sizes. All published fields must equal a fresh uninterrupted run. Viewer exports a self-contained comparison and checks the embedded controls and chart renderer in Node.
- Sanitize uses ASan and UBSan with leak detection disabled. Host builds the debug observer, checks native transitions and runs the older MONO and Gemini suites. Timing measures sidecar load and compares alternating warm builds. Device microphone routing and Android thermals require a separate phone run.

## Interpreting results

One host callback is approximately 23.8 ms on these replays. Count a late first crossing separately from a delayed return. A strict departure can be a small error with a correct note label. The same musical recording can recur across tests at different positions and in several profiles. Never sum panel counts into a single success rate. The frozen, local, dry and spectral estimates have different error sources. Preserve each estimate, including the unsupported cases, when evaluating another change.
