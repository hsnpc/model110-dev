# MONO bass competition

The panel challenges a change in the automatic MIC sub-bass handoff between an established upper pitch and a third-dominant bass note one twelfth below. The driver is the existing host replay tool with fixed 256-sample microphone pre-gain.

Run from the developer kit root with the appropriate host build and the separate field replay folder. The two field CSVs must be full native outputs for clip 89 (header sample, tracked, hz, target_hz, clarity, rms). Leave out the optional field argument to test the deterministic probes alone.

```sh
python3 tests/release10/bass/compare.py --play "$BIN/play" --field "$REPLAY" --out trials.csv > summary.csv
```

The 96 synthetic cases cover 29.14, 36.71, 41.20 and 49.00 Hz, 44.1 and 48 kHz, Standard and Strong. Each file starts from reset. Six scenes per combination use the following labels.

- **low** holds a bass with a strong third harmonic and a weaker root.
- **low_sparse** retains only its second, third and sixth partials.
- **change** and **change_weak** introduce the lower sound over a short tail of the previous pitch, starting at 1.1 seconds. These are legitimate changes of fundamental even when the third partial is prominent.
- **upper** and **upper_resonances** keep the upper note, with the latter adding weak off-grid tones close to nonshared harmonics of the absent bass.

For each trial, L and H denote a tracked reading within 50 cents of the low and high references, respectively. X is another pitch and a dash is untracked. The 350 ms pre-window describes the preceding state. Acquisition requires three consecutive correct outputs in [1.1, 2.0) seconds. Correct, wrong and missing counts partition that window. The digest covers the complete native text trace including the prior window. A short correct run does not establish successful sustained tracking.

The additional field rows measure [98.48, 99.28) seconds of the private video in the native replay timebase after the 1522-sample offset at 48 kHz. The approximate upper reference of 124.2 Hz comes from the audio partial series. A 41.4 Hz reading is scored as a one-third error in this interval. This error is a replay finding, not an observation of the phone display. It is also included in the field panel, and should not be double counted. The field digest covers the whole CSV including unrelated intervals.

## Supplemental entry controls

After reviewing the first output-only candidate, we tested a more difficult transition. Here the new bass has strong 3f, 6f, 9f and 12f components. Together they can mimic a complete continuation of the previous high note. This panel was added after the first candidate, so it is a targeted development check. The initial 96-case panel remains separate.

```sh
python3 tests/release10/bass/entry.py --play "$BIN/play" --out entry.csv > entry-summary.csv
```

There are 48 additional trials at 48 kHz, combining three lower fundamentals (36.71, 41.20 and 49 Hz), both suppression modes and eight different lower-note spectra. The signal switches at 1.1 seconds with a decaying upper tail. All cases label the lower note as the intended successor. Cases range from an audible fundamental to weak or absent 1f and 2f with a varying set of independent orders. In the most ambiguous cases the engine can prefer the old note. All metrics and digest conventions match the main panel. In particular, compare traces for latency and continuity changes even when both versions acquire the note within the scoring window.
