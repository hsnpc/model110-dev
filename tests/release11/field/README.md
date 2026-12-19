# Field replay · recordings 2592–2594

These private tests cover two chromaharp tuning sessions and a piano session. The shorter IDs 92, 93 and 94 refer to the original names in `inputs.csv`. No audio, video, screenshots or microphone buffers are included. The original app was v0.0.10. Standard was visible on 2592. The other two recordings have no confirmed suppression setting.

## Rescore the archived traces

Run these commands in the development archive root. Python 3 and NumPy suffice. No app, media or device is required for this pass.

~~~sh
field=tests/release11/field
data=validation/v011/field
python3 "$field/score.py" --src "$data" --out build/field-check
python3 "$field/verify.py" --src "$data" --out build/field-check
~~~

Each release NPZ has 54 named float64 frequency arrays. A name such as `92-standard-1792` identifies a clip, suppression mode and number of leading silent samples. Index zero is the first complete hop. A zero frequency means no tracked pitch. The adjacent manifests carry executable and complete stdout SHA-256 digests. The separate `v010_original.csv` captures the hashes of all 54 prior field runs. The verifier checks the v0.0.10 manifest against those hashes, the frozen scores against their original values and the paired arithmetic for both releases. It permits negative results.

## Replay new code from original inputs

Use a little-endian host with the C++17 and Python dependencies listed in `tests/real/README.md`. The following builds the existing `tests/real/play.cpp` driver on the edited app. Start in the development archive root. Keep each build in a new output directory.

~~~sh
field=tests/release11/field
mkdir -p build/new-field
PYTHONPATH=tests/real python3 - <<'PY'
from pathlib import Path
from measure import build
print(build(Path("../InstrumentTuner110_Android"), Path("build/new-field")))
PY
cp validation/v011/field/v010.csv validation/v011/field/v010.npz build/new-field/
python3 "$field/replay.py" --play build/new-field/play --video-dir /path/to/videos --out build/new-field/v011
python3 "$field/score.py" --src build/new-field --out build/new-field/results
python3 "$field/verify.py" --src build/new-field --out build/new-field/results
~~~

Use `--pcm /path/to/decoded` instead of `--video-dir` if the exact 92.f32, 93.f32 and 94.f32 files already exist. FFmpeg decodes the original MP4s to mono 48 kHz little-endian float32 at their original level. `inputs.csv` fixes both file and PCM hashes and the audio stream offsets. Different decoder versions can change the samples. The replay rejects PCM mismatches.

The runner starts a new MONO tuner for every full recording, using A4 = 440 Hz, automatic chromatic, no lock or preset, standard response and the driver's 256-sample microphone gain emulator. Standard and Strong use −66 and −68 dBFS respectively. Each mode runs nine offsets from 0 to 2,048 in increments of 256 zeros. This shifts acquisition timing and preserves callback alignment. A hop spans 1,144 samples, about 23.83 ms. Video time in seconds equals the audio start time plus (input sample index minus padding) divided by 48,000. Different starts on the same recording are correlated.

## Independent reference data

- `piano.csv` freezes the 88 ascending, 88 descending and 36 black-key attacks, followed by seven C8 repeats. The reference uses an estimated harmonic intercept or local spectral line, with a manually reviewed D3 on the descent. The seven repeated attacks use a fixed 4,250 Hz guide. `c8_peaks.csv` shows the peaks measured in 105 ms Hann windows centered 45 ms after each attack.
- `windows.csv` fixes the published diagnostic intervals and approximate guides. `spectral_lines.csv` shows the 12 strongest local maxima from 160 ms Hann windows every 100 ms. `motion_lines.csv` samples the 1st, 3rd and 4th partials for six intervals of 2593 in 210 ms Hann windows spaced 25 ms apart. Local maxima must exceed −65 dBFS and lie within 258–271 Hz times the partial order for the first rise or 256–271 Hz times the order for the second. A missing line remains empty.
- `acoustics.py` rechecks the piano estimates against the decoded samples using the existing motion9 estimator and reproduces the spectral tables. It requires SciPy in addition to NumPy. Use `python3 tests/release11/field/acoustics.py --pcm /path/to/decoded --out build/acoustics`.
- `screen.npz` contains numeric readings from the earlier phone review. Each array has video time, TARGET Hz and DETECTED Hz sampled at 40 Hz by digit-template matching. Zero denotes a blank or unreadable field. All screen comparisons use DETECTED. A visible note label may outlast that field. Template errors, rendering cadence, held readings and unknown microphone processing all limit interpretation.

