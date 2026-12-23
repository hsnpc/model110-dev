# MONO follow-up turns and the end of correction

[Engineering record](DEVELOPMENT.md) · [Validation](../../validation/v0.1.1-dev11/README.md)

## Questions

1. Does the second adjustment still have the extra delay or recoil observed in dev10? Repeat the same input with opposite signed adjustments. Include early and late response time windows, different initial phases, quiet bass and more than one instrument.
2. Is a large change caused by the assisted estimate ending, an independent pitch change, the recording stopping or an actual change of note? Observe the output both at the historic boundary and after it. Keep skipped releases visible.
3. Can any of the remaining 84 recorded departures be prevented without delaying entry, losing an established ending, or introducing an error on a held tone? Revisit the 19 longer errors above one cent first. Distinguish an excursion from failure to settle at the end.
4. Does the adjustment preserve note choice, latency, strobe phase, thin high-register tones, extremely low notes and stable readings at beat minima? Include all eight recording families, earlier synthetic trials, new material, the private recordings available for replay and alignments across a full hop.

## Order of work

- Freeze the schedules, extend the repeated-turn, cancellation and transfer tests, then measure dev9 and dev10 with the same audio and clocks. Reuse immutable earlier manifests, recomputing primary scores and confirming ordinary streams by digest.
- Separate the existence of a valid estimate from its publication. Test alternate local phase evidence, bounded continuity while the note remains tracked and a controlled handoff back to the carrier. Do not feed this correction back into candidate selection.
- Keep any loss of arrivals, target changes, bad harmonics, or movement in a stationary beat visible in the report. Count a disappearing departure as an improvement only with a retained arrival and a sufficient evaluation window. Aim below 84, preferably 80 or fewer. Do not change the thresholds to reach that number.
- Recheck every instrument family on the exact native build from the source package. Report the distribution and the tradeoffs by test, including inputs outside the design sample. Use separate application and development archives.

The work concerns MONO. Keep the release version code, POLY path, UI behavior and closed-test history intact. Change the development label only.
