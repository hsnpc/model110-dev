# Guitar pitch transitions

The eight windows are selected diagnostic examples from clips 86 and 87. They do not estimate a population error rate, compare amplifier quality, establish the physical tuning method, or isolate a processing latency. A changing pitch may also reflect a new pluck, string stretch or decay. The screen and offline replays can differ.

## Reproduction

Run `python3 guitar.py` with NumPy installed. For each clip, the parent directory must contain its 48 kHz mono little-endian float32 stream (for example `86.f32`), its screen readout CSV (`86.ui.csv`) and both replay CSVs (`86.7.csv`, `86.8.csv`). Replay input is the full recording, without resetting between transitions. File timestamps here include the original first audio presentation offsets of 34.708 ms and 40.792 ms relative to video zero. The screen values come from the detected Hz field. A zero indicates that the script could not read an active frequency, which can include a blank display.

## Measurement

The acoustic estimates use only the soundtrack at each timestamp, within manually chosen windows and approximate ranges. The estimator uses the strongest 24 local maxima of a centered Hann-window spectrum, evaluates peaks on a 1 Hz grid with log-magnitude interpolation, and considers partials within 30 dB of the strongest peak. For each selected order it takes the strongest peak inside a window around the prescribed crossing, divides its frequency by the order, and takes the median of the resulting frequencies. At least three estimates must lie within 1% of the crossing frequency from that median. This checks local movement. It cannot identify an unknown string from scratch or provide a calibrated fundamental. String inharmonicity, unrelated peaks and transient interference can bias the results.

In `tracks.csv`, each row represents the center of a 120 ms window sampled every 10 ms. The last column records the partial order and inferred base frequency for each candidate. Individual candidates can disagree. Display and replay columns are nearest samples at that time. In `crossings.csv`, each crossing is the first of three consecutive samples beyond the threshold in the specified direction and within 10% of it. The acoustic, display and replay series are evaluated on their own grids of 10, 25 and about 23.83 ms. Positive differences indicate later crossing than the 120 ms acoustic estimate. Empty fields mean no such crossing in the specified window. The 100 and 160 ms acoustic estimates test window sensitivity. Sub-frame digits aid reproduction only. Recording offsets, smoothing, note holds, blanks, input processing and re-attacks can all affect the apparent differences.

## Observations

- Clip 87 crosses 82 Hz on the way up at about 18.91 s and on the way down at 24.38 s. The corresponding screen times are about 19.26 and 24.49 s. At 244 Hz the falling event at 145.84 s has the larger delay. There is no consistent directional explanation across these examples.
- Clip 86 crosses 108 Hz near 99.80 s. At 100.00 s, partials 3, 4, 6, 7 and 8 give 108.78 to 108.92 Hz. The display reads 106.79 Hz and both replays report 106.86 Hz. None crosses 108 Hz by 100.50 s. Interference and a later renewed signal prevent measuring this as a single continuous delay.
- The rapid drop at 7.60 s in clip 86 includes a screen gap before the next active indication. Its apparent delay includes that gap. The exact v0.0.7 and v0.0.8 threshold outcomes agree for all eight selected events, even where their instantaneous readings differ.

## Diagnostic loop excerpt

`86-loop.csv` is a separate v0.0.8 trace logged immediately before the frequency return in `MonoEngine::stepQuadraturePitchLoop` in a temporary offline build. The full 86 replay output matched the uninstrumented CSV byte for byte. Targets can change in this interval. At sample 4815096 with A2 (110 Hz) as the reference, the candidate was 109.228 Hz and the fused input reached −14.00 cents, but the filtered state moved from −50.03 to −50.02 cents. Three PLL tracks were active. The peg slew and catch-up states remained inactive. This isolates a post-selection tracking failure in the replay. The recording alone cannot establish which internal state caused the UI result on the phone.
