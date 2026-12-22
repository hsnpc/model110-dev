# Experiment and revision ledger

[Timer and landing experiments](limits.csv) · [Direction experiments](../reversals/pilots.csv) · [Engineering note](../../../docs/v0.1.1-dev2/DEVELOPMENT.md)

The early ablations were host-only experiments on dev1. In separate builds, the timer assignment was set to zero, allowed only on expiry, or the old phase landing block was bypassed. The first two alternatives increased stationary beat errors. The third reduced strict arrivals. They did not ship. The later P7, P10 and P13 candidates retain that original tracking logic.

P10 was fully exercised as a candidate, then the off-grid checks found a release back to an older value on two recorder tones. P13 retains its initial proof of motion, tightens admission when only three directional steps are available and updates ongoing measurements near semitone edges or during continuing drift. The physical C0–C8 guards, reference grid and original note selection remain unchanged. P10.txt is the isolated earlier implementation used to check the amendment. It is never included by the Android sources.

## Why identical P10 streams can be reused

The [scope check](../../../tests/v0.1.1-dev2/verify_scope.py) verifies the hashes of all 93 app files after replacing the revised function with its P10 text, then compares the initial conditions line by line. Only the following situations can differ.

1. On first use, P13 can reject a subset of P10 corrections. It adds no new first-use route.
2. During a correction it can update the published pitch differently, but continuation requires a previously published observation, the same target and exactly one elapsed hop.

A new P10 observation requires a minimum four-cent pitch change on a tracked target. A trial identical to dev1 in the full native pitch trace cannot have entered P10 correction. P13 therefore cannot first activate there either. This argument works for a fresh tuner or a trace starting at reset. It does not hold for matching summary scores or for one isolated frame. Where this reduction was used, the full input key and stream-level evidence are retained along with direct replays of affected trials. The shipped replay tools allow full P13 runs from scratch.

The original P10 host check ran alongside other workers. The single wall-clock budget overrun is kept in the concurrent logs. Final source and runtime checks use the P13 archive and the original thresholds.
