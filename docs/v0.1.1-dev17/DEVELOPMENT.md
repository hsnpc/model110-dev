# Instrument Tuner 110 · 0.1.1-dev17

24 December 2026 · Android · MONO · Development build A9

[Plan and original targets](PLAN.md) · [Paired results](../../validation/v0.1.1-dev17/README.md) · [Replay](../../tests/v0.1.1-dev17/README.md) · [Android patch](model110-dev17.patch)

## Scope and application

Apply the patch in the root of the dev16 app with `git apply --check`, then `git apply`. The full AppOnly archive already has the patch applied. Keep the companion devkit in its separate repository. The app version name and the About screen read 0.1.1-dev17. The development version code stays at 19. A release version, production signing and publication are separate decisions.

The only native changes are in mono/mono_engine.hpp and mono/settling.cpp. The cold entry point in MonoEngine::reconcileRoot still requires a supported, established chromatic microphone track, agreement on target, and no other pitch correction taking priority. The surrounding call site already rejects attack blanking, new plucks, semitone switches, post-dip and conflicting motion paths. The new operation affects the published MONO pitch. It never feeds a corrected value into the estimator, Kalman filter or the optical channels. The early clamped residual, pickup, fixed and preset targeting, POLY, JNI, analysis cadence and the four strobe channels retain the dev16 implementation.

## Why the display jumped

The uncorrected estimate can leave a measured fundamental while the quieter second partial pulls it in another direction. At the dev16 eight-cent cutoff the previous correction vanished in one hop. A simple gain taper reduced the largest event in some examples but lost valid arrivals and produced larger sustained errors in the pre-study. Raising that cutoff alone would leave the same problem at a different point.

The new RootRun records the previous sample boundary, target, signed measured gap and type of evidence. The old shared sparse structure stored the applied correction. A small residual can now have zero display weight while the next hop still has a real measurement to test. Reset clears this structure. An intervening hop, a target change or a sign reversal breaks continuation. Nothing in the structure contains the previous displayed frequency. The active method allocates no memory and adds no look-ahead.

### A · Reassess the fundamental on each continuing hop

1. At cold entry the absolute gap must be below 2 cents. Motion must oppose the gap with speed above 5 in the filter's velocity units. Both slope intervals, phase confidence, level, spectral candidate, second-partial separation, range and target checks still apply.
2. To cross the old boundary, the preceding signed gap must already be at least 5 cents in magnitude or the preceding fit must have been classed as dominant. The gap change must stay under 3 cents per hop. This cannot open a new track. Current fundamental slopes on the two intervals must still agree, with the long slope within 0.35 cent of the current candidate. A competing order at half the root level in either interval vetoes the correction.
3. Normally the first phase track must agree with the root within 0.35 cent in this branch. A coherent bend permits the phase to lead only within a bounded interval. Both orders must move together across the two fits, with matching slope changes and sufficient spread. The linear projection defines a bound only. The emitted value uses the measured residual clipped between the current phase and current slope, with reduced confidence on bends.
4. The earlier split-partial path and the wider continuation now share the same upper-partial confidence. Relative level through 0.30 permits full weight, decreasing to zero at 0.50. The split path blends that check in between absolute gaps of 3 and 5 cents. That continuity matters when a small change takes the gap across 8 cents in either direction. Loss of fresh support can still withdraw a correction. The code gives no unconditional maximum step guarantee.

### B · Suppress weak evidence at fine entry

When a new gap is below 0.5 cent and the local root offset is below 0.65 cent, compare the same second partial eight hops earlier. Check that the complete earlier fit is in the ring before reading it. If that estimate is usable and its travel opposes the gap or is zero, reduce confidence in a small correction. A change of at least 1 cent in that partial starts the gain ramp at 0.5 cent of correction. Otherwise it starts at 0.6. Both ramps reach full confidence over a further 0.4 cent. If this evidence is missing, the split fit is retained.

The unweighted correction must pass the old pitch margins first. A correction that rounds to the original double preserves split evidence. The final weighted value must pass the target and chromatic bounds again. There is no access to file identity, requested movement, retrospective peak, score tolerance or test reference. The constants were selected on the development bank and remain empirical.

## Alternatives, exclusions and limits

The [screening records](../../validation/v0.1.1-dev17/trials/) retain the early offline proposals, the initial combined summary and the per-parameter sweeps. They used observed features from dev16. A small numerical threshold was used when classifying applied corrections in the offline analysis. The screening totals are diagnostic. The native comparison and standalone product runs determine the reported scores. The [variant patches](../../tests/v0.1.1-dev17/variants/) preserve the isolated release candidates A1 through A9, fine adjustments, and their experimental combinations. Unnumbered a and ab are the first experiments. The suffix refers to the release branch. Files b and b3 denote the separate small-motion experiment. The initial product patch reconstructs A8 from A9.

- Enabling the old split estimate over a wider range was insufficient when the upper order faded or changed sides. The first continuations also failed on conflicts between the first phase, short slopes and true bends. Iterations added current-phase bounds, an upper-order veto, attenuation based on both fits and a common-motion test. Component interventions deliberately prescribe the carrier gap and velocity. They isolate the publication stage and provide no estimate of how often that trajectory occurs naturally.
- A8 passed the original gap sweep. With second-partial strengths near the veto and a prescribed gap alternating between 7.99 and 8.01 cents, it caused 168 steps over 5 cents in 620 comparisons. The preceding version had 20. A9 applies the dominance test on both sides of that boundary. The maximum became 2.247 cents with zero such steps. This reason for replacing A8 came from the component test. No reserve endpoint was used to adjust A9.
- All [53 first-arrival fine cases](../../validation/v0.1.1-dev17/evidence/terminal-reach.csv) have three supported terminal positions. Even with the benefit of hindsight, zero of the 53 allow all three readings to enter the frozen tolerance by any convex combination of the uncorrected pitch, current spectral candidate, phase and the two local fundamental estimates. This bound applies only to those inputs, measurement times and that guide. It does not establish the true acoustic pitch.
- The [separate investigation](../../validation/v0.1.1-dev17/phase3/README.md) addresses the 67 historical unresolved movements. Offsetting the start by one ninth of a hop left only 18 unresolved, while 24 lost arrival. For the tuba, clipping moved all eight affected departure readings toward the reference. In bowed examples differences often preceded the end of the motion. The data do not support increasing global downward gain or removing the limiter. A next experiment should instrument effective measurement time and first divergent partial choices before changing the tracker.

The final decision is scoped to this development build. A narrow reduction in post-turn artifacts does not establish a population-wide improvement. The results report preserves failed targets, changes in both directions, incomplete observations and remaining device checks.
