# Instrument Tuner 110 · 0.1.1-dev13 validation plan

[Development record](DEVELOPMENT.md) · [Report](../../validation/v0.1.1-dev13/README.md) · [Replay](../../tests/v0.1.1-dev13/README.md)

## Questions to answer

1. Can an accepted MONO reading stay near the adjusted pitch when a line fades, the spectrum changes or a beat minimum masks part of a turn?
2. Does the correction move with actual pitch when otherwise identical notes are adjusted upward and downward? Does it mistake a level change for motion?
3. Can the tracker recover the dev11 response on repeated turns while retaining dev12's late stationary stability?
4. Does any change affect locking, note selection, strobe harmonics or coverage on held notes and transitions?

## Order of work

- Freeze dev11 and dev12 reference captures and compare stream hashes. Rescore their original 1,440 real and 540 generated adjustments. Keep both their per-version arrival times and a second comparison using dev12's clock.
- Identify all 78 dev12 departures, flag the 19 runs beyond 1 cent without a confirmed return, and separate an end reading beyond 1 cent from a late or incomplete return. Keep unchanged trials in the denominator. Retain the original five motion profiles, all three modes and all eight families.
- Extend the matched-sign motion tests. Pair opposite shifts at the same source position, including no-turn controls. Test new recordings, consecutive turns, pauses and amplitude-only changes. Count unsupported readings and examine weak, correct and reversed motion separately. Split upward and downward changes where common bias can cancel.
- Expand the stationary and moving interference probes. Vary which line is dominant, independently move each component, and test common motion. Inspect active, cancellation, release and late windows. Compare both small steps and large excursions.
- Prototype corrections after note selection. Check measured changes of the same partial across time before using a directional vote. Keep unreliable intervals on the existing fallback. Avoid per-instrument constants, special note names and equal-temperament snapping.
- Replay the selected candidate over every recording in the bank, all supplementary starts, all safety and motion panels and the available private recordings. Check code scope, reset and block independence, memory safety, version identity and source archive contents.

## Interpreting the evidence

A lower departure count is useful only with the same coverage. A reduction in one-cent runs can occur without a strict return. Keep the two counts separate. Report both added and prevented crossings, exact timings and the number of underlying recordings. A one-frame change can affect two adjacent step counts. The reference for a transformed recording can carry its own drift and tracking error.

The original 270 stationary inputs are a specific regression test. Additional stationary, moving and deep-interference panels can reveal costs the original tests miss. Retain those results even when a threshold count improves. The development label stays at version code 19. No store release or POLY work is part of this iteration.
