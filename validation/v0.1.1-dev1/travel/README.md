# Off-grid movement and matched inputs

[Plan](plan.csv) · [Hashes](hashes.csv) · [Movement trials](trials.csv) · [Summary](summary.csv) · [Matched route effects](routes.csv)

## Design

The panel takes 24 sources per family from the expanded bank. The 96 development and 96 reserved sources are disjoint by upstream SHA-256 and exclude the two historical recorded movement rosters. They can occur in the full detection bank. The plan favors underrepresented registers and then techniques. Each clip has one assigned combination of reference, detuning, movement, alignment, rate and requested profile. This is a balanced family sample with partially coupled parameters. It does not isolate every factor.

References are 390, 415, 432, 437.6, 440, 442, 463.3 and 490 Hz. Offsets include both sides of each 50-cent rounding boundary. Signed movements range from 0.5 through 118.7 cents. Time-warping the recording also changes the partials, envelope timing and noise. The renderer integrates a continuous playback ratio, low-pass filters before interpolation and checks the pre-motion output against a matched control. An acoustic dip is an imposed amplitude notch. Independent strings are tested [separately](../beats/README.md).

Each clip gets automatic MIC and one additional route. The target lock uses the nominal grid without the added detuning. The preset has three strings four semitones apart. Pickup uses the native pickup profile, unattenuated input, no MIC gain simulation and effective Standard suppression even if the requested mode column is basic or prostrong. Gate follows the requested mode. These are route-level comparisons. A gain or suppression effect cannot be attributed to pickup alone. Use the bank for matched MIC suppression comparisons.

## Endpoints

Each of the 384 source and route combinations gets a fixed control, a control with a notch, and five movements. The 2,688 streams produce 1,920 movement trials. The expected displacement is relative to that build's stationary output at the corresponding source time. The notch occurs at the same wall time before source-time interpolation. The two alignments can differ slightly during large moves. For the reversed path, the final leg moves from −1 to +1 of signed amplitude between 305 and 455 ms. Its halfway-to-goal reference is 417.5 ms.

A valid pair requires the control within 50 cents of nominal and the moved output within 50 cents of its moving grid. Strict tolerance is the smaller of one cent and a quarter of the requested travel. Holding requires at least 90% of scheduled observations and the last three within tolerance. Blanks and unavailable controls remain in the denominator. Supported counts control-only eligibility under the same coverage rule. The fixed windows are 100 to under 475 ms after the stop, or 100 to under 200 ms for late moves. The late window can have only four ticks. Do not pool these windows.

Arrival is the third consecutive acceptable reading after the stop, measured through the end of the excerpt, potentially beyond the hold window. Later loss is any subsequent triple failing the paired test, including control gaps. It does not establish a pitch reversal. Arrival median and p90 omit runs without arrival. Absolute and signed medians use only eligible pairs.

| Movement | Runs | Control sufficient | Three hits | Strict hold | ±5 cent hold | Median / p90 arrival in ms |
|---|---:|---:|---:|---:|---:|---:|
| Attack | 384 | 300 | 256 | 66 | 184 | 236 / 436 |
| Slow | 384 | 184 | 195 | 54 | 129 | 195 / 356 |
| Reverse | 384 | 282 | 172 | 35 | 136 | 267 / 441 |
| Dip | 384 | 268 | 174 | 43 | 159 | 236 / 405 |
| Late, shorter window | 384 | 181 | 92 | 38 | 103 | 114 / 182 |

Among the 1,536 regular trials, 797 arrived and 172 of those later lost the paired condition for three consecutive readings. Of 1,034 trials with adequate control coverage, 198 held strictly and 608 held within five cents. On the regular reserved subset, the corresponding counts are 513, 89 and 294.

In the 256 regular trials per route, ±5 cent holds changed from 111 on automatic MIC to 75 on locked target, 113 to 95 on preset and 99 to 115 on pickup. Check the paired support counts before interpreting these differences. On the 172 pairs with control coverage on both auto and pickup, 10 holds were lost and nine gained. Changes in eligibility account for much of the apparent pickup advantage. The manual and preset routes can also legitimately prioritize a target beyond which a moving source no longer belongs to that string.
