# Kalimba performance, clip 2599

This suite compares MONO pitch output on one recording from v0.0.11. The phone was in Pro, automatic chromatic, MIC, A4 = 440 Hz. Phone suppression is unknown. Host replays test both profiles. The 146 acoustic annotations estimate physical pitch independently of the screen and engine.

Nine starts shift analysis alignment on the same recording. Each mode has 1,314 correlated opportunities. These results describe this performance. Generalization requires independent instruments. The kit contains measurements and numeric engine outputs only. The original recording is required to replay new code.

## Recheck archived measurements

Run from the development archive root with Python 3.10 or newer and NumPy. Use a fresh output directory.

~~~sh
suite=tests/release12/kalimba
archive=validation/v012/kalimba
python3 "$suite/check_metrics.py"
python3 "$suite/score.py" --src "$archive" --out build/kalimba-check
python3 "$suite/verify.py" --src "$archive" --out build/kalimba-check
~~~

The scorer checks frozen digests, clocks, baseline event annotations, planning totals and 40 Hz phone observations. The verifier checks paired arithmetic, coverage and the regression list, then compares every score table with the release copy. Negative outcomes are permitted.

`v011.npz` and `v011_extra.npz` preserve the baseline. The v0.0.12 arrays are in the validation directory. Each key is a suppression profile followed by an optional padding count in samples. The six columns reproduce the driver's input sample index, tracked flag, output Hz, target Hz, clarity and RMS. Each adjacent CSV manifest records the original driver output and executable SHA-256 digests. The scorer reconstructs the original CSV bytes to check the output digests.

## Replay a different build

Use a little-endian host, FFmpeg, the C++17 compiler and the Python dependencies in `tests/real/README.md`. Put the app source beside the development archive. Use fresh output paths for each build.

~~~sh
suite=tests/release12/kalimba
mkdir -p build/kalimba-app
PYTHONPATH=tests/real python3 - <<'PY'
from pathlib import Path
from measure import build
print(build(Path("../InstrumentTuner110_Android"), Path("build/kalimba-app")))
PY
python3 "$suite/replay.py" --play build/kalimba-app/play --video /path/to/1000032599.mp4 \
    --verify-guides --offsets all --out build/kalimba-traces
python3 "$suite/score.py" --candidate build/kalimba-traces --extra build/kalimba-traces \
    --play build/kalimba-app/play --out build/kalimba-new
~~~

`--pcm /path/to/99.f32` accepts an exact predecoded mono 48 kHz float32 file instead of `--video`. The recording and PCM fingerprints in `inputs.csv` guard against source or decoder differences. Run `python3 "$suite/acoustics.py" --pcm /path/to/99.f32` to repeat just the independent spectral check. SciPy is required for this step.

The driver resets for every full recording. It uses MIC gain emulation in 256-sample blocks, standard response, automatic chromatic MONO, A4 = 440 Hz, Standard at −66 dBFS and Strong at −68 dBFS. It runs with no preset or lock. Each hop is 1,144 samples or 23.833 ms. Video time is the input sample index minus leading silence, divided by 48,000, plus 0.0415 s. Primary padding ranges from 0 to 2,048 samples in steps of 256. Two extra offsets, 73 and 421 samples, change alignment within the gain block. Their scores stay in `extra/` and never enter primary totals.

## Reference measurements

- `attacks.csv` contains 146 reviewed onsets and tine identities, with 20 same-note repeats. The spectral check downsamples the recording to 12 kHz, applies a Hann window and interpolates a peak in a 16,384-point log spectrum. The search spans ±3.2% around a measured tine center. The window starts 22 ms after onset and ends 12 ms before the next attack or 220 ms after onset, whichever comes first. E6 uses 147 ms. The pre-attack level uses −145 to −21 ms and a ±3% band. A missing pre-attack peak has value −99.
- `screen.csv` preserves video time, TARGET and DETECTED from the original 3,877 observations read by digit-template matching. Zero means blank or unreadable. The score uses DETECTED. Rendering cadence, hold behavior, phone processing and digit recognition can all affect the results. Phone rows stay separate from host totals.
- `v011_stages.csv` preserves planning probe observations for all 2,628 primary trials. Its 18 traced outputs matched the release driver byte for byte across 73,058 hops. Counts beginning with `n_` give hops with a near-guide observation at that diagnostic site. The `gate` columns refer to original v0.0.11 scoring source lines. For misses, `rejected` indicates nearby seeds without a final score, `lost` a score without tracker input, `hmm` a tracker input without a win and `winnerOrOutput` a win or brief reading. These are the furthest stages anywhere in the window. Individual seeds can follow different paths. The archived CSV preserves prior diagnostic findings without shipping an instrumented source copy.
- `frozen.sha256` protects these references, both trace manifests and the recording metadata. The scorer checks the original state, hit, latency, longest near run and coverage counts against every numerical baseline event.

