# 0.1.1-dev12 • MONO partial motion and pitch continuity

[Scope](PLAN.md) · [Measurements](../../validation/v0.1.1-dev12/README.md) · [Explorer](../../validation/v0.1.1-dev12/index.html) · [Replay](../../tests/v0.1.1-dev12/README.md)

## What changed

In dev11, the split estimate could keep following the lower group of a beating pair after the upper partials stopped moving. A different failure appeared after a phase-supported turn. At the first loss of agreement, the median and the fused observation could pull back even as the measured partials continued to support the new pitch. These observations suggested two separate experiments. Both operate on a locked automatic MIC note.

**Same-order motion.** The new C++ translation unit `mono/partial_motion.cpp` keeps the last accepted measurements of orders 6, 7 and 8 in the existing split path. Each comparison adjusts for the change in carrier reference. It uses contiguous hops and rejects a level ratio beyond 2.5 to 1. Only matching orders vote. Absolute displacement prevents opposite changes from masquerading as stillness. Signed displacement carries common motion.

When all three match and span less than 0.4 cent near the carrier, their median supplies position and their mean signed displacement supplies motion. The motion weight is capped at 0.8. Otherwise, at least two stable orders averaging less than 0.20 cent of absolute motion for three consecutive comparisons reduce the influence of the lower group. The per-hop step remains bounded by 0.95 cent. If evidence drops out immediately after a stationary run, the first reduction of the existing offset scales with that offset. Subsequent gaps retain the earlier limit. A separated, loud overtone alone cannot specify a new absolute pitch.

**Loss of agreement.** In `mono/strobe.cpp`, a previous consensus with at least three crests arms a one-hop check. The previous filtered move must point toward the PLL while the new fused observation points away. The measured lock must remain nearby and disagree with the median by more than 3 cents. At least three local two-hop phase measurements, adjusted for estimated string stiffness, must independently be close to the PLL. A copy of the Kalman state evaluates an observation 40 percent of the way from fusion toward that lock. The original filter takes its ordinary step.

A result can reach the published pitch only while the same tracked note is eligible, no competing correction has taken over and its difference stays below 1.5 cents. The residual requires a contiguous hop, unchanged target and supporting direction. Each retained step removes at least a third of a cent and cannot exceed half the outstanding PLL gap. A target transition, competing output or failed check discards it. The full MONO reset clears the new state.

**Scope.** See `mono/mono_engine.cpp` for the publication checks, `mono/mono_engine.hpp` and `mono/partial_motion.hpp` for state, and `core_sources.cmake` for the native source list. This build keeps the note detector, harmonic channels, reference range, noise profiles and POLY code intact. It adds no new user preference or fixed-note exception. The development label is the only UI change. No version-history entry was added.

## Interpretation

The first experiment restored the late 0.1-cent threshold on the stationary sweep. Larger individual moves still occurred around the minimum of one exposed pair. A broad slowdown would risk suppressing real tuning through the same minimum. The two-moving-line tests show both a smaller matched late error and more early undershoot. These results must be read together.

The second experiment accounts for six fewer historical losses on slow and paused changes of the same muted horn sample. Its measured phase also changes on the control and when tuning in the opposite direction. A downward adjustment can improve the fixed positive-turn score without improving the response to the imposed shift. The mirrored result and short-window acoustic estimates challenge that interpretation. The six are repeat observations of two gestures, with no reduction of three-hop excursions over 1 cent. The [additional trials](../../validation/v0.1.1-dev12/real/alignment-summary.csv) explicitly count failed arrivals and newly introduced losses.

## Recommendation

Keep this version on the development branch. The [isolated builds](../../validation/v0.1.1-dev12/build/isolation.csv) separate the edits on the original panels. Preserve the same-order experiment as a candidate. Repeat the consensus-loss comparison on unseen controls, opposite turns and nearby alignments. Require paired displacement gains and unchanged arrival coverage. In particular avoid authorizing a reversal solely because the PLL survived an envelope change. Compare equal-time measurements over several orders and both sides of the change, then test the weakest case where only one line is trustworthy.

The remaining 19 persistent runs above 1 cent deserve more attention than small threshold crossings. Review vibrato and the independent source guide first on the sustained violin and alto recorder, which account for the five largest runs. Errors in the guide and errors in the absolute pitch estimate remain different possibilities. Confirm the modified response on a handset before considering a closed-test update.
