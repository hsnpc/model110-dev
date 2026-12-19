# MONO v0.0.8 tracking diagnostics

These traces concern continuous offline playback of the supplied AAC recordings under Standard / MIC at 48 kHz, A4 440 Hz. The instrumented and unmodified host programs produced byte-identical full output CSVs for both recordings. Internal measurements describe the replay. Screen recording audio and the phone's app input can differ.

## Highlights

- Chromaharp 88, 33.50–34.357 s. All 36 sampled tracking updates had peg follow disabled. At 34.023 s the winning estimate was 82.289 Hz and the fused input was −2.92 cents relative to 82.407 Hz. The filtered output remained at −98.13 cents (77.866 Hz), despite two active PLL tracks and a normalized SNR weight of 1. This isolates the main lag to the final filter at that instant. Later, with at most one active track, a pre-filter clamp also limited the input excursion to 2.6 cents. At 34.357 s the candidate was 84.777 Hz against 77.866 Hz filtered. The full output CSV shows a jump to 85.492 Hz on reacquisition at 34.3805 s.
- Chromaharp 88, 54.5–55.0 s. All 21 tracking updates had peg follow enabled. Both this rise and the stalled example had zero phase crests in the cited intervals. Crest count alone cannot determine tracking success. The replay remained near 88.7 Hz around 57.5 s, despite an apparent octave on screen.
- Chromaharp 88, 170–174 and 185–189.5 s. The maximum candidate-to-filter differences in the logged rows were 7.42 and 13.34 cents respectively, rounded up. This cannot establish the accuracy of the candidates themselves. At about 188.75 s, the replay tracked 146.3 Hz and did not reproduce the screen plateau at about 145 Hz.
- Guitar 86, 100.349 s. The selected estimate was 109.228 Hz. The fused input reached −14.00 cents relative to 110 Hz. The final filter barely moved, from −50.03 to −50.02 cents, with peg follow disabled.

## Reading the logs

The sampled return point is the end of the continuing-note path in `stepQuadraturePitchLoop`. Initialization, held frames and other early returns are absent. Use the full output CSV keyed by input sample count for those frames. The per-row cents reference is `target_hz`, an internal preliminary target that may differ from the displayed target. The remaining columns follow the selected candidate, pre-filter limits, median, phase measurements, fused input and filtered state. PLL values need their validity flags. The cutoff is a minimum, not the actual instantaneous bandwidth. The SNR weight is normalized and is not in decibels. `time_s` includes the audio track presentation offset.

## Reproduction

Supply the matching v0.0.8 Android native source directory, the developer host runner and the unmodified host static archive. Place `86.f32`, `88.f32`, `86.8.csv` and `88.8.csv` in the data directory. A C++17 compiler is required. The script creates its diagnostic translation unit in a temporary directory and checks the entire replay output before writing each trace next to the script.

~~~sh
python3 capture.py --cpp path/to/app/src/main/cpp --play path/to/tests/real/play.cpp --archive path/to/core.a --data path/to/data
~~~

Use `--clips 88` to run the chromaharp alone. Match compiler, build settings and host architecture to the stored replay baseline, or first regenerate the uninstrumented CSVs locally.
