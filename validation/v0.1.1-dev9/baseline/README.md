# Frozen dev8 baseline

[Comparison](../real/README.md) · [Test guide](../../../tests/v0.1.1-dev9/README.md)

Before the first engine edit the comparison verified 2,772 archived input and native trace identities and reproduced [91 departures](ledger.csv) on the 811 eligible trials. The [priority subset](persistence.csv) has 23 errors over one cent that still lack final recovery, including all five over five cents. The [case table](cases.csv) includes the raw per-guide counts.

The temporary [strobe observer](../../../tests/v0.1.1-dev9/trace.py) replays each affected input and its matched control, 154 distinct streams and 6,483 observations. Each public output digest must match the uninstrumented build. The compressed [trace](observer.csv.gz) includes phase support, pre-gate motion, fusion, filtered pitch, velocity and evidence for eight partials. These fields were never added to the app.

A second [observer](../../../tests/v0.1.1-dev9/survey.py) captures the pitch immediately before and after the final turn correction. The [path flags](paths.csv) show 12 departures with changed readings between arrival and the endpoint. Six have changes within two callbacks of departure. The local substitution of the uncorrected reading still yields all 91 departures. “Missing” here means the turn-support flag was absent on at least one nearby callback. It does not count a missing note.

The [two-leg harmonica baseline](reeds-summary.csv) separately reproduces ten late first crossings on a single C6 recording. For detection, raw ocarina offsets, reversal timing, and the transfer panels, see the dev8 columns in the respective paired reports.
