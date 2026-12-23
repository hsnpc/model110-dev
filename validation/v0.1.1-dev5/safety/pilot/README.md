# First candidate diagnostic

This candidate was retired. The [final comparison](../README.md) uses a separate full capture. All dev5 columns in this directory describe the first candidate. Both runs used the same dev4 reference.

All original beat scores matched across 2,640 native streams and the 99,900 scheduled observations. Nevertheless 117 pitches on 64 streams changed. Their four carriers ranged from 280 to 428 Hz. None of the 9,054 readings within 48 ms of scheduled fundamental opposition changed. Every altered pitch lay closer to the midpoint of the two outer components. Three also moved closer to the physical range.

A stricter step count showed a cost. The table counts adjacent voiced callbacks from the entire replay, including acquisition. A step residual subtracts the imposed change in the midpoint of the outer components in cents. This subtraction is zero on all fixed signals.

| Group | Adjacent pairs | Over one cent in dev4 | Over one cent in first candidate | Added | Removed | Over five cents in both |
|---|---:|---:|---:|---:|---:|---:|
| Fixed | 48,015 | 4,899 | 4,902 | 4 | 1 | 1,056 |
| Moving | 112,057 | 24,899 | 24,917 | 19 | 1 | 8,037 |

The fixed additions occurred at 529 ms on seed 13 and at 491 ms on seed 32, before the historical 610–1,510 ms interval. The fixed count in that interval stayed at 2,209 over one cent. The three additional moving steps within the historical interval were also below five cents.

[Stage replays](beats/ablation.csv) cover all 64 changed traces. The expiry and entry build AD reproduced dev4 in all 64. The partial balancing build B reproduced the candidate in all 64. The [sensitivity calculation](beats/sensitivity.csv) limits only the 117 known output deltas and examines the 190 adjacent steps touching those readings. It predicts that a 0.65-cent limit could remove the added one-cent steps on fixed signals, but absolute step motion would still rise from 49.92 to 58.55 cents on the 52 affected fixed pairs. This is an offline calculation. A live limit could change which pitches pass boundary checks. The selected revision tightened the evidence needed for intervention.

[Full step counts](beats/adjacent.csv) · [Affected steps](beats/steps.csv) · [Affected readings](beats/deviations.csv) · [Per-stream outputs](beats/streams.csv) · [Original scores](beats/summary.csv) · [Stationary controls](beats/stationary.csv) · [Core archives](cores.csv)
