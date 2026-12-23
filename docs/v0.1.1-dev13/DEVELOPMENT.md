# MONO tuning direction and late pitch corrections

[Scope](PLAN.md) · [Validation report](../../validation/v0.1.1-dev13/README.md) · [Trace reader](../../validation/v0.1.1-dev13/index.html)

## Source changes

The only DSP edits are in `mono/strobe.cpp` and `mono/mono_engine.cpp`. The displayed MONO frequency can differ on an existing track. Candidate ranking, acquisition, POLY, calibration, suppression options, Kalman state and harmonic strobe generation retain their original implementations. The label in the HTML and Gradle version name are 0.1.1-dev13. The version code remains 19. The only public history entry is 0.1.0.

### Following a moving pair

The longer phase window used to resolve the upper partials has a delay. During an already separated track, `followSplit` may extrapolate the current position when orders 6–8 agree on their corrected centers and on their changes. It checks the sign of the movement against the measured displacement. The estimate has a 2-cent bound relative to the last published value. `measuredSplit` avoids applying the older 0.95-cent handoff cap twice to a measured update. Other handoffs still use the original limiter. The result is asymmetric in the two amplitudes. The lower-dominant probe responds earlier, with an overshoot cost, and the swapped pair remains unchanged.

### Phase agreement and direction

After phase consensus drops, proximity to the previous phase estimate can persist past the end of a movement. The revised handoff checks changes in each supported order three hops apart. At least two orders must keep moving in the same direction among at least three supporting lines. The residual gap must exceed 1.25 times the preceding advance. This protects against following a nearly closed gap. Rejecting the old correction can redistribute a two-hop movement even when its net magnitude is constant.

### Motion masked by an amplitude change

`recoverMasked` considers a stable automatic microphone track during the existing transient clamp, with no valid phase lock and no accepted landing correction. It excludes a common null, clean treble, active semitone overlap, presets and fixed targets. On a confirmed turn it compares each order to itself two hops earlier. Three or more stable and same-direction orders must support a change that the lagging median contradicts. The correction is limited to 1 cent. For fading notes the resolved fundamental must be on the same side as the median and direct measurement. Only 28 percent of an offset below one cent is applied. This does not add a held state or a new acquisition gate.

### Crossing between observations

If the direct estimate and phase lock agree after crossing a slow median, the automatic path may use 18 percent of the current phase gap. It requires a quiet filter advance, multiple active phase channels, strong spectral evidence and disagreements greater than 0.85 cent on both sides. A preliminary candidate also acted near a stationary cancellation. It added four small steps near minima, so it was discarded. All final measurements use the later guarded build.

## Evidence by change

The [omission experiment](../../validation/v0.1.1-dev13/real/isolation.csv) compiles isolated host objects from temporary source copies. Each version omits one change and replays all 35 streams edited by the final build on the original panel, including unshifted controls. Recompiling the full version this way reproduced every original result. These are conditional effects on the changed subset only.

| Omitted part | Readings changed from full dev13 | Extra departures | Extra runs beyond 1 c | Extra unresolved |
|---|---:|---:|---:|---:|
| Phase handoff | 5 | 0 | 0 | 0 |
| Fading root | 24 | 1 | 1 | 1 |
| Masked motion | 8 | 0 | 4 | 2 |
| Crossing | 9 | 3 | 3 | 0 |
| Split following | 0 | 0 | 0 | 0 |

The fading correction explains the E3 piano return. The crossing accounts for the three avoided muted horn departures. Masked motion helped the trumpet without bringing its paused examples all the way back inside the strict band. The split change acts in the moving interference tests. See the [separate beat omissions](../../validation/v0.1.1-dev13/safety/beats/branches.csv) for the short out-and-back steps in stationary tails.

## Follow-up priorities

- Distinguish physical motion from a change in the proportions of nearby lines, especially when signed movement is weak. Inspect both neighbors of each isolated change. A more persistent correction can also create lag on real reversals.
- Nine of the 16 remaining severe records come from one alto recorder. Compare its vibrato with the fixed reference and phase measurements at matching source times. A count of nine is not nine independent players.
- The early response improvement is strongest on the lower-dominant common movement. Inspect upward overshoot, downward relaxation and movement of the weaker component before extending the prediction.
- Keep the acquisition path separate. Measure costs on the phone with real microphone capture before drawing battery or thermal conclusions from the host runs.
