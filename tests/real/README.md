# Replaying real notes through MODEL 110

The evaluation runs the app's native MONO engine on a Linux host. The tests, audio, and app live in separate folders. For the [v0.0.6 results](../../validation/real/README.md) extract the development ZIP, the real-audio ZIP and the v0.0.6 AppOnly ZIP into one parent directory. Keep the default folder names. Open `InstrumentTuner110_RealAudio/index.html` directly to listen and review the saved results without installing anything.

## Run the benchmark

Use Linux, Python 3.12, a C++17 compiler and GNU ar. The reference build used g++ 14.2.0. No Android SDK or network connection is needed after dependency installation. Start in `InstrumentTuner110_Dev`.

~~~sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install numpy==2.3.5 scipy==1.17.0 soundfile==0.14.0
audio=../InstrumentTuner110_RealAudio
python3 tests/real/measure.py --corpus "$audio" --out build/real
python3 tests/real/summarize.py --corpus "$audio" --run build/real --html "$audio/replay.html"
python3 tests/real/continuity.py --run build/real
python3 tests/real/compare.py --run build/real
~~~

The default app path is `../InstrumentTuner110_Android`. For a separate checkout, pass `--app-root ../model110` to each command that builds the engine. This path must contain `app/`. The harness takes the core file list and compiler flags from the existing host suite and links `play.cpp` against the same native sources. The default run records the source comparison and binary hashes in `run.json`. A future version may legitimately fail the comparison against the frozen v0.0.6 sources. Inspect the hashes before interpreting differences.

Use `--match meta_104_ --rates 48000 --stages direct` for the four felt upright G#7 recordings in both modes. Use `--jobs 1` to serialize replay jobs. Run each experiment in a separate output directory. Reuse a prebuilt driver via `--play` only for local diagnostics because this bypasses the source check. When comparing versions, join trials by ID, input path, sample rate and mode. Compare recovered notes alongside newly missed notes, new wrong frames and first-hit delays. Keep the supplied reference results intact.

The continuity script writes screened mode pairs in `paired.csv` and pitch continuity in `continuity.csv` and `continuity-trials.csv`. A complete trial has a correct pitch on every native frame in [200, 500) ms. The span and largest step in cents are reported only for these complete trials. Natural changes in the recording contribute to both values.

`compare.py` checks the manifest and pairs each trial against the frozen release. It writes `comparison.csv` with recovered and lost acquisitions, transient errors, octave flags and first-hit changes. Positive latency deltas are slower. For strict reproduction with the same host toolchain and all clips, use `python3 tests/real/compare.py --run build/real --exact`. This additionally checks every captured frame field in sequence within each trial. Other compilers can lead to small differences in floating-point output.

## How a trial works

1. `prepare.py` selects channel zero. It uses a third-order band-pass based on the nominal note to find the start of the sound, extending the upper edge for low notes. The first active 5 ms block with at least three of four blocks above approximately −22 dB relative to the peak starts the crop. The loudest block is the fallback. This filter is only used for locating the crop.
2. The clip preserves the unfiltered signal and original level. Its 500 ms pre-roll is left-padded with zeros as needed. Up to 1,200 ms follow the estimated onset. The 24-bit FLAC is decoded and checked against the original samples during preparation. Each replay checks its SHA-256.
3. Every trial starts a fresh `Tuner` with automatic chromatic MONO, microphone input profile, standard response, A4 = 440 Hz, no string preset and no target lock. Standard uses −66 dBFS and Strong uses −68 dBFS as in the release defaults. Data enters in 256-sample blocks. When rates differ, SciPy polyphase resampling uses a Kaiser window with beta 8.6.
4. `direct` sends samples at recorded level. `mic` applies −42 dB and then the release's floating-point microphone pre-gain algorithm with initial and target gain 15.5. This is a controlled quiet-input test. It cannot reproduce a particular microphone, room, driver, hardware gain, clipping history or phone noise processing.
5. `Frame.inputSamples` timestamps the native output. A hit is a tracked frame less than 50 cents from the original equal-tempered key label during [0, 500) ms. `stable` requires three consecutive hits. This spans two hop intervals, roughly 48 ms. A trial may also contain incorrect frames. `correct_without_wrong` counts three-hit trials with no wrong frames. `no_output` means no tracked frames. `wrong_only` means at least one tracked frame and zero hits. The ±1 and ±2 octave categories use an open 100-cent tolerance around the octave displacement.
6. First-hit latency percentiles include only trials with a hit. Late statistics cover [200, 500) ms. `frames.csv.gz` retains the full replay, including pre-roll. `late_median_c` is relative to the label, which can differ from the actual recording. These measurements cannot establish sub-cent accuracy, live display latency, beating rejection or long-term strobe stability.

## Label audit

A separate Hann FFT measures the strongest local line in 0.87–1.15 times the nominal frequency. At 1 kHz and above the reference uses that line over 240 ms. Below 1 kHz it uses a weighted comb of up to twelve harmonics over ±200 cents for 400 ms, extended to 700 ms below 170 Hz. Both checks depend on the source label. They are diagnostics only and supply no cues to the tuner. `dominant_hz` uses a bounded search. `global-peaks.csv` reports the strongest line above 20 Hz across the full spectrum.

`summarize.py` keeps every trial in the raw results. The screened results omit clips with an absolute estimated offset of at least 50 cents, high notes from C6 with less than 15 dB local peak prominence, less than 500 ms of available audio, or the Iowa mf B7 sequence anomaly. These checks are independent of the tuner's output. The final list is `review.csv`. The `review` column of `trials.csv` is a preliminary spectral flag only. No labels are shifted. The screen can also exclude genuinely stretched or weak notes, so compare both subsets.

## Additional probes

~~~sh
python3 tests/real/alignment.py --corpus "$audio" --out build/real
python3 tests/real/handoff.py --corpus "$audio" --out build/real
python3 tests/real/trace.py --corpus "$audio" --out build/real
~~~

These probes use Meta Piano G#5, G#6 and G#7. The first changes the amount of silence before the recording. The second builds controlled mixtures from recorded notes. The third is specific to v0.0.6. It instruments temporary copies of two translation units, compares the public output to an unmodified build and records internal candidate observations. None of these tests change the app source or contribute additional recordings to the headline score.

## Rebuild excerpts from upstream sources

This optional step requires network access, several gigabytes of storage and the same upstream files. Use the bundled excerpts to avoid depending on live URLs. See [source credits](../../validation/real/SOURCES.md) and [BiVib instructions](BIVIB.md). BiVib is outside the current baseline.

~~~sh
mkdir -p build
python3 tests/real/iowa.py validation/real/iowa.csv recordings/iowa --audit
python3 tests/real/upright.py recordings/kw
python3 tests/real/meta_piano.py recordings/meta
python3 tests/real/prepare.py recordings/iowa/manifest.csv recordings/kw/manifest.csv recordings/meta/manifest.csv --out recordings/derived
python3 tests/real/global_peaks.py recordings/derived/clips.csv > build/peaks.csv
~~~

Compare original file digests by ID with `validation/real/sources.csv`. Verify the crop positions and decoded samples when comparing FLAC files produced by different codec versions. Use `recordings/derived` as the new corpus path. Keep source archives and generated audio outside the Android package.
