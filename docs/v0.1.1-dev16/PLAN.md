# Instrument Tuner 110 · v0.1.1-dev16 development plan

2026-12-24 · MONO · Primary baseline dev15 · Regression reference dev14

**Decision.** First measure how much the output and the scoring reference each depend on the analysis start. Then address persistent errors after a turn and brief departures during fine adjustment in separate experiments. Preserve the pitch response during an actual turn, especially through beat minima and direction changes.

The figures below describe dev15 host replays. No dev16 engine change has been made. The engineering targets are proposals.

## 1. What the remaining failures mean

The historical panel uses 96 real excerpts across eight instrument families, five motion paths, three settings and two signs. Each recording has one assigned movement size. Original and mirrored arms each contain both signs. Count direction by signed displacement. A row represents one replay of an imposed change on recorded audio. Several rows can share the same physical note.

| Imposed displacement | Eligible after arrival | Departed | Unresolved after >1 cent | Run >5 cents |
| --- | ---: | ---: | ---: | ---: |
| Up 0.5 or 1 cent | 283 | 77 | 2 | 0 |
| Down 0.5 or 1 cent | 280 | 51 | 2 | 0 |
| Up 3, 5, 10 or 20 cents | 518 | 48 | 28 | 4 |
| Down 3, 5, 10 or 20 cents | 550 | 65 | 40 | 15 |
| Total | 1,631 | 241 | 72 | 19 |

Freeze the 100–600 ms window after motion ends. Three consecutive valid readings inside ±min(1 cent, one quarter of the movement) confirm arrival. Eligibility requires enough follow-up to observe a departure. Three consecutive valid readings outside that band after arrival count as one departure per trial. Of 99 trials with a sustained excursion beyond 1 cent, 72 lack a strict final three-reading confirmation.

- Fine turns account for 128 of 241 departures. The tolerance is ±0.125 or ±0.25 cent. In 70 of the 128, the largest observed error after arrival was at most 0.5 cent. Track excursion size, duration and return time alongside the unchanged binary score.
- The 72 unresolved trials span 20 excerpts. At the end, 34 lagged by over 1 cent and 17 overshot by over 1 cent. Another 15 returned late, two were within 1 cent without strict confirmation and four lacked endpoint support. Preserve the four in the historical total and report them separately. Avoid treating missing support as evidence for a pitch correction.
- A 3-cent downward change accounts for 40 departures, 17 unresolved trials and 12 severe runs. Seven severe runs share one tuba excerpt. Report source counts, leave-one-source-out changes and family-level outcomes.
- The existing reserved half yielded 140 departures and 30 unresolved trials in both dev14 and dev15. Retain it as a longitudinal comparison. Select a fresh source-disjoint confirmation group before fitting anything.

### Initial stage traces

Temporary instrumentation reproduced historical dev15 output on the real panel. At the first three readings that produced a departure, 165 cases had all three raw estimates outside tolerance, 66 had at least one inside and 10 lacked complete evidence. The corresponding counts for the 72 unresolved trials were 49, 16 and 7. In 127 of 241 both raw and fused estimates were outside throughout. An isolated in-band reading does not establish a correct raw trajectory. Window latency and control drift can also move a reading across the threshold.

The re-pluck timer was observed in 38 of 43 upward 0.5-cent departures during that first triple. Only 16 of 43 showed any actual limiter change. At −3 cents those counts were 8 and 9 out of 40. Record both the active branch and its numeric effect. The re-pluck clamp permits −1.60 and +0.95 cents relative to the current Kalman estimate. No blanket downward gain or global clamp change is justified.

### Initial start-position replay

Reproduced 2,214 dev15 inputs and output traces across nine start phases for the 246 conditions that failed in dev14. This panel uses a fixed dev13 untreated guide per start. Its original-phase count differs from the main historical count. The panel is deliberately enriched for failures.

| Cohort | Eligible dev14 → dev15 | Departures | Unresolved |
| --- | ---: | ---: | ---: |
| Original phase | 246 → 246 | 244 → 239 | 81 → 72 |
| Other eight phases | 1,462 → 1,471 | 513 → 524 | 230 → 239 |
| All nine phases | 1,708 → 1,717 | 757 → 763 | 311 → 311 |
| Eligible in both builds | 1,708 → 1,708 | 757 → 754 | 311 → 304 |

Of 121 conditions eligible at all nine starts in dev15, 116 had both a departure and a non-departure. Nine newly eligible piano starts all departed, seven without a confirmed return. Two previously eligible electric-guitar starts also gained departures. Separating these effects prevents an improvement in acquisition from being mistaken for worse settling on every stream.

For 117 of 128 fine-turn conditions with complete support, interpolate each signal at 19 common times from 125 to 575 ms in 25 ms steps. For each condition take the square root of the mean across times of the variance across starts. The median spread was 0.286 cent for the treated output, 0.270 for the guide and 0.217 for their difference after subtracting the imposed change. The traces covary. These are diagnostic spreads, not measurements of absolute accuracy. Keep native callback scoring intact.

