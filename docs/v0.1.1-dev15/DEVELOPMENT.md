# MONO pitch stability and competing corrections

0.1.1-dev15 · 24 December 2026 · Android versionCode 19

[Plan](PLAN.md) · [Measurements](../../validation/v0.1.1-dev15/README.md) · [Replay guide](../../tests/v0.1.1-dev15/README.md)

## What changed in production

The four changed native files are in the Android source under `app/src/main/cpp/mono`. Version strings changed in two more files. The public history still begins and ends with the first 0.1.0 closed test. The app retains the existing automatic chromatic range, the preset and locked paths, pickup handling, POLY and all four optical strobe phase accumulators. No new response mode or instrument table was added.

### Reversal or sustained arrival

The dev14 direction lead could interrupt an already convincing steady pitch. In [preliminary measurements](../../validation/v0.1.1-dev15/screen/variants.csv), a sustained trajectory could explain part of the displacement. A second source of error was a moving vibrato crest with a reliable fundamental. In contrast, a continuous harmonica reversal briefly had little fundamental phase support, even with a positive attack flag. A flag-only rejection would lose the earlier response improvement.

In `settling.cpp`, `measurePlateau` evaluates a proposed plateau against the unmodified carrier, without changing history. `acceptPlateau` updates the reported pitch, commits the accepted observation and retires the reversal lead together. A recent or prospective lead gets this competition check when onset evidence permits. The ordinary plateau test remains available at the end of the chain. An accepted measurement returns immediately. Candidate evaluation does not modify the acquisition or shared tracking filter.

The fresh direction lead requires the existing multi-order evidence and now defers when the fundamental phase tracker is confident. Its growth remains limited to 2.25 cents per callback. Its absolute limit is 3.35 cents, down from 5. Release subtracts the larger of elapsed carrier progress or 0.85 cent, once. On the first weak callback, three well-resolved orders can waive the minimum subtraction if the original displacement still exists. Any remaining lead is bounded by the measured gap. The normal four-callback release limit remains. A gap, a target change, opposite evidence or the existing attack and beat protections prevent a stale lead from being carried forward.

### A large lag during an attack clamp

An onset detector can stay active well into a sustained note. Removing the shared re-pluck limiter could make a post-arrival problem disappear by losing the initial arrival. The new output path leaves the limiter in place. With a mature track and a confident root, `clampedStack` compares the fundamental, third and fourth orders across one and two hops and checks the previous hop. All must agree in direction, level and slope. A first lead is limited to 5.5 cents. Consecutive support on the same note can take the total to 11 cents. A single release reading is allowed with fresh evidence, after subtracting distance already covered by the carrier. This avoids applying the whole lead again on the next callback.

### Two low-register disagreements

In `strobe.cpp`, `upperLock` tests an existing phase estimate when it strongly disagrees with the spectral median on a mature bass note. A measurable, displaced fundamental and three stronger upper orders must remain resolved over short and long spans. The order-specific stretch comes from the existing stiffness model. Each upper residual must be within 3 cents of the phase estimate and at least two must be within 1 cent. The root measurement has to clear the input gate, its spread must be at most 5 cents and the absolute offset must be between 4 and 20 cents. The candidate must remain within 12 cents of the current filtered pitch.

When no valid phase lock exists, `clampedResidual` handles a different case. A strong but unstable second partial disagrees with a coherent root, third and fourth. The narrow adjustment uses 90% of the unclipped spectral gap after checking the previous and current slopes, with the ordinary 1.5-cent fallback bound. Both paths are confined to automatic chromatic microphone tracking.

`mono_engine.hpp` and `mono_engine.cpp` keep the verified phase proposal separate from the small fallback. It is cleared every hop. The fallback can only publish on the original same-note carrier after the other corrections have had their opportunity. The new run history is cleared on track reset. No proposed estimate is written into the optical phase history.

## Selection and rejected variants

- The initial screen recovered the 23 additional one-reading excursions in the selected natural material. Removing the lead outright lost two correct net-direction readings, so the confidence and handoff checks were tested separately.
- Increasing the existing bass reversal weighting introduced excursions on bass trombone and harpsichord. That change was reverted. An earlier broad residual candidate lost two strict final confirmations. Narrowing the admissible residual range removed those losses on the original clock.
- A preliminary full replay with weaker phase corroboration added ten excursions over 1 cent, including one over 3 cents, across three upright-piano recordings in the first 8,364 priority starts. Short, isolated estimates could turn the output in the opposite direction one hop later. The revised test requires reliable fundamental evidence and agreement from at least two individually de-stretched upper orders. All production runs were restarted with the same revised archive. The early replay is excluded from the final comparison.
- The [isolation study](../../validation/v0.1.1-dev15/real/isolation-summary.csv) replays the changed real movements with individual paths removed. Suppressing the upper phase estimate restores two unresolved outcomes. Suppressing the second-partial residual restores four more. Suppressing the clamped group restores three, including three excursions lasting at least three readings beyond 5 cents. Removing just its release bridge raises aggregate absolute error. The slower release comparator can score better on this small set. The decision also considers how long an unsupported lead remains visible during a true direction change.
- The isolation study conditions on observed changes. It cannot prove that a path never fires elsewhere. The larger natural, motion and interference tests are essential. The default-start gains are concentrated in three development recordings. The independent control, timing sensitivity and alternate alignments are documented in the validation report.

## Scope

This is an engineering build. The paired control measures tracking of a known imposed change against the same source. A recorded instrument can already be drifting or vibrating. Neither a natural reversal nor an endpoint disagreement alone identifies a wrong pitch. Android installation, microphone latency, temperature, screen rendering and live peg turns still need device measurements.
