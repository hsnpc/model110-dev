# Instrument Tuner 110 · 0.1.1-dev4

23 December 2026 · Development build · Android version code 19

[Plan](PLAN.md) · [Measured results](../../validation/v0.1.1-dev4/README.md) · [Explore individual trials](../../validation/v0.1.1-dev4/index.html) · [Reproduce](../../tests/v0.1.1-dev4/README.md)

## Why two changes

The original 119 losses happened after a first run of accurate readings. Each trial has a commanded movement, a recording that can already be moving, and an estimate of the unturned pitch. A departure from the paired guide alone cannot identify which of those moved. An observer on the old engine found the ordinary filter at the worst error on 114 of 119 trials. None of the 119 had an active turn, post-dip or motion-output override. Increasing a global hold time would do little for this group and risks delaying the next adjustment.

A separate problem was visible in generated signals with known pitch. Dev3 could enter or leave a vibrato correction while the slower tracker was still moving in the opposite direction. These jumps were concentrated around the handoff. Their response to a change in timing is measurable without assuming a stationary recording.

## Implementation

The public callback still chooses a candidate, recovers partials and measures decay before refining the published MONO reading. Only a tracked, same-target chromatic microphone reading is eligible. The previous selection, tracker state, harmonic phase bank, noise policies, range, presets and POLY implementation retain their previous behavior. A changed pitch can still affect how the existing display code drives a ring.

- Moved the existing phase-slope and turn calculations out of mono/strobe.cpp. The build now compiles mono/settling.cpp as a separate translation unit. Shared declarations live in mono/settling.hpp. The extraction alone matched dev3 on 46,512 observations.
- Added a per-engine cycle observation with a sample timestamp, target, most recent line and level, cycle center, output and follow-up count. Reset it with the other tracking state. A continuation requires the same target and exactly the next hop. No new per-frame allocation, microphone history or UI mode is needed.
- The app version and badge now show 0.1.1-dev4. The public English and Korean histories each keep the first closed-test entry. The development changes are documented here.

### Weak bass fundamental

Below three periods per hop, short phase measurements have limited resolving power. The new path reuses the established lock-in bank after 24 tracked hops. It requires weak first-order evidence, a confident second order pulling against a small candidate offset, tracking movement, and at least four confident higher orders on their amplitude crests supporting the candidate direction. Each eligible order must lie within three cents after the existing stretch correction. An onset, an active competing motion output, a large lag or insufficient agreement prevents this change.

The published adjustment is one quarter of the mean signed offset of the agreeing orders. It stays below 0.75 cent per reading. The existing chromatic range and target margin still apply. This is a bounded correction to the current observation. It does not accumulate into the internal filter.

### Vibrato entry and release

The original detector still requires several alternating extrema and coherent phase movement of the fundamental and second harmonic. It uses the measured center, independent of the A4 setting. A new estimate 4–36 cents away that opposes measured motion can initially move four cents toward the estimate when the slope is sufficiently clear. This can add entry lag. See the measured errors at fixed positions.

After the last independently verified cycle, the engine can check up to five successive hops. Every check remeasures the current first and second orders and compares their levels, slopes and short-window offsets with the previous hop and a longer window. During motion the weight against the ordinary output decreases from 1 to 0.2. On a stable line the new measurement gets full weight. A verified stationary pitch can continue for at most three more hops if the previous and current slopes, upper order and recent output agree. A failed check returns control to the other tracking logic immediately. The output is never advanced from a predicted waveform.

Five and eight hops correspond to about 119 and 190 ms at the tested cadence. These are ceilings after the most recent full detection. The engine releases sooner when the two estimates converge or the evidence changes. The existing cycle detector needs 44 hops to fit in the analysis ring. The results for 44.1 and 48 kHz do not establish equivalent modulation tracking at lower input rates.

## Rejected changes and open work

An early prototype accepted an inconsistent carrier on a G5 harmonica. Requiring a second measurement over a longer window reduced the risk. The next trial exposed a five-hop cutoff that passed the 100–600 ms hold check but produced a jump exceeding 13 cents at 73 ms. Replaying the first 100 ms led to the final stationary extension. [Prototype diffs and measurements](../../validation/v0.1.1-dev4/pilots/README.md) retain the negative results.

The nine rescued strict departures belong to one harp recording across paths and profiles. Large departures and the original G1 harp drift remain. The recorded improvement cannot yet be generalized. For the next experiment, inspect the six recordings with over five cents of relative motion error against the independent partials. Check the ordinary filter and motion estimates at the same source times before changing any confidence thresholds. In parallel, isolate the early re-exits on signals 15 and 139 and examine errors during entry. Require the same tests for a genuine second turn, beat minima and a re-strike before extending any correction.
