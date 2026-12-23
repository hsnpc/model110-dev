# Recorded movements and the interval after tuning

[Main report](../README.md) · [Interactive traces](../index.html) · [All cases](cases.csv) · [94 departure cases](departure-ledger.csv) · [Outcomes by recording](by-recording.csv)

## What a departure means

There are 12 recordings from each of eight families. Each recording receives a slow change, a fast change, a pause, a reversal and a change through an amplitude minimum. Standard, Pro Strong and Basic give 15 trials per source. The tuning shifts span half a cent to 20 cents in magnitude. The intended trajectory follows the original performance at the time-warped position plus the imposed movement. The fixed reference uses the same archived untreated recording estimate in both versions. The off-grid input and A4 setting are distinct. The recording labels and rounding to a semitone supply no ground truth for the motion.

The [primary clock](fixed-time.csv) starts 100 ms and ends 600 ms after the imposed change. The tolerance is the smaller of one cent and one quarter of the magnitude of the imposed change. A half-cent movement thus has a 0.125-cent tolerance.

- Arrival requires three consecutive valid in-band readings. After arrival, there must be room for three more consecutive valid readings to count as eligible.
- A departure requires three consecutive valid misses after arrival. Missing output is counted separately and interrupts a run. A deviation from the tuning band can happen while the displayed note remains correct.
- Terminal agreement requires all three final readings inside the tolerance. A strict hold additionally requires at least 90% of scheduled readings inside. Both use the full 1,440 trials. Long-term stability outside the observation window remains unknown.
- Validity uses the historical 50-cent support limits for both output and guide. The [stream table](streams.csv) checks every callback and control for equal times, detection, target, level, clarity and harmonic tracks. It includes 1,440 recorded movements, 540 generated movements and 792 controls.

## Results

| Fixed measure | Dev7 | Dev8 |
|---|---:|---:|
| Arrivals | 856 | 856 |
| Eligible follow-ups | 811 | 811 |
| Departures | 94 | 91 |
| Departures with three misses over one cent | 42 | 39 |
| Departures with three misses over five cents | 5 | 5 |
| Over one cent with incomplete terminal recovery | 26 | 23 |
| Terminal agreement | 742 | 750 |
| Strict holds | 242 | 244 |
| Five-cent holds | 879 | 879 |
| Valid readings | 25,504 | 25,504 |
| Readings over five cents | 3,633 | 3,633 |

See the [family](by-family.csv), [mode](by-mode.csv), [path](by-path.csv), [cohort](persistence.csv) and [changed cases](deltas.csv) tables. The paired departure rate fell from 11.59% to 11.22%, a 0.37 percentage point decrease or 3.19% relative. All three improvements come from a single bass recorder G4 recording at 48 kHz, with a five-cent downward change. Pro Strong improved on slow and pause. Basic improved on pause. Standard remained at 32 departures out of 275 eligible. The original 28 recordings and 48 distinct recording-and-path combinations still each have at least one failing configuration. No independent-instrument claim follows from the three changes.

All 32 modified [readings](frames.csv) in eight streams moved closer to the fixed guide. The generated controls retained 531 arrivals, one departure and 341 strict holds among 540 moves. The [alternate same-version dry reference](summary.csv) gave 93 to 90 departures. Its reference path is recalculated per build. The historical independent spectral track has no support at the changed times and stays at 156 departures out of 318 eligible. Counts across references cannot be combined.

## Did the correction persist?

In the paused Strong example, the absolute error at 339 ms fell from 1.32 to 0.87 cents. That interrupts a run of three misses. At 553 and 577 ms, errors fell from 3.49 and 4.16 to 0.03 and 0.29 cents. The next reading at 600.92 ms was still 1.62 cents from the paired guide, down from 3.48. The artifact of ending a test just before that reading matters.

| Last time considered | Eligible | Departures, dev7 to dev8 | Terminal agreement, dev7 to dev8 |
|---|---:|---:|---:|
| 450 ms | 653 | 80 → 77 | 655 → 655 |
| 550 ms | 787 | 90 → 87 | 711 → 711 |
| 575 ms | 802 | 92 → 89 | 733 → 741 |
| 600 ms | 811 | 94 → 91 | 742 → 750 |
| 610 ms | 813 | 100 → 92 | 741 → 741 |
| 620 ms | 819 | 101 → 93 | 747 → 747 |
| 640 ms | 826 | 108 → 100 | 496 → 496 |

The [12 endpoints](endpoints.csv) share the original stimulus. Different durations admit different arrivals. Compare the engines within each row only. No new departure appears at any endpoint. The gain in final-three agreement appears only at 575, 585, 595 and 600 ms. The last observed time depends on alignment. The final rows include less support near the recording boundary. The [persistence sweep](sensitivity.csv) shows unchanged departures at two, four and five consecutive misses under the strict tolerance. With four, both have 77 out of 805. The [individual run lengths](run-lengths.csv) use the original arrival times.

The [tail checks](tail-checks.csv) extended all eight changed streams one more real callback, without any padding. The maximum absolute step immediately after the final correction decreased from 1.16 to 0.74 cents. The [entire local trace](tail-frames.csv) shows the last two observed callbacks no longer differ. On the [150 synthetic continuations](continuations.csv) of the bass recorder and muted trumpet, we used hold, up, down, decay and mute. Post-boundary error and maximum step metrics agree. These are modeled continuations of the recordings, with a fixed fitted carrier. They cannot replace an actual longer recording.

## Independent acoustic estimate

The [acoustic fit](acoustic.csv) estimates the fundamental from the exact moving PCM using a Hann-weighted least-squares sinusoid over the interval ending at each corrected callback. It scans ±60 cents around the source label before local refinement. It does not take a tuner reading as its initial estimate. The bass recorder has an unusually strong fundamental. All 128 fits explain at least 97.9% of the weighted energy. The overlapping fits share the same 32 readings, including paired modes. A good fit alone does not establish the instantaneous intended pitch.

| Window | Dev7 mean absolute error | Dev8 mean absolute error | Closer readings |
|---|---:|---:|---:|
| 24 ms | 4.69 c | 3.36 c | 16/32 |
| 48 ms | 3.88 c | 2.53 c | 16/32 |
| 72 ms | 4.88 c | 2.50 c | 32/32 |
| 96 ms | 5.18 c | 2.80 c | 32/32 |

The [stage comparison](acoustic-summary.csv) favors dev8 on all 16 middle readings at every duration. At entry and exit the two shorter windows favor dev7. The 48 ms exit error rose from 0.23 to 2.08 cents on average. The correction can lag a newly turning line even when it improves agreement with the slower reference. The [reset and block tests](reset.csv) check the active path independently of any score.

## Remaining errors

The five sustained excursions over five cents are on an alto recorder and a high violin. The [peak comparison](peaks.csv) uses the original dev7 arrival and peak indices and [multiple partials](orders.csv) to inspect the 91 persistent departures. At those positions 22 show agreement within one cent with the independent guide, 36 fall between one and five cents, 18 exceed five cents and 15 lack support. These values describe changes relative to a separate estimate, so they need not match a full run of three misses against the frozen guide. The primary paths already informed development, including the source previously marked reserved. The [additional recordings](../transfer/README.md) and [shifted starts](../response/README.md) test transfer.