### Initial same-source comparison

Ran 3,456 slow-turn trials at the original phase, crossing all 96 sources with six sizes, two signs and three settings. All 576 overlapping historical inputs, outputs and scores matched. Compare only paired trials eligible in both directions in this table. Also publish unconditional results and changes in eligibility.

| Size in cents | Eligible pairs | Down departures | Up departures | Down unresolved | Up unresolved |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5 | 152 | 22 | 32 | 3 | 0 |
| 1 | 156 | 28 | 35 | 2 | 2 |
| 3 | 163 | 26 | 12 | 6 | 5 |
| 5 | 171 | 8 | 12 | 6 | 3 |
| 10 | 162 | 17 | 17 | 11 | 14 |
| 20 | 148 | 21 | 22 | 13 | 14 |
| Total | 952 | 122 | 130 | 41 | 38 |

Of the 163 pairs at 3 cents, 21 had that size in the old panel and yielded eight downward departures and zero upward. The 142 newly tested pairs yielded 18 and 12. This still warrants a downward investigation. The apparent size of the effect depends on the source mix and motion path.

## 2. Extend the suite before editing the engine

1. Freeze input hashes, build settings, sample clocks, guide identifiers and baseline outputs for dev14 and dev15. Verify that instrumentation leaves production output unchanged. Capture callback sample index, effective time of each estimator, validity, target and strobe data. Preserve an uninstrumented run for each comparison.
2. Expand the nine-phase panel to all 2,880 historical movements, including successes and misses. This gives 25,920 runs per build before controls. Keep the 246-condition table for direct comparison. Report each phase, worst phase, per-source median and P90, eligibility changes, and the fraction of starts that both arrive and stay. A change from intermittent failure to consistent failure must never count as progress.
3. Independently cross six sizes and both signs on every source across slow, quick, pause, reverse and through-dip paths in all three settings. This gives 17,280 movements at the original phase per build. The two panels overlap. Deduplicate identical inputs and keep denominators separate. Repeat any affected size and path at all nine phases with matched successes. Reserve previously unused fractional offsets for confirmation.
4. Separate silence padding within a hop, actual changes in pre-roll or cold-start state, and callback chunking of identical PCM. Test 44.1 and 48 kHz with sample timestamps. Expect identical sequences for identical input and state under chunking. If that fails, repair scheduling before tuning estimator weights.
5. Add fractional shifts around transition sizes, including 0.3, 0.75, 1.5, 2.4 and 3.6 cents. Mix reference pitches across A4 390–490 Hz, initial detuning between semitones, level changes, sparse harmonics, stretched strings, pitch-stationary harmonic swaps, vibrato, beating and genuine turns through dips. Repeat opposite turns and same-direction continuations before, during and after release.
6. Preserve raw callback counts and the fixed dev15 observation opportunities. Add 900 and 1,200 ms endpoints only for supported audio. Keep duration-stretched recordings in a separate sensitivity panel. Report losses of support and time outside tolerance. Do not pad short tails into successful returns.

### Reference checks

Keep the original historical guide and the inherited start-panel guide. Add a frozen dev15 untreated guide and a separate same-source differential check. For each matched pair align both signs and the dry control to the same source sample time. Use a matching amplitude dip for through-dip controls. With all outputs expressed in cents on a common basis, compare the following quantities offline.

- Common displacement = (up + down) / 2 − untreated.
- Response error = (up − down) / 2 − expected positive displacement at that source time. Use the actual half-difference of the imposed trajectories when warping puts them at different movement phases.
- Independent checks use known oscillator trajectories, phase-continuous harmonic mixtures and a time-aligned spectral estimate on supported recordings. Record guide disagreement and sensitivity to measurement lag. A build-specific untreated control can hide a common output shift.

No commanded displacement, tolerance, guide, source identity, reference note grid or future sample is available to the runtime algorithm.

## 3. Isolate three engine experiments

### A. Start sensitivity and persistent error before correction

Trace raw measurement, limiter, median, lock-in and phase estimates, fusion, Kalman state, residual, plateau, reversal and final output. Align effective window times before comparing them. Record the first divergent decision across adjacent phases, including thresholds and prior state. Check for single-partial substitutions and changes in partial weights when the frequency itself is stationary.

In the MONO measurement path, compare cents changes for the same partial across overlapping short and long windows. Account for partial stretch and estimate latency. Favor evidence that persists as the amplitude balance changes. At a beat null, downweight the affected partial and keep supported motion from others. For sparse tones, test temporal agreement on one stable partial. Preserve dev15 behavior on insufficient evidence. Evaluate a confidence-weighted transition only at a demonstrated discontinuity. No second continuous engine, new hard acquisition gate or unconditional smoothing.

