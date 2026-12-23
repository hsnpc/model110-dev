# 0.1.1-dev9 · evaluation plan

[Engineering decisions](DEVELOPMENT.md) · [Measurements](../../validation/v0.1.1-dev9/README.md)

## Study order

1. Extend the dev8 tests before editing the app. Keep the old scores on a frozen clock. Add paired inspection of the pitch before and after final correction, two direction clocks, neighboring starting positions, agreed upper partials, and false turns at beat minima.
2. Reproduce the 91 departures and classify them by duration, acoustic evidence, final recovery and recording. Check the 23 sustained errors over one cent that also fail the final three readings, including five cases over five cents. Score support before optimizing an error count.
3. Test the carrier exit and the early plateau decision independently. Include the C♯5 ocarina and C6 chromatic harmonica, their other recordings, unfamiliar timbres, a wider range of pauses and synthetic partial disagreements.
4. Examine weak fundamentals during recovery. Limit adjustments to a verified direction and retain the existing protection at actual attacks. Avoid a global change in filter lag or correction lifetime.
5. Compare the locked candidate on every instrument family and profile. Include dry controls, detuned and mirrored paths, nonstandard A4 references, range boundaries, private field positions, stationary interference and beat-only controls. Report all direction changes and missed observations separately.
6. Package only the Android project in AppOnly. Retain version code 19 and the public history entry for 0.1.0. Keep this development record, test programs and validation results in the separate Dev archive.

## Evaluation criteria

Aim for 85 or fewer departures, 35 or fewer consecutive over-one-cent failures, 20 or fewer with incomplete recovery, and fewer large departures. Protect the 856 arrivals and 244 holds. The focused goals are at most 33 brief excursions and no added late first crossings. These are targets for evaluation. Keep the existing thresholds, eligibility rules and acoustic references even when a target is missed. Repeated profiles on one recording must remain identifiable. A gain confined to one recording cannot establish broader transfer.
