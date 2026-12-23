# Reconstructing the dev5 departures

[Main report](../README.md) · [Baseline measurements](summary.csv) · [Selected frames](peaks.csv) · [Observer](../../../tests/v0.1.1-dev6/trace.py)

The input manifest and results identify the original case, trajectory, mode and exact callback times. The 107 departures are the recorded subset scored on the frozen reference. The generated subset and other guides have separate denominators. The same recording can appear under several trajectories and settings.

The instrumented host build writes extra filter, phase and amplitude observations to a side channel. The public measurements are checked against the normal replay. The compressed table contains numeric observations. It includes both changed trajectories and their matched controls. The partial measurement tables compare evidence at the same time across windows. A low-confidence or absent estimate does not constitute proof of a wrong note.

The dev5 native hashes are recorded in [the earlier inventory](../../v0.1.1-dev5/build/native.sha256). The [motion identities](../safety/baseline.csv) and [paired bank hashes](../bank/paired-hashes.csv) provide additional safeguards. Old score windows remain fixed for the main comparison.
