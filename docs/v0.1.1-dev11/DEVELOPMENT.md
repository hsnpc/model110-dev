# Instrument Tuner 110 · 0.1.1-dev11

[Plan](PLAN.md) · [Results](../../validation/v0.1.1-dev11/README.md) · [Trajectory viewer](../../validation/v0.1.1-dev11/index.html) · [Replay](../../tests/v0.1.1-dev11/README.md)

## Why the estimate jumped

The main carrier and a temporary estimate could diverge by several cents on an accordion recording with more than one pitch cluster. A short loss of phase support or a change of the provisional search target could end the alternate output immediately, even while the selected note stayed the same. On a second downward adjustment that returned the display toward the higher carrier. On the low harp the regular estimate was already moving rapidly in the opposite direction to the compensation. A naive crossfade could shift a bad step to the next callback or obscure a new attack.

The original dev9 and dev10 results were rescored from their saved 2,772-stream captures. The paired movements were rendered again and checked against prior hashes. Single-frame jumps, opposite steps and three-reading arrivals are independent measures. Keeping a reading unchanged would improve one of them with no evidence of accurate motion.

## Implementation

The Android main source tree contains three edited C++ files under the MONO directory. It introduces no additional translation units, model files, lookup tables or instrument-specific identities.

- **mono_engine.hpp** adds a small value-type track holding the last publication time, selected target, published Hz, carrier Hz, separation of the partial groups, gap count and branch identity. The fresh estimate remains a separate object. No ring buffer is resized.
- **strobe.cpp** measures phase slopes on orders 1–3 and 6–8 around the last carrier. It removes the existing stretch estimate and learns the group spacing. The higher group must retain support from at least two orders. Only three consistently placed high orders can briefly carry the estimate without a low order. When both groups move together, the relative motion earns a stronger response. The old onset and tuning paths block new evidence during a common null, a confirmed turn or a competing note.
- **mono_engine.cpp** applies the estimate at the final publication step. A continuation needs an adjacent callback, the same final target, chromatic microphone tracking, a valid carrier and no conflicting attack or recovery. Fresh proposals still pass the prior admission checks. Directly accepted initial proposals remain within 8 cents of the carrier. An established split track has a separate outer bound of 14 cents. Range and chromatic margins still apply. A reset clears both objects.

On a nearly stationary split carrier the assisted pitch can move up to 0.95 cent per hop. If reliable evidence disappears the previous offset unwinds by 0.75 cent per hop on the moving carrier for at most 19 consecutive unsupported calls. Renewed acoustic evidence can extend the measurement. The timer cannot create a tracked note. The limit is local to this path. Faster changes, overtone recovery and a new sound may legitimately exceed it.

A separate weak-root handoff checks orders 4–8 near the previous estimate. When at least two survive, it can transfer at most a third of the previous offset, limited to 2 cents, for up to two hops. This is conditional on the relative sign of the carrier movement. The change reduces the largest single step on the low harp but cannot remove its accumulated excursion. A development variant carrying more residual into the following estimate caused a new step over five cents. A more aggressive split follow also lost previously settled endings. Both variants were discarded.

The acquisition scores, Kalman state, HMM, correction history and four harmonic strobe tracks continue to use their original inputs. The additional phase calculations occur only on eligible assisted tracks. This does not relax a noise gate, create a response mode, or alter direct input, locked-note or preset tuning.

## Why 84 remains the right count

The [departure ledger](../../validation/v0.1.1-dev11/real/remaining.csv) contains exactly the dev10 cases. The candidate changes two callback values on the primary panel relative to dev10, both on the same low harp. The main improvement occurs after a second adjustment or when sound changes after the earlier panel ends. A gain in responsiveness need not reduce the single-turn count.

Ten [diagnostic alternatives](../../validation/v0.1.1-dev11/real/alternatives.csv) tested whether stronger direct mixing of a phase-locked loop, the fused estimate or agreement of three partials at different window lengths could safely recover more cases. They were evaluated offline on the 88 earlier departures and 32 held examples. All alternatives retained the same observation clock. None improved loss, eligibility, arrival, terminal success and sustained tracking together. For example, the quarter-weight two-hop estimator rescued three cases and added one, but lowered full holds from 35 to 33 and increased accumulated absolute error. The half-weight two-hop estimator showed 69 apparent departures while dropping the eligible set from 120 to 107. These are estimates from logged intermediate observations, not production reruns or evidence of a general cure.

Ten residuals agree within one cent with the available local partial estimates across time shifts. Thirteen show a consistent disagreement. Forty-three depend on timing, and 18 have insufficient independent evidence. The five severe failures are two modes of a high vibrato violin pause and three modes of an alto recorder reversal. Local evidence for these five is mixed or absent. Applying a hard clamp based on the historical guide would suppress real vibrato or pitch adjustments in some inputs.

## Scope and follow-up

The next useful work is to separate actual carrier motion from changing amplitude balance before the correction stage. Revisit the 13 consistently disputed cases on fresh source clocks and test longer unlooped real adjustments. The two delayed low-harp starts, stationary fine motion, upward accordion jumps and same-direction turn under deep cancellation remain useful counterexamples. Any future threshold change needs the same paired controls and all-family validation.

Version name and on-screen badge are 0.1.1-dev11. Version code remains 19. The visible closed-test history contains only 0.1.0. No repository operation, Play upload, UI redesign or POLY change is part of this build.
