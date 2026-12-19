# Chromaharp tuning recording 1000032588

These acoustic checks use no tuner or UI data. They describe pitch and amplitude in the recording, not the physical string identity, the instant a tuning key turned or the signal received by the app. Multiple attacks can involve the same string.

Run `python reference.py ../88.f32` in this directory with NumPy and SciPy installed. Input is mono little-endian float32 PCM decoded at 48 kHz without leading padding. The video timestamps add the 60.5 ms audio stream offset to PCM time. This aligns the presentation clocks but cannot remove recording path latency. Centered 180 ms Hann windows blur short events. The 20 ms grid used in two tables does not imply 20 ms measurement accuracy.

## Fine steps

`fine.csv` follows four strong lines near 710, 853, 1142 and 1583 Hz, interpreted as partials 5, 6, 8 and 11. For each line the baseline is its own median frequency at PCM 185.00–185.50 s. A row reports the median of the changes in cents from those baselines if at least two lines are present. Comparing a partial to itself accommodates a stretched overtone series. Individual partials can shift differently with tension. These are relative estimates only.

| PCM interval (s) | Median change (cents) | 10th to 90th percentile (cents) |
| --- | ---: | ---: |
| 185.00–185.50 | 0.0 | −0.8 to 0.4 |
| 186.00–186.80 | 24.7 | 24.4 to 24.8 |
| 187.30–188.00 | 43.4 | 43.1 to 43.7 |
| 188.45–189.20 | 58.1 | 57.6 to 58.6 |

Between successive intervals the first samples above the halfway pitch occur at approximately 185.74, 187.14 and 188.28 s on the video clock. Compare detected Hz relative to the initial detected frequency, using 1200 × log2(current / initial). A displayed cents value relative to the nearest note can wrap during a move.

## Coarse pitch sweeps

`ramps.csv` samples hand-selected trajectories every 200 ms. Coarse guides from the audio bound the peak searches. Each requested partial uses its strongest nearby peak above −68 dBFS, discarding a persistent line near 273 Hz. Parabolic interpolation uses the logarithmic magnitude spectrum. If at least two of the first three partials are visible, the coarse estimate is the median of their frequencies divided by order. It can be biased by inharmonicity, overlaps, decay or rapid motion. Blanks mean insufficient evidence under this rule. The table is useful for large changes and octave checks only. The section names group pitches within this recording. They do not represent the full range of an instrument.

## Sustained sound and amplitude modulation

`sustain.csv` tracks levels at four fixed frequencies every 20 ms. A separate 3.5 s Hann spectrum starting at PCM 170.50 s gives peaks near 142.2, 862.6 and 1154.7 Hz and two components near 573.3 and 571.6 Hz. The latter separation of about 1.7 Hz is compatible with an amplitude cycle of about 0.59 s. The 573 Hz band has local troughs at video 171.40, 172.04, 172.62 and 173.20 s with prominence of 9.8, 9.1, 4.8 and 7.0 dB. This is a candidate for checking strobe or pitch stability during modulation of one partial. The cause of the modulation is unknown. The table gives prominence from peaks of the inverted dB trace with minimum 4 dB prominence and 200 ms spacing, including other events at the edges of the interval.
