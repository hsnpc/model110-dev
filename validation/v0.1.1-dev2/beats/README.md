# Beating strings and strobe continuity

[Signal design](../../../tests/v0.1.1-dev1/beats/README.md) · [Paired comparisons](compare.csv) · [Stationary minima](stationary.csv) · [Native audit](audit.csv) · [Strobe speed simulation](strobe-js.csv) · [Reproduction](../../../tests/v0.1.1-dev2/README.md)

The same 880 waveforms were replayed in Pro Standard, Pro Strong and Basic. All 2,640 final-build streams were rendered again. The 207,120 callbacks have identical timestamps, detection flags, targets and all retained native harmonic values in both versions. Changes are confined to 108 MONO frequency values across 29 streams. The single-string movements account for 93 readings and coordinated changes for the other 15. The compact [hexadecimal delta](pitch-delta.csv) restores the exact final-build readings from the dev1 traces. The replay checker reconstituted all streams and matched their digests.

## Stationary beats

Every reading on the 792 stationary controls is unchanged, including 132 solitary tones. Over the full 900 ms watch window, 37 of the 660 non-moving groups still have three successive readings more than five cents beyond the actual string span. A narrower watch from 70 ms before through 240 ms after the designated minimum finds 30 events in 655 eligible trials. Eligibility requires a prior lock and a stable solitary control. One event has equal amplitude and decay, nine have unequal levels and 20 have unequal decay. No eligible group went blank for three consecutive observations in the event window.

The comparison protects existing behavior. It does not resolve the 37 historical false excursions. The [individual counts](../../v0.1.1-dev1/beats/README.md) retain the five trials excluded from the narrower comparison.

## Moving strings

After the last motion, a hold needs at least 90% of scheduled readings in the band, including the last three. Strict tolerance is the smaller of one cent and one quarter of the movement. The final window starts at 100 ms and ends at 600 ms. A matched comparison subtracts the stationary trace from the moving signal.

| Metric | Trials | dev1 | dev2 |
|---|---:|---:|---:|
| One string, strict hold | 264 | 145 | 157 |
| One string, ±5 cents | 264 | 210 | 216 |
| Coordinated strings, strict center hold | 924 | 107 | 107 |
| Coordinated strings, center ±5 cents | 924 | 306 | 306 |
| Coordinated strings, matched ±5 cents | 924 | 466 | 466 |
| Coordinated strings, component span ±5 cents | 924 | 641 | 641 |
| One moving partner or changing spacing, span ±5 cents | 660 | 600 | 600 |

The solitary control gains are genuine improvements on the imposed trajectory. Neither the coordinated groups nor the ambiguous groups demonstrate a gain in settling. Different strings can be perceptually legitimate MONO destinations.

## Native phase and displayed motion

The [native harmonic report](strobe-summary.csv) and its trial-level rows match dev1. This includes existing gaps and large phase residuals. A missing harmonic can still fall back to the main cents reading in the display. To measure this effect separately, a [Node harness](../../../tests/v0.1.1-dev2/strobe.cjs) extracts the strobe integration from the packaged app.js. It applies a modeled display clock at 60 and 120 Hz to the 29 changed native streams. It compares ring velocity above a difference of 0.000001 bars per second with an active display, direct callback delivery and Pro precision set to 0.1 cent.

In this sample the first ring, the visible Basic rings and the coordinated strings produced identical speeds. On Pro solo movements, upper rings differed in 60 updates at 60 Hz and 56 updates at 120 Hz, counting both modes. At each refresh rate 44 changes occurred while tracking had resumed and smoothing still retained a previous fallback. The largest absolute difference was 4.296 bars per second. These are modeled integration values. This test cannot establish visibility, dropped frames, screen phase or timing on an Android device.