## Reading the scores

Time windows include the start and exclude the end. Near means within ±50 cents of the measured guide. Off includes every voiced reading outside that range. Blank means no tracked pitch. Suspect counts only the subset of off readings within ±50 cents of the selected alternative. Other means off minus suspect. Three consecutive suspect readings flag a run. Stable pitch time is the third consecutive near reading. Recovery measures time from the beginning of the first flagged run to a subsequent stable reading, censored if it never arrives within the interval.

- `window_pairs.csv` includes matched starts, both versions and the transitions between near, off and blank. `window_summary.csv` adds subsets. The primary panel contains only the two fourth-partial intervals on 2593 and the fifth-partial interval on 2592. The fourths row is a subset. The 43 Hz ambiguity has actual low-frequency energy and stays separate. The two screen discrepancies and three moving intervals also stay separate. The two overlapping probes reproduce the original Standard decisions on 2592 at sample 5,945,368 with 1,792 leading zeros and sample 4,053,192 without padding. They receive no extra weight.
- `piano_pairs.csv` contains the per-attack results. A hit requires three consecutive near readings before 500 ms after onset or 100 ms after the next onset, whichever occurs first. For repeats, stop at the next onset with no extension. A missed event has either a brief near run, some voiced output but no near reading, or only blank readings. A held value can qualify. The supplementary after_gap count identifies hits where both readings immediately before the first qualifying run were blank. It helps check for held C8 repeats without proving physical onset detection. For independent frame counts, use the disjoint intervals from onset plus 100 ms to the earlier of onset plus 500 ms or the next onset. Off readings may include the previous note during acquisition. Avoid interpreting them all as new false locks.
- `piano_summary.csv` groups the pairs and counts newly gained, newly lost and delayed hits. Low and high show the range of hit counts per start. The pitch bands cover the two chromatic passes. All212 also includes the black keys. C8 repeats are separate. `piano_changes.csv` lists changes in hit status, latency, run length or frame counts. `per_start.csv` summarizes the 18 paired mode and offset combinations.
- `motion.csv` compares acoustic line medians with voiced reading medians for each stream. The first and last fields use the median of up to three voiced readings at the corresponding end. `context_summary.csv` describes additional intervals without assigning them a unique pitch. `streams.csv` counts any output changes on the complete untrimmed files. `changes.csv` identifies the precise runs with changed voicing or a pitch difference greater than 50 cents between versions. Its windows column marks overlaps with named context and harp intervals. A blank windows column can include piano events. A change alone cannot establish correctness.
- `review.csv` records additional intervals chosen after inspecting the candidate for unexpected changes. `review_pairs.csv` and `review_summary.csv` report them independently. These are exploratory checks for tuning loss. The 255 Hz sweep has fading first-partial evidence towards its end, and the 261.3 Hz tail has simultaneous higher lines. Avoid pooling these intervals with the preselected primary comparison.
- `screen_windows.csv`, `screen_piano.csv` and `screen_summary.csv` use the observed 40 Hz phone samples. They are never added to native totals. The screen entries in motion and context tables have an explicit stream label and empty mode and padding fields.

The primary harp counts and the 212-key trial counts happen to have the same denominator per mode. The former counts native frames, the latter counts attacks across replay starts. Keep them separate. These recordings informed this work, so the selected windows estimate local failure behavior and cannot establish a population-wide error rate.
