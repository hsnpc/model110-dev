# 0.1.1-dev10 · Resolving conflicting partials in MONO

[Plan](PLAN.md) · [Comparison](../../validation/v0.1.1-dev10/README.md) · [Observer](../../validation/v0.1.1-dev10/index.html) · [Reproduction](../../tests/v0.1.1-dev10/README.md)

## Locating the error

An instrument can change timbre or move between partials while the tuning peg is stationary. Following the brightest line can change the displayed pitch even though the lower components still agree. A rigid hold would also delay an intentional second turn.

The [stage audit](../../validation/v0.1.1-dev10/real/stage-summary.csv) follows 88 dev9 departures and 32 held controls. All 88 already depart when the unchanged historical scoring rule is applied to the filtered pitch, before the last correction. This does not assign the error to a single filter. On the same cases the raw spectral series fails to arrive 55 times, arrives and departs 23 times, and arrives without a subsequent departure 10 times. The analogous counts for the phase tracker are 56, 27 and 5. A lower departure count on an intermediate signal can simply mean it never entered tolerance.

For the held examples, two would depart on the pre-correction series and neither departs after the existing correction. The observer is retrospective. Each series is scored on available tracked callbacks. Replacing the input to the filter could change future evidence.

## Implementation

The engine changes are confined to mono/mono_engine.hpp, mono/mono_engine.cpp and mono/strobe.cpp.

- During the existing pitch loop, estimatePartialPitch examines the fused innovation before updating the Kalman state. Short phase slopes are measured on the current audio ring with the estimated string stretch removed. The estimate uses only current and past samples.
- The estimate is available for an established same-note microphone track with a free chromatic target. A common amplitude null, clean treble path, semitone overlap, active peg catch-up or a nonzero landing adjustment prevents entry. Existing detection settings remain intact.
- For a split harmonic series, entry needs two trustworthy low orders among 1–3 as well as separate, internally consistent evidence from orders 6–8. Low-order phase dispersion and disagreement between the estimators identify the conflict. The upper cluster must be separated by 4–16 cents. The alternative follows local low-order slopes with a small contribution from the innovation. An adjacent, same-target estimate may continue with one verified low order while the higher group remains coherent. Each callback still requires fresh measurements.
- For a weak bass tone with one to two cycles per hop, both short windows of the root must be unstable. Four of orders 4–8 must support the phase tracker within three cents. The tracker must agree with the direction of the innovation and remain within four cents of the prior estimate. In this case the alternative takes 55 percent of the step toward the phase estimate.
- The MONO publication path checks the current sample number, chromatic band, note target, attack and recovery state. It accepts an estimate within eight cents of the normal pitch. A split estimate may coexist with an adjustment up to one cent that already moves toward it. Rejecting a proposal clears its state. Clearing the note also clears it.

The alternative never writes to the Kalman state, the detector, the note history or the optical strobe. Its only continuing state is an accepted estimate at the immediately preceding hop. A strobe harmonic can therefore reflect a different component from the numeric pitch. POLY and presets are unchanged. No instrument identity or nominal note is passed to the estimator.

## What was discarded

An early experiment changed the shared filter directly. It changed subsequent decisions on other notes and was discarded. The first packaged comparison candidate additionally advanced attacks using four slopes and admitted stronger bass lines. It looked better on a subset of one-cent errors but introduced extra steps, including two delayed returns against a shared reference. The final build drops that path and narrows the bass criteria. See the [rejected comparison](../../validation/v0.1.1-dev10/initial/README.md).

## Follow-up

The successful low harp example involves one corrected reading. A large residual motion still follows it. The accordion can retain two competing pitch clusters until the input ends. A post-input experiment found an exit step exceeding five cents on some old-target readings. Neither result justifies extending the correction timeout. A later study should capture longer uncut tones, separate a continuing low-order slope from the approach of a second tone, and evaluate the first several readings after the evidence disappears. The violin and alto recorder cases over five cents retain ambiguous or unavailable independent evidence. Keep those examples in the failure ledger.
