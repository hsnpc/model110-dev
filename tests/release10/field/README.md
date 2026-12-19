# Private field regression · chromaharp 89

[Scoring and observations](../../../validation/v010/field/README.md) · [Prior six-clip panel](../../motion9/field/README.md)

This adds the seventh continuous recording as its own reproducible comparison. The first six keep their frozen geometry and metrics. No original audio, video, screenshot, microphone dump or extracted pixels are distributed. The evidence package includes the numerical screen readouts, host measurements, frequency peaks and fixed coarse acoustic reference.

## Reproduce the scores

Use Python 3.11 or newer and NumPy. Run from the **developer kit root**, with a fresh working directory outside the saved evidence. The scripts locate the developer kit from their own paths. These two checks require no original recording.

```sh
F=tests/release10/field
V=validation/v010/field
python3 "$F/field89.py" --out /tmp/field89-baseline
python3 "$F/field89.py" --candidate "$V/replay/010" --out /tmp/field89-check
```

The first command verifies the digest list and compares v0.0.9 against itself. The second recomputes paired results from exported traces. Use distinct output directories. `capture.csv` is written only when an engine was executed.

## Replay with another engine

Use the existing C++17 host build and its matching C++ headers. The script links the same temporary instrumented player used for clips 86–88. With the original video and FFmpeg, the first example checks both original and decoded hashes. The second form reuses the verified mono waveform. Substitute private directories for the variables.

```sh
python3 "$F/field89.py" --videos "$PRIVATE_VIDEOS" --pcm "$PRIVATE_PCM" \
  --build "$HOST_BUILD" --cpp "$ANDROID_PROJECT/app/src/main/cpp" --out "$WORK/run"
python3 "$F/field89.py" --pcm "$PRIVATE_PCM" --build "$HOST_BUILD" \
  --cpp "$ANDROID_PROJECT/app/src/main/cpp" --out "$WORK/repeat"
```

`$HOST_BUILD` contains `core.a`. The default runs the Standard and Strong paths sequentially. Add `--jobs 2` to run them in parallel. The run starts a new engine per mode and plays all samples once without resets or artificial silence. It reports 8,650 observations per mode at 48 kHz with 256-sample simulated microphone gain blocks. `--candidate` points to a folder containing the two main and two harmonic CSVs. To evaluate another build, match old and new exports by input sample number. The script rejects truncated, non-finite or misaligned runs.

## Rebuild optional evidence

SciPy is required to regenerate the peaks. With `--videos`, the OCR reconstruction also requires FFmpeg and the supplied digit templates in the earlier field kit. Temporary strips are deleted after decoding. The last command requires a stock **v0.0.9** native archive and matching source. It extracts an internal diagnostic from a temporary copy of the existing quadrature path and checks the full main output against the Standard v0.0.9 baseline.

```sh
python3 "$F/evidence89.py" --pcm "$PRIVATE_PCM" --videos "$PRIVATE_VIDEOS" --out "$WORK/review"
python3 "$F/loop89.py" --pcm "$PRIVATE_PCM" --archive "$V009_BUILD/core.a" \
  --cpp "$V009_PROJECT/app/src/main/cpp" --out "$WORK/review"
```

The reference knots in `anchors.csv` are frozen manual annotations of the spectral evidence. They do not depend on the candidate being evaluated. Rebuild measurements for audit and reuse the archived knots to score an engine. The separate screen data has no role in the reference interpolation.

## Reading the exports

- **windows.csv** gives one row per mode, interval and version. `near` means a tracked estimate within ±50 cents of the interpolated anchor, `off` a tracked estimate outside this range, and `missing` no tracked output. The three sum to `n`. `above200` and `below200` count offsets above +200 or below −200 cents. `triple` and `third` test a ±50 cent neighborhood of 3× and ⅓×. These columns overlap the other failure categories.
- **first3_ms** measures the position of the first of three consecutive near frames after the selected window start. A blank means none. An existing lock may carry in. This is a window-relative diagnostic with no physical onset timing claim. Streak lengths are frame counts. Median and P95 absolute errors exclude untracked outputs. Read both with coverage.
- **paired.csv** shows gained and lost near frames, explicit off-to-missing and missing-to-off counts, and how often any exported harmonic field changed. **roles.csv** aggregates by role and across the non-overlapping windows. The same per-mode denominator is used for both versions.
- **whole.csv** reports any changes beyond the anchors over the entire recording. **changed.csv** lists every changed sample, if any. Differences in clarity or analysis RMS can count as native changes even when pitch agrees. A gain in activity outside annotated windows has no correctness label.
- **bands.csv** gives the 10th-to-90th percentile span and largest consecutive step in cents of each band when tracked. Each band has its own median. The step ignores missing pairs. Changing notes or choosing a different octave also changes these statistics. Only compare stability inside a plausible stationary window. Exports contain frequency, cents, tracking and confidence at eight significant digits, without phase or rendered pixels.
- **screen.csv** summarizes the old phone's visible DETECTED values at 40 Hz. Duplicated render states and hold times are part of the measurement. Its time grid and denominator differ from the native ones. An empty numeric field may be blank or illegible. This table is identical for all candidate builds.

## Offline viewer

Open [index.html](../../../validation/v010/index.html) locally. Select one of the thirteen annotated windows and change the suppression profile. Scrub by clicking a row or using the slider and arrow keys. The phone row is present only in Standard. The viewer embeds the necessary numerical observations and has no external dependencies. To regenerate it from the kit root, use the following command.

```sh
python3 tests/release10/field/view.py --out build/field89.html
```

The links to source CSVs in its footer are relative to the original report location. The generator verifies every paired count against the archived CSV before writing the page.