### B. Downward settling, lag and overshoot

Start with the 19 severe runs and the 51 endpoints beyond 1 cent. In strobe.cpp and settling.cpp, replay each recorded state with one proposed correction removed at a time. Then replay the whole stream to catch feedback. Log which proposal was used, how much it changed the output and how much state correction remained on the next callback.

- For lag, test bounded catch-up only when time-aligned evidence agrees on the outstanding signed error and the earlier movement has slowed. Cap the adjustment by the supported residual.
- For overshoot, test earlier retirement of the previous lead as the underlying estimator catches up. Avoid applying a residual twice. A confirmed new turn, reversal, note change or fresh attack must release stale support promptly.
- Keep a single final decision per callback. Compare the current arbitration against each variant using identical upstream evidence. Preserve the direction of the measured movement without any sign-specific gain, instrument exception or command-size threshold.

### C. Fine adjustment without suppressing real motion

Focus on the 128 fine departures and matched successful controls. Separate genuine changes shared by stable partials from a pitch step caused by switching the dominant partial, restarting a limiter or dropping a correction. Test a bounded change in the relative weight of competing estimates while they disagree. Retain an immediate path for corroborated fine movements and direction changes, including repeated turns in the same direction. Compare stationary jitter, first movement, half-response, overshoot, final error and missed micro-turns together. Reject a quieter output that simply stops following the player.

Run A, B and C separately against dev15. Combine only changes with identifiable benefits, then repeat the full suite and the withheld confirmation panel. Preserve dev15 for failed components. Keep the engine changes local to existing MONO translation units wherever practical.

## 4. Decision criteria

Treat the following as initial numerical goals. Freeze the comparisons before evaluating code variants. Never obtain a lower departure count through fewer arrivals, shorter support, looser tolerance or delayed availability.

| Historical metric | dev15 | Proposed dev16 goal |
| --- | ---: | ---: |
| Departures | 241 | ≤230 |
| Unresolved after >1 cent | 72 | ≤65 |
| Runs above 5 cents | 19 | ≤15 |
| Downward unresolved | 42 | ≤36 |
| Fine-turn departures | 128 | ≤120 |
| Arrivals / eligible | 1,713 / 1,631 | ≥1,713 / ≥1,631 |
| Strict final confirmations / strict holds | 1,447 / 459 | ≥1,447 / ≥459 |
| Valid observations | 50,995 | ≥50,995 |
| Other eight phases, inherited departures / unresolved | 524 / 239 | ≤513 / ≤230 |

Compare every lost arrival and newly eligible failure individually. Check both the complete and common sets, including the full 25,920-start panel. Require the full panel to improve without hiding a worse tail. Score signs and families separately. Show paired improvements and regressions with source-clustered uncertainty. Check whether the result survives removal of the largest contributing recording. Compare arrival median and P90 on identical trials. The legacy three-version common panel was 261.94 and 436.73 ms for dev15.

### Regression coverage

- **Detection and strobe.** Compare 69,390 instrument starts from 3,247 excerpts across 71 labels, including 9,090 nominal locks out of 10,944 C6–C8 starts. Replay 24,693 auxiliary trials. Check onset timing, missed notes, incorrect locks, octaves, target transitions and all four strobe channels directly against dev15. Inspect all new discrepancies.
- **Response and instantaneous stability.** Keep at least 217 of 288 reversal confirmations by 240 ms and 513 of 1,152 continuous halfway crossings with no slower matched timing. Monitor the 168.54 ms continuous median. Keep brief excursions above 1, 3 and 5 cents at or below 16,500, 3,153 and 973 on equivalent support. Inspect short reversals, stationary bias and genuine vibrato separately.
- **Beat rejection.** Repeat 9,694 interference streams. Track steps at troughs, late unison steps above 1 cent (524), false motion beyond the physical component interval, true turns through nulls and both dominance orders. Include fixed-pitch timbre controls and weak roots.
- **Specific risks.** Retest the shifted electric guitar at +19 cents and its stationary controls, the D3 excursion, the new piano start failures, Basic harmonica continuation and the trombone plateau conflict. Use these as diagnostics alongside every family. Retain the off-grid suite and field recordings on equal terms.
- **Generalization.** Group all derived variants of one recording together. Keep the prior reserved sources visible. Draw fresh confirmation audio outside the tuning-development set by source file where possible. State any coverage gaps. An offline improvement cannot establish absolute live-instrument accuracy or microphone latency.

## 5. Development scope

Retain versionCode 19 and set the app and in-app development label to 0.1.1-dev16 only when implementing. Preserve release history, POLY, UI behavior, the public reference range and Basic / Pro settings. Keep English source comments and development notes. Package app-only sources and separate development materials when implementation and validation are complete. Report native replay, Android build checks and any actual device tests separately.
