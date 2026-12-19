# Independent string references

These references use recorded sound alone, without tuner output or assumed string order. They form a diagnostic sample, not a full count of plucks. Time zero is the first decoded sample. When comparing with screen activity, account for audio start timestamps and unknown recorder latency.

Use 48 kHz mono float32 little-endian PCM. Name the streams from 1000032541.mp4 and 1000032584.mp4 as 41.f32 and 84.f32 respectively. With NumPy and SciPy installed, run in this directory, replacing PARENT with the folder containing those files.

~~~sh
python3 onset_candidates.py PARENT
python3 anchor_fit.py PARENT
~~~

The first script finds possible onsets using broadband level changes and positive spectral flux. Its candidate rows can refer to the same event more than once, a change in resonance, or noise. They are **not** pluck labels. Most selected times follow the leading edge of a broadband change sampled at 5 ms intervals. Timing is approximate even when reported to three decimals.

The second script contains the fixed, manually reviewed onset and spacing suggestions from spectral inspection. To remeasure the approximate root, it starts 30 ms after the attack, uses a Hann window of 420, 300 or 210 ms depending on register, interpolates spectral peaks, and fits partial ratios with a bounded stretch term. In the upper range it prefers the first partial when sufficiently strong. The evidence column gives matching spectral frequencies in Hz and levels relative to the largest spectral peak in that window. Other resonating strings can also contribute to the listed lines. Numbers after the decimal point help reproduce the scoring, and do not establish that degree of accuracy.

Use only high-confidence rows for coarse (e.g., 50-cent) pitch comparisons. These rows require a compatible harmonic series and no manual ambiguity flag. Rows labeled review include uncertain events, octave ambiguity, strong overlap, or sparse partials. Many of the first concert-harp bass attacks could not be assigned confidently and should not be counted as known misses. Even high-confidence labels are acoustic estimates from a recording with unknown processing, not an independent pickup, string identity, calibrated pitch, or a target under equal temperament. Multiple hits may be from the same string.

## Optical strobe measurements

To reproduce the motion estimates, place the 40 fps grayscale screen crops (41.gray and 84.gray), the corresponding PCM files and the v0.0.8 replay CSVs (41.8.csv, 84.8.csv) in the same input folder. The first argument to strobe.py is this folder. Each replay file starts with a single header. Its first three fields contain processed samples, tracking flag and Hz respectively.

~~~sh
for n in 41 84; do
  ffmpeg -i "10000325${n}.mp4" -an -vf "fps=40,crop=960:608:60:480,format=yuv420p,extractplanes=y,scale=480:304:flags=bilinear" -f rawvideo "${n}.gray"
done
python3 strobe.py PARENT
~~~

The 1f estimate tracks the spatial phase of the outer strobe stripe pattern through a 160 by 7 pixel central strip. A positive number indicates rightward movement. Contrast is the magnitude of the spatial Fourier coefficient, in 8-bit luma units. The resulting rate is in pattern periods per second, not cents or physical beats per second. We average eight successive 25 ms phase increments per bin. The estimate is vulnerable to dropped frames, low contrast and phase wrapping. The nine selected intervals are spot checks, not a complete strobe test. Very brief reversals can be missed. No internal harmonic phase, tuning peg movement or beat source can be inferred from this measurement alone.

Each stream starts at its own decoded zero in this supplement. The column for a recorded acoustic line uses a 200 ms Hann projection before level averaging, and can refer to a higher partial in the concert-harp clip. The level is relative to a unit-amplitude sine in the downmixed file. It cannot establish that amplitude fluctuations are genuine beats rather than decay or other modulation. The last columns report a separate offline v0.0.8 replay, including for clip 41 whose actual screen recorded v0.0.5. The recordings and original app microphone signals need not match. The replay values are for context only and are not used for the motion estimates or acoustic labels.
