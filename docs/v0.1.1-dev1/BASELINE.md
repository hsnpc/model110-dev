# Instrument Tuner 110 · 0.1.1-dev1

[Evidence](../../validation/v0.1.1-dev1/README.md) · [Replay](../../tests/v0.1.1-dev1/README.md) · [Native onset explorer](../../validation/v0.1.1-dev1/index.html)

## Decision

Use the closed-test 0.1.0 r3 source as the baseline for the next MONO experiments. Keep versionCode 19 and set versionName to 0.1.1-dev1. The About pill displays v0.1.1-dev1. The only history line remains the original 0.1.0 closed-test announcement in each language. No public release or Play upload is intended.

The app contains no DSP intervention, response mode, additional instrumentation, logging or POLY work. The native sources and settings are identical to the baseline. The host test kit can inspect internal decisions using temporary instrumented copies only after confirming exact output equivalence. All private media, the expanded audio bank, generated PCM, native binaries and Android build outputs stay outside both deliverables.

## What to test next

1. **Separate candidate error from output lag.** Start with the hand chime reversal. In the short panel, 615 positions have a close candidate and a published error above five cents. Re-pluck clipping changed the observation at 158 of them. Test limiting repeated arming when sustained directional evidence agrees across reliable partials. A real re-strike must still regain protection. Run an isolated change before combining with any settling rule. The three harmonica holds lost since 0.0.17 are within 0.01 cent of the cutoff. Keep the cutoff fixed.
2. **Verify settling after genuine movement.** Split the 502 late or interrupted holds from the 115 that arrive and end outside tolerance. Report valid reference coverage and uninterrupted suffix times alongside strict, one-cent and five-cent holds. A low-amplitude beat valley alone is insufficient evidence of a turn. Test unequal amplitudes and unequal decay explicitly. The 20th chromaharp turn retains a consistent shortfall across supported anchor shifts. Turn 19 shows how a historical label can overstate error. Keep the recording as one example among all families.
3. **Test decay and legitimate note changes together.** At the 439 selected upper readings, the HMM winner was already high. Separate initial third and fourth partial mistakes from transfers to twice the root after prior tracking. Only 14 of 224 second-order errors following a lock missed the three-way precheck solely on clarity. A blanket threshold change offers little coverage. Examine lower-candidate survival before selection, harmonic evidence and support in the recent track. Recheck real upper arrivals and octave leaps on every change.
4. **Test acquisition independently.** Matched levels show a different tradeoff between initial C7–C8 sensitivity and later errors. Test onset-specific evidence and release behavior separately. Check the 86 clips with supported gaps for earlier lock loss. Keep the original low register and shifted C0 tests in the same comparison. Track both Standard and Strong so one setting cannot hide a regression in the other.

## Comparison rules

Use identical input digests, rates, profiles and start positions per pair. Preserve native onset, rotated offsets and difficult sources separately. Use per-family and per-register outcomes, summarize by underlying recording and inspect gains and losses on the same key. Keep the reserved motion sources separate from the development subset. Report reference coverage when a candidate changes the control trace. Unvoiced output cannot pass a stability check merely by eliminating a bad observation.

Review quiet-note acquisition, first-lock p50 and p90, continuous pitch motion, late holds, upper events, true incoming notes, beat excursions and ring continuity before promotion. A change that reduces noise by dropping playable notes conflicts with the project priorities. Optimize unnecessary work after confirming comparable musical outcomes. The measurements describe the host build. A phone replay and an instrument check remain separate release work.
