# Three performances on the native engine

[Replay guide](../../../tests/release18/README.md) · [Source annotation and initial study](../../../tests/release18/prestudy/PLAN.md) · [v017 controls](../../v017/field/README.md)

The original 48 kHz mono decodes matched the archived checksums. Each recording runs from the beginning at nine independent input alignments between 0 and 2,048 samples in three microphone modes. A4 is 440 Hz. Input uses 256-sample blocks, the historical gain simulation and a 1,144-sample hop. The 81 paired [traces](streams.csv) yield 405,906 hops per build. Rolls of the same soundtrack are correlated. These results measure native output. They exclude Android scheduling and the displayed pixels.

The v017 streams restore from previously archived data. The new engine uses the 5888c3fc core from [build.json](../build/build.json). The sparse changes archive stores indices and complete replacement rows, allowing verification of all ten numeric columns. The videos and PCM are excluded.

## Controlled scoring of a real performance

All scores in this table are identical in v0.0.17 and v0.0.18. All 51 [protection checks](protections.csv) pass. Each row is scored separately. Some rows overlap.

| Measure | Trials per setting | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|---:|
| [Piano](piano.csv), C6 to B6 scale | 216 | 186 | 206 | 206 |
| Piano, C7 to C8 scale | 234 | 112 | 138 | 138 |
| [Clear kalimba attacks](attacks.csv) | 630 | 607 | 607 | 607 |
| [Chromaharp midpoint](tuning.csv), timely | 225 | 167 | 157 | 161 |
| [Chromaharp endpoint](endpoints-summary.csv), held | 117 | 65 | 62 | 63 |
| Three consecutive endpoint matches | 117 | 71 | 71 | 70 |
| At the center, within expanded order range | 117 | 97 | 94 | 95 |

For 25 annotated turns, a timely midpoint requires three readings starting from zero to just under 500 ms after the reference crossing. Thirteen turns have sufficient source support near the end. The held endpoint requires at least 75% of the full final 300 ms grid to be usable and within five cents. It succeeds 190 times in 351 attempts. A brief arrival occurs 22 more times. The [trial table](endpoints.csv) retains failures and missing output. The center diagnostic counts one central sample within the range spanned by consistent partials plus the guide, extended by five cents at each end. Its 286 matches on 351 repeats use a wider target and much less time coverage. They cannot be counted as sustained tuning successes.

The [guide comparison](trajectory.csv) and [fixed tail windows](tails.csv) retain the prior limits. Natural string stretch and other vibrating strings make a precise reference especially difficult. The existing real tuning movements do not show a measurable gain here.

## Changes outside those outcomes

The [difference table](differences.csv) isolates all changed readings on the chromaharp in Standard. Twenty displayed pitch values differ. Seven [large reassignments](transitions.csv) belong to five alignments of one short passage around 10 s, before the annotated tuning movements. They change from 1,485 Hz to 494.06–495.00 Hz. The remaining changes in pitch are below one cent. No voiced frame becomes blank. Both the piano and kalimba retain their complete streams, including all six late A4 recoveries in the [prior field study](../../v017/field/recoveries.csv).

[Measured lines](lines.csv) are from causal Hann windows of 100 and 160 ms ending at the recorded input sample minus the alignment pad. They use parabolic interpolation of log magnitude around the largest peak within 18 Hz of each expected order. They report the peak relative to the strongest FFT bin. This local search is conditional on the tested candidate. At the changed chromaharp readings, peaks at 988.64–989.17, 1,484.65–1,485.19 and 1,979.70–1,983.14 Hz are consistent with the lower series. The peak near the first order wanders between 490.56 and 510.01 Hz. This supports reviewing the series assignment but does not establish cent-level truth or seven independent recoveries.

The final four spectral rows examine one kalimba position in two modes and two window lengths. The [earlier build](../experiments/pre-field.csv) lost this reading. The strongest peak is 437.74–437.91 Hz. Both final Strong profiles preserve the v017 reading of 438.878 Hz.

The [harmonic output](strobe.csv) and [changed orders](harmonics_changed.csv) check the inputs to the strobe. There is no screen capture of the new build in this study.
