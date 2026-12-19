# MONO matched controls · weak fundamentals and upper attacks

[Reproduction and definitions](../../../tests/release13/controls/README.md) · [Paired changes](paired.csv) · [Summary](summary.csv) · [Trial manifest](v012/inputs.csv)

Every trial retained its sequence of correct, wrong and missing readings. The same sparse bass and upper-attack failures remain.

The panel isolates source history, the latest onset and the behavior of a fourth partial. Each build received 122 synthetic signals in two MIC suppression modes and a direct pickup subset of 44 per mode. The resulting 332 trials cover 19,870 whole-stream frames in each build. The scored portion is the half second following each designated event. Counts describe this deliberately difficult panel. They cannot estimate everyday accuracy.

## Guide acquisition and retention

A guide hit requires three consecutive readings within 50 cents. An endpoint requires the final three readings to match. The endpoint is especially useful for a growing fourth partial, since the root is already established before the swell. A single number means the count was unchanged. Arrows show v0.0.12 → v0.0.13.

| MIC scene | Trials per mode | Standard hits | Strong hits | Standard endpoints | Strong endpoints |
|---|---:|---:|---:|---:|---:|
| Weak 1f with several higher partials | 16 | 16 | 16 | 16 | 16 |
| One bass, orders 2 and 3 only | 16 | 5 | 6 | 5 | 6 |
| Separate 2f and 3f attacks | 16 | 10 | 2 | 9 | 2 |
| One bass, orders 4, 5 and 6 only | 16 | 0 | 0 | 0 | 0 |
| Separate 4f, 5f and 6f attacks | 16 | 8 | 8 | 8 | 8 |
| Growing fourth partial | 14 | 14 | 14 | 12 | 12 |
| New tone near 4f, old string ringing | 14 | 0 | 0 | 0 | 0 |
| New tone near 4f, old string damped | 14 | 6 | 6 | 6 | 6 |
| All MIC cases | 122 | 59 | 52 | 56 | 50 |

The sparse pairs share identical raw audio from the scored onset onward. Their guides differ because the pre-onset histories differ. The swelling-partial and upper-attack pair shares a decaying string but changes what happens at the onset. A pair passes only if both members meet the indicated criterion. A new high pitch after strong damping is a separate control.

| Route | Paired stimuli | Both acquired | Both retained at endpoint | Reserved subset hits |
|---|---:|---:|---:|---:|
| MIC Standard | 46 | 3 | 2 | 14 of 32 |
| MIC Strong | 46 | 0 | 0 | 13 of 32 |
| Pickup Standard | 12 | 4 | 2 | 8 of 11 |
| Pickup Strong | 12 | 4 | 2 | 8 of 11 |

The reserved inputs use separate root frequencies from the development examples. Both use the same mathematical signal families. The v0.0.12 observations were reviewed before running the candidate.

## Error checks

The late flags cover +200 to +500 ms and require a run of at least three hops. A rival lock follows the designated competing pitch. Any wrong run includes those locks as well as other wrong voiced pitches. Late blanks can occur on the same trial.

| Route | Hit count | Endpoint count | Late rival lock | Any late wrong run | Late blank run |
|---|---:|---:|---:|---:|---:|
| MIC Standard | 59 of 122 | 56 of 122 | 24 of 122 | 40 of 122 | 35 of 122 |
| MIC Strong | 52 of 122 | 50 of 122 | 22 of 122 | 40 of 122 | 45 of 122 |
| Pickup Standard | 32 of 44 | 30 of 44 | 7 of 44 | 12 of 44 | 5 of 44 |
| Pickup Strong | 32 of 44 | 30 of 44 | 6 of 44 | 11 of 44 | 5 of 44 |

## What the baseline exposes

- The weak-root series was acquired on all 16 MIC trials per mode, including the lowest 14.61 Hz source. Reducing the same problem to orders 4, 5 and 6 alone left every missing-root case unacquired. The distinction matters when suppressing false bass interpretations of ringing notes.
- With the previous string ringing, no independent 4f attack obtained three correct readings in either MIC mode. The root had been established on all 14. Rapidly damping the old string raised this to 6 of 14 in both modes. The damped variant was added before the candidate run, after observing baseline misses on all ringing examples.
- All 14 growing fourth partials per MIC mode scored an initial root hit. Two transferred to approximately 2f by the endpoint, leaving 12 retained roots. Checking only for promotion to 4f would miss both errors.

## Paired review

The [release capture](v013/capture.json) uses the core with SHA-256 `e9809a02febba03624dd0e953c66a45d12818683eab7c2f1bb25a945e649ed6e`. After the additional octave safeguard, all 19,870 frames matched the preceding candidate. The comparisons below use v0.0.12 as the reference.

Across both input routes, 218 captured frames differed in 16 trials. The scored class sequence changed in 0 trials. Acquisitions gained / lost were 0 / 0. Endpoints gained / lost were 0 / 0. Newly appearing late rival locks, wrong runs and blank runs numbered 0, 0 and 0.

Only the pitch frequency field changed, on staggered 4f, 5f and 6f MIC attacks. The largest difference between versions was 0.0392 cents. All 88 pickup streams reproduced their numerical traces exactly. Every acquisition time remained unchanged. These results support preservation on the tested controls. The sparse missing-root and ringing upper-attack failures remain open.

[Baseline groups](v012/groups.csv) · [Candidate groups](v013/groups.csv) · [Baseline sequences](v012/trials.csv) · [Candidate sequences](v013/trials.csv) · [Baseline pairs](v012/pairs.csv) · [Candidate pairs](v013/pairs.csv)
