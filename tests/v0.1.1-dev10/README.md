# Replaying Instrument Tuner 110 0.1.1-dev10

[Plan](../../docs/v0.1.1-dev10/PLAN.md) · [Decisions](../../docs/v0.1.1-dev10/DEVELOPMENT.md) · [Validation](../../validation/v0.1.1-dev10/README.md) · [Offline viewer](../../validation/v0.1.1-dev10/index.html)

## Verify the delivery without audio

From the extracted development kit root, use Python 3.12, Node and GNU utilities. Keep Python assertions enabled. Pass the original AppOnly ZIP to check the 95 source files, or omit it to check only the report. The offline HTML already contains the comparison data.

~~~bash
sha256sum --quiet -c validation/v0.1.1-dev10/checksums.sha256
python3 tests/v0.1.1-dev10/verify_report.py /absolute/InstrumentTuner110_Android_v0.1.1-dev10_AppOnly.zip
~~~

## Reproduce the native comparisons

Use a fresh external scratch directory, the expanded RealAudio bank and separately extracted source projects. Keep the original source inventory through the build stage. All outputs go to scratch. The recorded run used Linux x86-64, Bash, GCC 14.2, GNU ar, Python 3.12, NumPy 2.3.5, SciPy, libsndfile, the legacy SoundFile adapter, Node, FFmpeg and Rubber Band. A different compiler or math library may change exact stream hashes.

~~~bash
export APP6=/absolute/dev6/InstrumentTuner110_Android
export APP7=/absolute/dev7/InstrumentTuner110_Android
export APP8=/absolute/dev8/InstrumentTuner110_Android
export APP9=/absolute/dev9/InstrumentTuner110_Android
export APP10=/absolute/dev10/InstrumentTuner110_Android
export AUDIO=/absolute/InstrumentTuner110_RealAudio
export SCRATCH=/absolute/empty-run
export JOBS=4
runner=tests/v0.1.1-dev10/replay.sh
bash "$runner" build baseline primary response state viewer
bash "$runner" controls offgrid bank transfer safety
bash "$runner" sanitize host timing
~~~

The private replay needs the three original mono 48 kHz float32 files named by [field.sha256](../../validation/v0.1.1-dev10/build/field.sha256). Skip this stage when the files are unavailable. Invoking the runner without stage names includes the private replay. The earlier optional legacy fixtures are a separate set and remain disabled in the original harness.

~~~bash
export FIELD_PCM=/absolute/private-pcm
bash "$runner" field
~~~

Run host and timing on an otherwise idle machine. Do not run several copies of the same stage in one scratch directory. The archive contains the recorded outputs, so replay is unnecessary for inspecting individual cases. Historical version numbers in the shared drivers and scratch filenames are retained. Use the build manifests to identify each engine.

## Test stages

| Stage | Purpose |
|---|---|
| build | Hash the separate audio bank and source inventory, build each native library and verify the visible version and history. |
| baseline | Recover the original dev9 panel, check all input and callback hashes, and instrument temporary copies for the stage comparison. Save the dry control curves for the nine-offset study. |
| primary | Capture dev10, compare note identity and every strobe channel, score both builds, run the same observers and replay offsets. Evaluate source evidence separately from the fixed clock. |
| response | Recheck dev8, dev9 and dev10 over 1,440 movements. Compare the harmonica focus panel to dev7, test seven bass sources in both directions and run the post-hoc second-turn and exit tests. |
| state, viewer | Check reset and arbitrary audio block sizes for every edited stream. Assemble the offline stage comparison and exercise its navigation in Node. |
| controls, offgrid | Test weak roots, swells, mixtures, stationary pairs, synthetic trajectories, beating and detuned input. |
| [bank](bank/README.md) | Compare full-bank recognition, timing, range, decay, ocarina stability and auxiliary controls. |
| [transfer](transfer/README.md) | Replay earlier holdouts, pause lengths, mirrored turns, off-grid signed ramps and additional onset offsets. |
| [safety](safety/README.md) | Compare cancellations, changing pitch in interference, stationary beating, reversals, boundaries and continuity. |
| field | Rebuild the private capture driver and compare all 81 callback digests against the archived dev9 evidence. |
| sanitize, host, timing | Run compiler diagnostics, sanitizers, legacy suites, treble budget and matched thread CPU checks. |

## Reuse and independence

The published run verified and reused archived dev9 captures when complete stream hashes were available. New scenarios ran on both engines. Replaying the commands above regenerates the matched inputs. The main 96 recordings have already informed engine decisions, including both files responsible for the dev10 gain. The inherited development and reserved labels describe the original split. The new signed ramp panel uses 96 different upstream hashes. Multiple modes, starting offsets and transpositions are repeated measurements.

The [rejected candidate](../../validation/v0.1.1-dev10/initial/README.md) can be reconstructed with [initial.patch](experiments/initial.patch). Screening tables are separate from the final comparison. The normal replay does not package this variant.

## Follow-up diagnostics

- second.py replays five recordings selected from the first candidate's changes. Each mode includes a continued turn, reverse turn and smaller return at 260 and 380 ms, plus a no-turn control, mute and new note. A midpoint requires three consecutive valid readings. The short window covers the first 260 ms of the second event. The own-guide sensitivity analysis measures each engine against its own no-turn output.
- second_audio.py verifies the rendered PCM and fits the individual partials in 80, 120 and 160 ms windows at edited readings. A peak can belong to a second voice. No partial is designated as ground truth.
- paired_turns.py compares equal and opposite second turns at matched source times on both recovered recordings. It removes the imposed displacement, interpolates both residuals onto the first-turn source clock and takes half their difference. Missing or distant readings break support. Both builds must be supported. The 0–100 ms and 100–240 ms slices are disjoint. These data reuse several paths from second.py.
- handoff.py verifies the exact original prefix before continuing the source to 1.184 s for the accordion and 1.155 s for the harp. Each extension ends in silence, a short fade or a new tone a fourth above. All three routes include another half second of capture. The old target can remain selected for part of that interval.
