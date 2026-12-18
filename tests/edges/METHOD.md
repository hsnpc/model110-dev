# Analysis-limit experiment for MODEL 110 v0.0.6

## Running the probes

Use the original v0.0.6 AppOnly sources. The script creates short-lived copies of the 26 host C++ sources, rewrites only those copies, runs the three builds and removes the temporary directories on exit. The original Android project stays unchanged. Linux, g++ 14.2, GNU ar and Python 3.12 were used. The synthetic probes use the Python standard library.

Run these commands from the folder containing this document, with these variables pointing to your own extracted directories.

~~~sh
APP=/path/to/InstrumentTuner110_Android
DEV=/path/to/InstrumentTuner110_Dev
AUDIO=/path/to/InstrumentTuner110_RealAudio
python3 edge.py --app-root "$APP" --out "$DEV/build/edges" --jobs 2 \
    --dev-kit "$DEV" --audio "$AUDIO"
~~~

The two optional arguments on the last line add 65 recorded excerpts from the **original** 657-clip suite. They require the original development kit's tests/real and validation/real folders, the original or expanded real-audio ZIP and its Python dependencies. Omit both arguments to run all the synthetic trials and timing probe alone.

## Experiments

- **stock** builds the v0.0.6 sources without changes.
- **wide** changes the native range from 16–4,800 Hz to 13.5–4,900 Hz. It also raises the sample-rate multiplier in the effective upper bound and configuration validation from 0.40 to 0.41. At 48 kHz the internal analysis runs at 12 kHz. The old multiplier would still cap the analysis at 4,800 Hz even after increasing the constant.
- **guarded** builds on wide. The MONO chromatic lower search bound becomes A4 × 2^(−57.85/12), clamped to 13.5–16 Hz. The automatic output permits at most 56 cents below C0, mirroring the release's 56 cents above C8. Targets are bounded to C0–C8. The output keeps actual measured hertz. The additional 29 cents of low-frequency search space at the lower references are an experimental allowance for coarse candidate estimates. This margin is a test parameter. The final output guard also applies after pitch smoothing. No automatic range guard is applied to an explicitly locked target.

The guarded copy reuses the wide object files for unchanged translation units. Results in run.json include SHA-256 digests of the five relevant source files per build. The archive hash incorporates object names, which differ from the general benchmark runner. The combined driver digest identifies the supplied replay source. During the experiment, additional groups were added after the first two builds had run their endpoint and control groups. The existing signals, decoder and scoring logic were preserved. Only MONO was tested. The experimental constants are shared with other native code. Any production implementation must preserve the intended POLY behavior and coordinate preset validation, JNI configuration, UI and guide tone limits.

## Signal matrix

Each trial starts a fresh MIC-profile native tuner with standard response, either Standard (−66 dBFS) or Strong (−68 dBFS), at 44.1 or 48 kHz. Synthetic signals are supplied as 256-sample blocks at the given level. No platform gain or microphone simulation is used. There is a 250 ms silent lead-in plus 3 ms per seed and a 4 ms exponential attack constant. The scored sound lasts 1.2 s for frequencies below 80 Hz and 550 ms otherwise.

| Group | Conditions per build | Signals |
|---|---:|---|
| bass | 360 | C0 and C#0 at −40, 0 and +40 cents, A4 of 390, 415, 430, 440 and 490 Hz. Single sine, 1f–14f series, or only 3f–14f. |
| flat | 80 | Additional C0 at −30 and −48 cents, same references, both harmonic spectra. |
| margin | 48 | C0 −52 and −55 cents, A4 of 390, 440 and 490 Hz, both harmonic spectra. Expected target C0 under the proposed symmetric range policy. |
| under | 48 | C0 −65 and −100 cents with the same spectra. Expected suppression under that proposed policy. |
| top | 200 | C8 at −40, 0, +40, +52 and +55 cents, all five references, sine and damped three-partial strike. |
| over | 40 | C8 +60 cents, matching top spectra. Expected suppression by the existing +56-cent rule. |
| fixed | 136 | Locked C0/C#0 with complete harmonic series, C8 with damped strike, 0 and +40 cents at all five references. Additional C8 +52/+55 cents at A4 490 Hz with both top spectra. |
| interior | 376 | A4 440 Hz. D0–B7, every semitone, harmonic series below C6 and damped strike at C6 and above. |
| ambient | 64 | Broadband noise, low-pass handling noise, 50 and 60 Hz hum with second harmonic. Four seed/lead-in conditions. |
| pair | 80 | Simultaneous 2f and 3f for five low roots from 13.9 to 18.8 Hz and four start alignments. Ambiguous input, reported as a diagnostic. |

## Metrics

Each row in trials.csv is one run. Summary groups overlap. The key includes input_hz for the ambient and two-line signals. The pitch criterion is less than 50 cents from the known **actual** input frequency. The independent target check compares the native target against the intended nominal key within 1 cent. The first-time column uses the engine sample clock. A value of −1 indicates no correct frame. The best streak of correct frames determines acquisition at three frames, with a separate strict window of the first 500 ms. Clean acquisition additionally requires zero wrong frames and zero target mismatches.

An invalid locked target is recorded separately from an ordinary miss. For under, over and ambient, any tracked frame counts as an unwanted output. In pair, only a lock within 50 cents of the common divisor counts in the wrong column. Two integer-related lines can also represent a real missing fundamental, so these are risk probes. For pair and all negative controls, acquisition metrics are intentionally zero. The octave flag counts frames near ±1 or ±2 octaves within 100 cents. The fine count covers output within 5 cents. Late error is the conditional median absolute cents error of correct frames in the latter half of the stimulus. A value of −1 means no eligible data.

The optional real.csv uses the frozen original labels, screen and 500 ms metric at 48 kHz direct, in both modes. Selection uses the low, middle and high element of each instrument or articulation sorted by MIDI and ID, all screened keys through B0 and selected Meta G#6, G#7, G#3 and A4 diagnostics. Duplicate IDs are removed. Audio is checked against the original SHA-256, then replayed through the end of the 500 ms scoring window. Eight fields are compared to the original results, including the exact time of the first correct frame. A baseline mismatch stops the run.

For the optional second timing pass supply `--pin-cpu 0` or another available logical CPU number on Linux with taskset. The included affinity experiment pinned the clock test process and its children to CPU 0. The runner applies the affinity to each timed process.

The standalone timing probe rotates all six possible orders of the three builds. Each block runs ten 48 kHz trials on five notes in both modes. CPU milliseconds use the process clock around native pushes, excluding signal generation and tuner construction. The totals include output handling. Shared-host scheduling, virtual CPU scaling and cache state make small differences unreliable. There is no thermal or real-time Android certification here.
