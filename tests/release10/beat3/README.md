# Beat stress on a strong third partial

These supplementary cases isolate sustained MONO behavior with unequal beating sources. The suite and waveform hashes were fixed before the first comparison with the recovery prototype. The results informed subsequent engineering decisions. They are development diagnostics and should stay separate from any untouched holdout.

## Signals

- Four fixed root and sample-rate pairs span 287.2 to 411.3 Hz at 44.1 or 48 kHz. Each has a fixed stiffness and signed offset. The third partial dominates the primary string. A weaker oscillator beats against either its third partial, all supporting partials, the whole string, or a rank with independent phases and amplitudes.
- In every stationary case both sources have constant frequency. In the matched turn both sources move together by 31 cents over 640 ms starting 620 ms after the note begins. Beat offsets in Hz, random phases and background remain identical. Reference pitch is the primary oscillator's fundamental, even near a beat minimum. A beat can change instantaneous phase without moving this reference.
- A deterministic 290 ms silence precedes the note. Each of the 32 distinct waveforms runs with both Standard and Strong suppression. Runs use a fresh automatic chromatic engine with A4 = 440 Hz and the host driver's simulated MIC pre-gain. Two modes on one waveform are paired trials, not independent instrument samples.

## Reproduction

Use the host play binaries built for both versions. Run from this directory with Python 3 and NumPy (development setup used NumPy 2.3.5 on Linux x86-64). The existing manifest is checked against all generated float32 signals before replay. If a platform differs at the byte level, investigate the mismatch before comparing results.

```bash
python check.py --manifest manifest.json --play /path/to/v009/play --output v009.csv
python check.py --manifest manifest.json --play /path/to/v010/play --output v010.csv
python compare.py v009.csv v010.csv > comparison.json
```

## Scoring

- The scoring window spans 250 ms inclusive to 2.16 s exclusive after onset. Every trial has 80 frames. This test excludes acquisition latency and post-note release. The reference follows the sample clock without compensating for algorithm delay.
- R denotes output within ±50 cents of the reference. H denotes output within ±50 cents of the nominal third harmonic. X is another wrong pitch and a dash denotes missing output. The per-hop signed error in cents is rounded to four decimals for inspection. No gap filling or median smoothing is applied.
- Count every direct R→H and H→R switch, as well as cases containing any H or three consecutive H frames. Reducing total wrong time can still increase fragmentation. Inspect the per-case track strings whenever these metrics disagree.
- A dip means that the theoretical envelope of any beating partial among orders 1–4 is below 25% of its constructive maximum at the frame timestamp. Different partials can dip at different times. This is not an assertion that the combined waveform is quiet.
- The 5- and 10-cent hit counts use all scored frames as the denominator. Error percentiles, maxima and counts beyond 5 or 10 cents are conditional on R. The settled count beyond 10 cents uses all stationary R frames and only R frames at least 300 ms after the turn ends. Shared-root maximum delta compares only frames scored R in both versions, using rounded errors. A value of zero there says nothing about the accuracy of recovered frames.
- The four root frequencies are not a frequency sweep, and rate and root are paired. Interpret these as individual counterexamples, not estimated field incidence. The test reads the published MONO frequency only. It cannot assess internal trigger flags or strobe phase stability.
