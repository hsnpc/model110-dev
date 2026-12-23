# Instrument Tuner 110 · 0.1.1-dev14

[Plan and pre-implementation findings](PLAN.md) · [Evidence](../../validation/v0.1.1-dev14/README.md) · [Replay](../../tests/v0.1.1-dev14/README.md) · [Interactive comparison](../../validation/v0.1.1-dev14/index.html)

## Scope

This is a MONO development build for the develop branch. Keep version code 19 and the single public history entry for 0.1.0. The app version label is 0.1.1-dev14. The native changes are confined to mono/mono_engine.cpp, mono/mono_engine.hpp, mono/strobe.cpp and mono/settling.cpp. The two other edits are the version in app/build.gradle and the visible version in app/src/main/assets/index.html. The work leaves POLY, note acquisition, reference ranges, presets, UI behavior and the optical harmonic output paths in place. The Android project remains self-contained.

A pitch estimate can drift even while the detected note, target, confidence and harmonic strobe rates stay the same. The changes below mainly affect the frequency delivered for a supported, continuing MONO track. They do not introduce extra controls, instrument names, note tables or test-dependent branches. The correction logic uses measurements available at the current callback. It reads earlier audio from the existing ring buffer.

## Why the measurement clamp stays

We replayed 74 original departures and 247 stable holds with one change to dev13 in a temporary host build. Removing the asymmetric re-pluck measurement clamp reduced the count from 74 to 65 on the original failures. Seven lost arrival and nine lost eligibility for a post-arrival comparison. The same 74 still left the tolerance band on their original clocks. Terminal successes among the 74 fell from 39 to 36. We retained the limiter and the tracker's filter history. See the [experiment](../../validation/v0.1.1-dev14/baseline/isolated.csv) and [summary](../../validation/v0.1.1-dev14/baseline/clamp.log).

## Processing changes

### Direction evidence and bass

- The lower-register fallback rechecks an early phase estimate when the spectral median and phase lock diverge. With substantial stretch, four of orders 4 through 8 must agree with the lock after subtracting each order's predicted stretch. The longest three-window fit spans nine hops. The accepted correction covers half the gap.
- A sustained low note can leave the onset flag active. A moving filter and the spectral displacement must point in the same direction. Require coherent slopes across orders 5 through 8 before using the extra evidence, then cap the correction at 4.5 cents. The onset latch and the re-pluck limiter remain active.
- When the low-order median and the filter velocity disagree, a second path uses orders 3 through 6. The current offsets must point in the same direction and span less than 0.65 cent. Their previous-window phase slopes must also have the same sign and low scatter. The output adjustment is limited to 1.4 cents. There is no wait for the next callback.
- For a weak root just after reacquisition, require both 2f and 3f to dominate the root and agree on two window lengths. The output correction is capped at 1.8 cents. Short-lived or conflicting energy can fail these checks. The tuner then continues with its existing estimate.
- The deep-bass alternative checks the remaining displacement against the filter's recent progress and requires three supporting observations. For a fading carrier or conflicting root and upper estimates, the previous root measurement must agree in direction and relative amplitude. This limits one-hop corrections during beating. An alternative filter step uses a copy, so it cannot change later note selection by writing back a corrected filter history.

### Reversals and release

Under a re-pluck clamp, a large reversal can be supported by 1f, 2f and 3f while the filter still points the other way. Each order must agree on short and longer windows and show a large displacement consistent with the new direction. The displayed lead grows by at most 2.25 cents per hop and is capped at 5 cents. These limits apply to the extra offset. The total output can move faster when the carrier also moves.

The handoff subtracts actual progress and retires at least 1 cent of lead per callback for at most four further hops. A new target, a missing hop or conflicting lag ends that handoff. The reversal record is cleared with the other tracking state. This reduces the first jump on difficult reversals. Consecutive smaller retreats can still add up. The raw single-step counts, net direction, matched holds and cumulative backward travel are separate tests.

### Moving partial groups

A single frequency can be a poor description of two sounding strings. The previous 1.75-hop prediction is now bounded between 0.60 and 1.75 hops according to the lead already present. A continuing motion can tolerate additional slope variation only under tight center and directional agreement. When motion fades, an eight-hop record of recent evidence permits a limited handoff. The measured carrier catch-up is deducted before reusing a previous correction during a gap. This avoids counting the same progress twice. The swapped-dominance cases remain a limitation.

## Candidate selection and replay

The [transfer experiments](../../validation/v0.1.1-dev14/transfer/README.md) cover early and bounded leads. A direct larger step gave a short-lived advance with a sharp retreat. The bounded approach reduced the aggregate controlled error on the changed real movements. A later safety check superseded that candidate. At 60.649 Hz the previous sixth partial had a phase spread of about 22 cents. At 46.12 Hz the previous fifth partial had a spread above 150 cents. Both briefly resembled coherent tuning on the next hop. A check on the preceding hop removed the six false activations and preserved 16 activations on the tuba comparison. See the [marker observations](../../validation/v0.1.1-dev14/safety/bass-markers.csv) and [signal hashes](../../validation/v0.1.1-dev14/safety/bass-signals.csv). The original pilot is kept only as diagnostic evidence. The complete evaluation uses the revised native library.

The [single-change trials](../../validation/v0.1.1-dev14/real/isolation.csv) replay 48 edited real streams per configuration, including ten controls. Each non-pitch output column is verified against the selected build. Omitting the stretched-series correction brings back one departure. Omitting the sustained bass path brings back one unresolved departure and removes two arrivals. Omitting the bass reversal brings back four unresolved departures. The direct-lead variant and the variant without reversal support both increase summed absolute error on these 38 movements. That comparison is conditional on a stream having changed and cannot estimate prevalence. Zero effect on this subset does not establish irrelevance on other inputs.

## Interpretation and follow-up

The 2,880 controlled movements come from 96 recordings. Settings, trajectories and signs are repeated measures. Six avoided departures represent one piano and two tuba recordings. The number of recordings with at least one departure remains 43. One avoided departure comes from the historical reserved split. This split has been inspected across multiple iterations. The additional 48-recording set is reported separately. Results on stable holds and independent movement tests are important limits on the scope of this build.

Next work should address the excess cumulative retreat after a large reversal, inspect opposite-sign controls where upper partials carry most of the energy, and improve the reference for late decay. A missing acoustic reference cannot confirm a terminal recovery. Review the remaining failures of both signs together before expanding a local correction to other registers.

### Two overlapping corrections

The final [trombone replay](../../validation/v0.1.1-dev14/bank/plateau.csv) exposed a priority conflict. Two consecutive reversal adjustments prevented the existing plateau test from taking over on the second hop. When the adjustment ended, one reading fell back to the shared carrier before the plateau started. The shared estimates through the Kalman filter were identical. A follow-up should evaluate the independently supported plateau against the bounded reversal before publishing either. Check both individual offsets, all remaining vibrato and reversal controls and the full motion set. An unconditional increase to the reversal gain could aggravate the release.