## Interpret the output tables

Intervals include their start and exclude their end. Near means within ±50 cents of the measured guide. A stable run requires three consecutive readings. Native frame counts convert to approximate durations by multiplying by 23.833 ms. Screen counts use 25 ms. First stable time is latency to the third reading.

- `event_pairs.csv` compares identical attacks and starts. The legacy deadline is the earlier of 500 ms after onset or 100 ms after the next attack. If the next attack repeats the same pitch the extra 100 ms is omitted. Strict always ends at the earlier of the next attack or 500 ms. A pitch already stable during the preceding 100 ms is marked preexisting. A held pitch can satisfy the deadline on a repeat.
- `event_summary.csv`, `by_attack.csv` and `per_start.csv` summarize groups, attacks and starts. Changes excludes the 20 repeats and includes the opening note. Fast means a non-repeat with less than 400 ms until the next strike. Top comprises C6, D6 and E6. Scale combines Up and Down. F4_G4 contains the four missed G4 attacks fixed in the plan, with the two controls separate. Groups overlap. Percentiles use successful attacks only. Paired latency deltas use just the common hits. Positive deltas indicate slower acquisition.
- `near`, `off` and `blank` count disjoint sustained readings from +100 ms through the strict deadline. Coverage is near divided by these frames. Off includes lingering old pitches. `prior_held` counts legacy misses for which one of the three preceding pitches covers this entire interval. `prior_distance` selects the closest such predecessor by order. Columns beginning with `strict_` measure from onset without a grace period. `wrong_run` counts the longest uninterrupted voiced off-target run within this interval. `previous_hops` counts readings on the immediately preceding pitch outside the current guide, and `previous_run` measures its longest run. The previous mean duration averages cumulative previous-pitch time across all trials in the group, including zeros. A reversion requires three consecutive readings back on the previous pitch after a strict success within the same window. Reversion hops include shorter returns.
- `fine_pitch.csv` measures the same disjoint sustained samples at ±5, ±15 and ±50 cents. It reports median and 90th percentile absolute errors only where both releases are near. Each guide is one local estimate per strike. These exploratory deviations include natural motion and reference uncertainty. The suite cannot establish absolute tuning precision.
- `regressions.csv` lists every lost legacy or strict hit, delay exceeding one hop on a matched hit, and newly observed reversion. `targets.csv` compares frozen engineering thresholds against actual outcomes. A failed target remains visible.
- `window_pairs.csv` and `window_summary.csv` use the three preselected bright-partial intervals. Each hop is near the planned lower guide, near the high alternative, near the previous note, another wrong pitch or blank. The alternative is 1,657 Hz at 58.076–58.900 s, 2,105 Hz at 72.212–72.707 s and 2,112 Hz at 86.587–86.897 s. The respective guides are 260, 329 and 329 Hz. A flag means at least one stable suspect run. Transition counts reveal whether former suspect readings became correct, prior pitches or blanks. The longest runs are maxima across starts.
- `range_pairs.csv`, `range_summary.csv` and `runs.csv` scan 2.557–95.650 s for high readings above 1,500 Hz, low voiced readings below 240 Hz and blanks. These broad diagnostics include decay and silence. They cannot prove the cause of any individual pitch. The runs table includes single readings. Summary run counts require at least three. The first and last timestamps identify the first and last sampled readings. `range_changes.csv` pairs every hop in this interval by band to separate new out-of-range readings from recovered ones.
- `screen_events.csv`, `screen_summary.csv`, `screen_runs.csv` and `screen_windows.csv` score the original phone separately. `screen_probes.csv` measures host recurrence of each of the 15 high or low screen runs within ±50 cents of its median, extending that run by 150 ms at each end. These exploratory windows may overlap.
- `d4.csv` and `screen_d4.csv` separate physical D4 accuracy from target choice on the low tine near the D4/E♭4 boundary. They count D4, E♭4, other targets and readings above the equal-tempered midpoint only among strict-window readings near the measured tine. Target hysteresis can retain either label.

## Exploratory follow-up

`exploratory.csv` covers intervals identified during development. They do not change the planning totals. The 7.417 s G5 checks all voiced readings below 240 Hz. The next two windows span the E5 tail from 25.400 s and the F5 attack from 25.982 to 26.200 s. They check the 41 Hz alternative seen in an intermediate build. Three F4 attacks at 78.582, 82.591 and 86.897 s are checked through the next strike for the earlier E4, any high line and a specific alternative near 2,223 Hz. The alternative counts are subsets of the low or high bands. A blank alternative frequency denotes the entire low band. Use `by_attack.csv` for corresponding legacy and strict hit counts.
