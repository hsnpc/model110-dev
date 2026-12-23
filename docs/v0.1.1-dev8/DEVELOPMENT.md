# 0.1.1-dev8 MONO response and settling

[Validation](../../validation/v0.1.1-dev8/README.md) · [Replay](../../tests/v0.1.1-dev8/README.md) · [Plan](PLAN.md)

## Starting point

The fixed dev7 guide yielded 94 departures among 811 eligible long turns. They came from 28 recordings. Of those departures, 51 had already recovered for the last three readings. Of the other 43, 26 also had three misses above one cent. Those 26 were the main investigation group. The [pre-change observer](../../validation/v0.1.1-dev8/baseline/README.md) captures the internal pitch evidence without changing any published measurement.

The change is local to the MONO output in app/src/main/cpp/mono. It adds a small per-note record to mono_engine.hpp, clears it in resetNoteLoopOnly in mono_engine.cpp and revises settling.cpp. There is no allocation or asynchronous work in the added path. The changes leave the HMM candidate set, acquisition thresholds, gain, strobe demodulators, filter history, POLY and UI behavior in place. The visible label and Gradle name advance to 0.1.1-dev8. Version code stays at 19. The only release entry remains 0.1.0.

## Deciding whether motion stopped

A strong fundamental can flatten for part of a hop during a reversal or at a vibrato crest. The early shortcut from followCarrier to followPlateau had compared two fits of the fundamental. It now also looks at the second and third harmonics over the recent half window. Both must be present above the current gate. Both frequency offsets normally have to agree with the root to within one cent. A steady fundamental permits one of those two to disagree. The full-window and half-window root spreads and the gap between the two offsets must each be less than 0.25 cents for this exception. The existing 0.75-cent check between windows stays in place for other inputs. A failed check leaves the ordinary bounded carrier path available. This condition is specific to taking the shortcut and introduces no note acquisition test.

The initial candidate (dev8-rc1) always required both harmonics to agree. A short harmonica reversal exposed a cost that was hard to see in aggregate. Two of 19,115 readings crossed five cents in the wrong direction, with no change in the final score. Shifting the callback grid on the same source delayed the midpoint crossing in 49 of 81 trials. The fundamental had already stabilized. The second harmonic disagreed by 1.77 cents, while the third differed by 0.95 cents. The final condition retains the ordinary motion checks and needs a second line in agreement even on a steady root. It restored all 81 output traces. The shifted results also informed this change and are not an independent estimate of its generality. See the [three-build comparison](../../validation/v0.1.1-dev8/safety/README.md).

The shifted harp example returns two moving readings to the dev6 values. The ocarina example recovers the earlier vibrato trajectory. The original saxophone response gain survives. Register, note, recording ID and instrument class are never used to identify these cases.

## Opposing evidence

The stackBrake path can use strong upper orders while a weak root and the filter disagree. When a measurable root points more than 1.5 cents in the opposite direction, the existing correction is limited to 0.9 cents instead of the full three. All earlier requirements on the upper orders remain active. This reduces isolated kicks in muted trumpet. The tradeoff is less instantaneous agreement with those upper orders when the root disagrees.

## Small residuals and bounded continuation

With no other active turn, the residual path looks for motion on an established note, outside onsets, re-pluck protection and the post-dip branch. It requires at least five fundamental cycles per hop, a strong phase lock near a crest, a guide within 1.5 cents of the current estimate and compatible signs of phase, guide and filter velocity.

- A decelerating root can get a small correction when three phase tracks agree, at least two are at crests and the two weak upper lines remain measurable. This term uses at most 65% of the smaller distance to the guide or root. It cannot initiate a large continuation.
- The existing sparseMotion path still needs leading partials in the previous window and one continuing lead. Only its accepted, non-onset correction can start a larger continuation. SparseRun records the callback position, target, accepted correction and age. The next callback must be contiguous and retain the same target.
- At most two consecutive follow-ups can use 80% of the phase offset, capped at four cents. Each requires a new root measurement, a compatible prior window and a stable short fit. When the run expires or the fit widens, a final reduction may apply if the full-window signal and phase still agree. That reduction is bounded by half the previous correction, 60% of the current phase offset and the live root offset. A reduced exit cannot extend the run. A fresh, independently confirmed movement can start another run.
- No last-known pitch substitutes for a live signal. A note reset clears the state. Chromatic margin and reference-dependent frequency bounds are checked before publishing. The [state checks](../../validation/v0.1.1-dev8/real/reset.csv) interrupt the actual corrected streams at three points and compare fresh output after reset.

## Alternatives and limits

A broader residual rule corrected one Standard through-beat loss but caused two new ones on the same recording in Strong and Basic. The last Basic error rose from about 0.47 to 6.15 cents. That experiment was discarded. Another variant could start a large movement from old upper evidence alone. With the reversed input and displaced callback boundaries, the number of strict holds fell from 20 to 19. Requiring a preceding successful movement restored the twentieth hold. A half-sized exit also limits the jump when fresh evidence weakens.

The three recovered departures are all on one bass-recorder source. The 3-reading measure depends on a small early correction. The later pair has stronger independent support. The [window comparison](../../validation/v0.1.1-dev8/real/acoustic-summary.csv) also shows that a 24 or 48 ms fit favors the prior engine at entry and exit. A general relaxation risks trading real movement against beat stability.

The extra harp level sweeps isolated weak-input and noise-floor decisions during decay. Raising levels also created large discrepancies on individual high notes. A separate pass should distinguish a weakening tracked note from weak acquisition, and check harmonic substitutions before changing the level thresholds. Large direction reversals on ocarina remain a separate lag problem.
