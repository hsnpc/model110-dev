# Private field recording regression panel

This diagnostic panel preserves six phone screen recordings as a **continuous** replay input. It covers new note attacks, ringing overlaps, large and small pitch changes, rapid reversals, and sustained modulation. It complements the isolated recordings and controlled moving-pitch tests. The original video files, decoded waveforms and screen images are intentionally excluded from the developer kit and must remain private. CSVs contain measured pitch, time and derived evidence. The tiny digit-template array `k.npy` contains numeric glyph templates used to extract the DETECTED field from the original screen.

## Baseline and geometry

See [field results](../../../validation/v009/field/README.md) in the validation tree. The filenames in its manifest identify the private inputs. The 41 concert harp screen is from v0.0.5. The other five screens are from the v0.0.8 testing period. Both guitar instrument routes are inferred. The initial screening recordings were reported as Standard except the older concert harp, which is uncertain. Standard is assumed for the later tuning recordings; that setting is not independently verified. No phone screen values are treated as physical ground truth.

Audio is decoded to 48,000 Hz mono float32 little endian. The existing `tests/real/play.cpp` host driver replays 256-sample input chunks with its simulated MIC pre-gain. A fresh engine is created once per recording and suppression mode. The path does not reproduce the phone's ADC, audio route, gain state, encoding, capture delay or UI timing. Native sample counts are converted to video seconds using the fixed audio track start offset in the manifest. Unknown recording-path delay remains.

All six clips have v0.0.7 and v0.0.8 Standard captures. All six also have v0.0.8 Strong captures. For clips 86, 87 and 88, both v0.0.8 modes have four native strobe harmonics, aligned to the same frames. The Standard replay files match the previously instrumented v0.0.8 full outputs byte for byte. Two more detailed traces cover the continuing-note path of `stepQuadraturePitchLoop`; see `loop/README.md`. Candidate replays need only contain the final six ordinary CSVs per mode and the three harmonic CSVs per mode.

## Reproduction

Requirements are Python 3.11+, NumPy, SciPy for reference generation, FFmpeg and a C++17 host compiler. Build the Android native archive and existing host `play` runner as described in the adjacent test guides. The candidate header directory must match the archive. Use paths that resolve to their respective items.

```sh
FIELD="$DEV/tests/motion9/field"
BASE="$DEV/validation/v009/field"
# Decode original private files, verifying the uploaded and decoded digests.
python3 "$FIELD/replay.py" --manifest "$BASE/manifest.csv" \
  --videos "$VIDEO_DIR" --pcm "$PCM_DIR"

# Compare a continuous replay of a candidate build.
python3 "$FIELD/replay.py" --manifest "$BASE/manifest.csv" \
  --pcm "$PCM_DIR" --build "$HOST_BUILD" --cpp "$APP/app/src/main/cpp" \
  --bands --out candidate-replays
python3 "$FIELD/compare.py" --root "$BASE" --candidate candidate-replays \
  --out candidate-report

# Independently regenerate the frozen baseline summary without re-running the engine.
python3 "$FIELD/compare.py" --root "$BASE" --out baseline-report
```

The replay command can also decode and replay in a single invocation and accepts `--clips` and `--modes` to restrict diagnostic runs. Use all six files and both modes before final comparisons. `--bands` captures native harmonic data for clips 86–88 alongside the ordinary MONO output. Native values remain unrounded and strobe band values are reported to eight significant digits, with tracking flags. This instrumentation modifies only a temporary copy of the host driver's emit callback.

The frozen reference CSVs are the comparison input, including the independently estimated acoustic references. An optional reproduction command creates an original-format analysis directory, using PCM and baseline links, plus regenerated acoustic references.

```sh
python3 "$FIELD/reconstruct_reference.py" --root "$BASE" \
  --pcm "$PCM_DIR" --work regenerated
```

Add `--videos "$VIDEO_DIR"` to also reconstruct the screen OCR and optical estimates (requires roughly 4.5 GB of grayscale temporaries). Without that option the stored UI CSVs are reused and optical strobe measures are left as originally saved. Compare the reference outputs to the stored ones, allowing for decoder and library rounding differences. For a new candidate, keep the frozen baseline references fixed when scoring.

## Metrics

* Event acquisition is three consecutive active outputs within ±50 cents of a high-confidence acoustic anchor. The interval is bounded by the next annotated attack plus 100 ms and capped at 750 ms (harps) or 500 ms (piano). Specifying an onset by spectral rise does not establish a physical key-down instant. These are spot checks, not all the sounds in the videos. A lingering correct note may count as a hit; see the original event report with the pre-existing UI match column. The mismatch and missing counts include attack windows and can overlap between cases. A different active pitch may be a legitimately sounding antecedent. No blanket claim of hallucination is made from mismatches.
* Selected guitar crossings use the first of three consecutive estimates crossing the threshold in the recorded direction and staying within 10% of its frequency. The acoustic threshold rows use centered 100/120/160 ms Hann windows. Delay is relative to the 120 ms estimate. A blank is a missed threshold, not zero delay. Do not average missed crossings as zero.
* Ramp errors use the nearest native or visible output to each sampled acoustic estimate. Median and 95th percentile errors exclude missing samples. The absolute error uses the acoustic coarse frequency. Relative error compares motion with the first valid acoustic reference row and its corresponding output; it is unscored if that initial estimate is missing or more than 50 cents away. The report also gives total, valid and within-50-cent counts; examine these together to prevent improving an error metric by dropping outputs.
* The chromaharp stepped tuning sequence uses robust per-line ratios of four observed strong partials. Relative output changes are measured against each stream's own initial plateau; absolute frequency accuracy is not implied. Midpoint latency requires three frames above the level in a plausible pitch neighborhood. Plateau comparisons keep track of missing data.
* A sustained chromaharp interval with modulation near 1.7 Hz is a beat-like spot check. Each available harmonic band is divided by its harmonic order and analyzed relative to its own median. The metrics are maximum absolute excursion, 10–90% excursion, maximum adjacent jump and the same excursion near measured modulation minima. The file may contain drift or a genuinely beating partial. Do not equate these values to a calibrated stationary-tone error. Controlled synthetic beating tests decide whether the genuine no-turn condition remains stable.
* Whole-clip continuity counts compare exact native sample indices between baseline and candidate. The gained and lost-active runs report consecutive changes of three or more frames. Windows with a recognized acoustic anchor and a baseline estimate within 50 cents are flagged separately. Neither baseline activity nor the old screen defines ground truth during unannotated sections. Examine changed pitch and abrupt retargeting intervals using the recordings when interpreting gains and losses.
* Spot checks retain specific timestamps for the main bugs and relevant comparison points. They are diagnostic, not pass/fail cutoffs.

No quantitative field data alone establishes an end-to-end Android tuning or visual strobe latency. Native bands do not specify emitted pixels. Every result should be read alongside controlled no-motion/true-motion tests and the broader instrument detection regressions.

The nine purely acoustic reference tables (including the original guitar crossing and track comparisons) were regenerated from the fixed PCM and matched all stored CSVs byte for byte in the development environment. The stored optical screen measurements were reused in that reproduction.

To regenerate the optional figure (Matplotlib required), pass the candidate replay directory:

```sh
python3 "$FIELD/plot.py" --root "$BASE" --candidate candidate-replays \
  --out field-comparison.png
```

Treat the acoustic dots as windowed estimates. The shaded areas in the modulation plots are selected measured partial-level trough neighborhoods, not annotations of physical phase reversal.
