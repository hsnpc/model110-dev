# Native synthetic baseline, v0.0.8

The expanded test matrix was defined before applying a v0.0.9 engine change. It ran using the previously verified v0.0.8 archive SHA-256 `dd302304dc20616c23baaca094b760759f5d9786777c7689e53ec17d54115ec3` and headers from the extracted v0.0.8 app-only ZIP. The matrix contains 546 conditions and records all four native harmonic bands.

| Aggregate | Standard MIC | Strong MIC | Standard pickup | Strong pickup |
|---|---:|---:|---:|---:|
| Trials | 246 | 246 | 27 | 27 |
| Acquired within 500 ms | 241 | 241 | 27 | 27 |
| Late missing frames | 1 | 1 | 0 | 0 |
| Late outputs outside 50 cents | 153 | 39 | 0 | 0 |
| Late outputs outside 200 cents | 0 | 0 | 0 | 0 |
| Moving trials | 190 | 190 | 18 | 18 |
| Settled within 0.5 cent | 151 | 153 | 17 | 17 |
| Settled within 1 cent | 163 | 166 | 18 | 18 |
| Successful midpoint crossings | 165 | 165 | 18 | 18 |
| Midpoint delay median, successful cases (ms) | 91.0 | 91.0 | 126.75 | 126.75 |

Every MIC trial has 107 post-650-ms frames, so each MIC mode contributes 26,322 late observations. These aggregate metrics include single-source stationary/turning cases and ambiguous two-source midpoint-reference diagnostics. Do not interpret the pooled counts or medians as field recognition rates or absolute errors on real instruments.

Existing weak cases:

- Sparse E2 with 1f+2f and 97% amplitude modulation at 0.94 Hz experiences peak stationary deviations of 4.126 cents (Standard) and 7.171 cents (Strong). A2 under the same conditions reaches 0.343 and 9.432 cents. These are stationary carriers by construction.
- A2 with one surviving AM partial at 1.7 Hz reaches 1.340 and 1.145 cents of stationary error. Sparse and solo late ±3-cent moves often do not settle before the tone ends.
- A2 sparse with 0.94 Hz modulation and a +42-cent turn may remain more than 28 cents from the new pitch in Standard. The −105-cent ramp can fail to reach its midpoint. These are particularly difficult, low-evidence tuning motions.
- A physical two-source mix can produce large midpoint-reference deviations even on the correct constituent frequency. The plain midpoint metric should not be used to claim that a lock to one of the actual strings is an engine error.

The separate 32-condition successor/overlap baseline acquires the second note in 14/16 each mode and has no missing post-switch frames. On A2→D3 at a residual level of −9 dB, two turn directions produce 72 large error frames each in each mode. They are more than 200 cents from either physical note. This reproduces the common-divisor error class independently of pitch tracking lag. The new tracker must not introduce new cases of this class. Fixing these old ghosts requires separate candidate-selection work.

The `tests/motion9/synthetic/README.md` document describes stimuli and thresholds. Both reference and raw native measurements are included in the validation tables. 
