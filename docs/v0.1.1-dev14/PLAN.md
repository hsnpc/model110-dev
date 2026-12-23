# Instrument Tuner 110 · v0.1.1-dev14 development plan

Proposed scope for MONO on 2026-12-23. The reference app is v0.1.1-dev13. No Android project files have changed. The new evidence below comes from offline host replay and diagnostic builds. All acceptance figures for dev14 are proposed targets.

## Decision

Identify and reduce isolated out-and-back corrections on stationary notes first. Then address delayed reversals and post-turn drift using the timing of the observations that enter the estimator. Keep the fast response where the signal supports it. Run each change separately before combining them. Ship only the parts that pass the independent checks.

## Evidence from dev13

### Settling

The primary panel contains 1,440 controlled turns on 96 recorded sources across eight instrument families. There were 856 arrivals and 811 trials with enough supported observations after arrival. The 74 departures involve 23 recordings and 41 source-and-motion combinations. Of these 74, 53 follow a 0.5- or 1-cent adjustment. The corresponding strict tolerances are 0.125 and 0.25 cent.

| After arrival | Returned to the strict band for the last three readings | Did not finish in the strict band | Total |
| --- | ---: | ---: | ---: |
| No three-reading run beyond 1 cent | 31 | 19 | 50 |
| Three or more consecutive readings beyond 1 cent | 8 | 16 | 24 |
| Total | 39 | 35 | 74 |

Of the 16 unresolved cases, eight ended outside 1 cent. Six returned within 1 cent too late for three consecutive final readings. Two ended with three readings inside 1 cent but outside their stricter 0.75-cent band. The five runs beyond 5 cents occurred on two recordings.

| Source | Unresolved | First question to test |
| --- | ---: | --- |
| Alto recorder | 9 | Does the change in the live partials support the correction when the output returns to the main filter? Separate slow, paused and reversing trajectories. |
| Violin with vibrato | 2 | Does a track restart or a shift in vibrato phase explain the gap between the unshifted control and the acoustic estimate? |
| Harpsichord | 2 | Test residual bias in decay. The terminal paired response error is about 0.012 cent, while the common bias is about 1 cent. |
| Tuba | 1 | Check repeated attack limiting against sustained upper-partial motion during recovery. |
| Bass recorder | 1 | Verify the late direction independently as the attack limiter expires. Spectral support becomes sparse. |
| Chromatic harmonica | 1 | Check whether phase agreement represents a fresh movement. The final error changes from +2.41 to about −0.45 cent with a different reference. |

An instrumented copy reproduced the original native output on all 120 diagnostic streams. All 74 cases already departed at the filtered stage. On 61 of them, the final output and the available filter readings agreed within 0.000001 cent from arrival to the end of the scoring window. In this selected group the raw candidate alone reached the strict band on only 26 trials. A stage can inherit an earlier error. This comparison cannot assign the cause to the Kalman update alone.

The historical reference combines a frozen, unshifted tracker output aligned to source time with the known input shift. A separate waveform estimate has an incomplete final triple in 12 of the 16 cases. Keep the original ledger unchanged. Report conflicting or missing acoustic evidence explicitly, and use controlled modulation for physical error and direction tests.

### Isolating the attack limit

A temporary diagnostic removed only the −1.60/+0.95-cent measurement clamp inside the active re-pluck branch in mono/strobe.cpp. The timer, lock checks and other protections remained. Replay covered the 74 departures and 247 strict holds, a selected set of 321 trials from 47 recordings.

| Diagnostic on selected trials | dev13 | Clamp removed |
| --- | ---: | ---: |
| Eligible among the 74 | 74 | 65 |
| Departures using each build's own clock | 74 | 65 |
| Departures after the original dev13 arrival | 74 | 74 |
| Terminal strict triples among the 74 | 39 | 36 |
| Retained strict holds among the 247 | 247 | 225 |
| Unresolved across all 321 | 16 | 17 |

The tuba ended at +0.16 cent instead of +2.42 cents. The alto recorder reversal reached about 9.63 cents of peak error instead of 7.11. The apparent reduction of nine departures came entirely from lost eligibility. Retain the attack limit for genuine attacks and isolate the evidence for rearming it on a continuing note.

### The missing control for reversal timing

The historical final segment begins 385 ms after onset. Each sign travels to an initial offset, holds it for 100 ms, then reverses over 105 ms. For each sign, a new control follows exactly the same history and keeps the first offset after 385 ms. The unmodified dev12 and dev13 probes each replayed 576 new controls, covering 96 sources, both signs and three settings. Input samples and native callbacks matched their reversing counterparts up to the branch point. Existing reversal captures were verified against their hashes.

Align each output to the same source time. For each sign, subtract its matched hold from the reversal and orient the result toward the commanded change. Average these two signed differences, retain each arm, and check against the unaligned callback clock. The paired difference measures the effect of introducing the reversal. The original score measures net movement since the last pre-turn reading. Both matter to a player.

| 100–240 ms after reversal begins | dev12 | dev13 |
| --- | ---: | ---: |
| Opposing net displacement, historical definition | 619 / 1,399 | 619 / 1,399 |
| Opposing response relative to matched holds | 79 / 1,395 | 79 / 1,395 |
| Weak response within ±0.1 cent | 215 | 209 |
| Correct response relative to matched holds | 1,101 | 1,107 |
| Missing matched comparisons | 4 | 4 |

Of the 619 historical opposing readings in dev13, 479 responded in the desired direction relative to the holds, 85 were weak, 54 still opposed the change and one lacked support. Among those 479, both individual arms had the right sign above 0.1 cent in 350. The new control also found 25 opposing readings outside the original 619. Only 287 of the 619 had a positive single-hop advance above 0.1 cent on the paired trace. An incremental response can coexist with visible lag. Use all measures side by side.

Among the 16 unresolved cases, 33 of 93 paired turn readings faced the wrong way under the original definition. All 108 paired readings in the final 450–600 ms window had the correct sign. Their mean absolute response error was 2.125 cents. Late settling needs a separate test of magnitude and common bias.

### Stationary and moving interference

The 270 original stationary trials retained zero late steps above 0.1 cent. The wider 660 stationary trials added 12 such steps. Two isolated excursions account for them across three modes, one in the fading-root branch around 1,082 Hz and one in the crossing branch around 166 Hz. The unison sweep added six steps on two three-line mixtures. These frequencies identify tests only. The independent harmonic channels stayed unchanged in the historical beat panel.

When both lines moved and the lower was stronger, 53 of 64 trials reached the midpoint by 240 ms. Upward overshoot above 1 cent rose from 0 to 15 of 192 observations. Opposing steps above 0.1 cent after stopping increased from 29 to 42 of 448. Reversing the level order gave only two midpoint successes in 64 trials on both builds.

## Implementation sequence

### 1. Freeze baselines and extend the suite

- Add the matched-hold study to the transfer tests. Add continue, stop, reverse and resume alternatives sharing an identical prefix. Vary the pause from zero through short pauses to a full settle. Retain the original clocks, both signs, and a neutral control. Measure the first sustained correct turn, time to cancel the previous error, midpoint and overshoot. Count a missing reading separately.
- Repeat the 74 primary departures and all new failures from nine input alignments. Retain the 324 historical alignments as a separate panel. Keep both the native arrival and a fixed dev13 arrival. Record additions, recoveries, duration beyond tolerance, peak, integrated absolute error, and the last three errors. Check persistence at two through five observations.
- Add controlled inputs with independently adjustable vibrato center, phase, depth, decay, inter-partial balance and beat timing. Include fixed frequencies with moving amplitudes, moving frequencies with fixed amplitudes and both together. Use two and three lines in both dominance orders. Evaluate separate components when only one moves. Do not assign a unique true pitch to unresolved mixtures.
- Reserve new source files by upstream hash in every family before comparing candidate tunings. Use arbitrary starting pitches, both sample rates, A4 from 390 to 490 Hz, semitone crossings, weak fundamentals, clipped tails, and Standard, Pro Strong and Basic. Preserve the existing microphone, pickup, preset and fixed-target controls. Separate true low-register recordings from transposed ones.
- Run dev12 and dev13 first. Record the exact input hashes, clocks and scoring code. The preliminary matched-hold study informs development and cannot serve as an unseen test.

### 2. Restore stationary micro-stability

In mono/strobe.cpp, trace the proposed and applied corrections from recoverMasked, phase crossing and loss of phase consensus. In mono/mono_engine.cpp record which measurement was actually published. Check whether the previous valid observations of the same harmonic orders support the new offset. Compare frequency and amplitude changes separately. For weak evidence, reduce an isolated correction using already available history. Strong coherent motion can pass immediately.

Bound the remaining offset by the live agreement and the distance the main track still has to travel. Reduce it as the main filter catches up. Retire stale evidence when a genuine new attack, different target, gap, reset or confirmed reversal occurs. Do not carry phase through a cancellation minimum. Re-establish evidence after it. Compare the two adjacent steps, net motion over two and three hops, total variation and physical error. Every runtime decision uses only current and previous audio.

### 3. Separate tracking lag from an opposing estimate

Use time-aligned slopes from the same partials and compare the latest short window with the longer estimate. The current localSlope centers are roughly 1.5 and 3 hops old. Account for the center time before combining the slopes. Check whether the latest motion persists in the same orders after allowing for stretch. Sparse high notes need a separate check on the resolved fundamental, with overlap and reattack protection.

If the new direction has independent support but the prior movement still dominates the output, reduce the influence of stale velocity in a parallel estimate. When amplitude balance moves without coherent pitch change, withhold the extra acceleration. At a real reversal, drop the old prediction promptly. Near a stop, taper the prediction in followSplit as the shorter estimate slows or the remaining gap closes. Evaluate the present 1.75 multiplier against a bounded adaptive prediction and a no-prediction control.

### 4. Address the earlier estimation errors

Log the candidate, re-pluck limit, median, phase estimate, fused observation, filtered carrier, correction and final output on a common clock. At each loss, separate evidence of a genuine new attack from a sustained onset flag. Measure rearming count, the duration of limiting and the agreement of underlying partials.

First evaluate a parallel observation before the final filter update and leave the existing note tracker and harmonic bank untouched. Test whether allowing fresh, coherent measurement on a continuing note closes the gap, especially after a deep level change. Compare independent alternatives for clamp rearming, short-window motion and correction retirement. Drop any candidate dependent on a note name, instrument ID, test timing or equal-tempered target. A newer observation may be accurate even when the frozen reference drifts. Flag such conflicts.

### 5. Select and verify

Compare individual changes, combinations and leave-one-out variants. Tune on the development set, then freeze the candidate before revealing the new reserved material. Show results by family, source, direction, level order, register and mode. Attribute repeated modes and alignments to their source. Report the per-source distribution alongside raw counts.

| Check | Proposed decision criterion |
| --- | --- |
| Original stops | Improve on 74 departures and 16 unresolved, with no increase in the five severe runs. Count genuine terminal recoveries separately. Keep at least 856 arrivals, 811 eligible, 754 terminal successes and 247 strict holds. Audit any lost member of each cohort. |
| Opposite-sign stops | Protect the separate 178 departures and 70 unresolved across 818 eligible trials, and improve where possible. Report both directions on the 718 pairs eligible in both arms. Preserve the 212 reflected strict holds. |
| Timing and response | Preserve or improve the primary 266.66 ms median and 453.92 ms 90th percentile on matched arrivals. Reduce the 619 historical reverse errors and 79 matched-hold errors without increasing weak or missing responses. Check raw movement, both directions and the 0–100 ms interval. |
| Fixed beats | Retain zero late steps over 0.1 cent on the original 270. Aim to restore the dev12 wide and unison counts of 4,551 and 2,060. Protect the minima, larger steps, variation and peak. |
| Moving beats | Preserve at least 53/64 midpoint successes for the lower-dominant pair. Reduce 15/192 upward overshoots and 42/448 post-stop opposing steps. Report the swapped envelopes separately and retain both individual component checks. |
| Natural motion | Aim to recover dev12's 61,752 opposing readings at the nearest alignment while preserving dev13's 59,757 correct readings. Check the delayed alignment too. Review each new reversal above 1 cent. These comparisons rely on spectral estimates and are diagnostic. |
| Detection and strobe | Repeat 69,390 starts over 3,247 excerpts, 71 groups and eight families, plus the supplementary panels. Compare note labels, misses, octave errors and acquisition time per stream, including C6–C8 and the range limits. Check all four harmonic outputs and their agreement with MONO. |
| Coverage | Repeat the 540 generated adjustments, 6,768 transfer replays, 8,782 interference tests, continuous tuning, 2,688 off-grid streams, level and range checks, unedited recordings, private captures and existing regression suites. Track all omitted or unsupported observations. |

A reduction obtained by later arrivals, lost tracking or fewer eligible comparisons is a failure. Favor demonstrated recovery across independent recordings. If the goals conflict, retain the independently validated changes and identify the remaining regressions in the report.

Keep the development version code at 19 and use 0.1.1-dev14 only when a build is selected. Leave POLY and the public history unchanged. Verify native rebuild, reset, streaming block sizes, sanitizer runs and package integrity. Document Android build and device checks separately from native host verification. Keep test data, records and results in the English Dev package.

## Reference material

All paths below are relative to the existing dev13 Dev package.

- docs/v0.1.1-dev13/DEVELOPMENT.md
- validation/v0.1.1-dev13/real/remaining.csv, scores.csv, after.csv and sensitivity.csv
- validation/v0.1.1-dev13/transfer/mirror/cross.csv.gz and trials.csv.gz
- validation/v0.1.1-dev13/safety/README.md and bank/README.md
- tests/v0.1.1-dev13/score.py and transfer/cross13.py
- tests/v0.1.1-dev10/probe.py for temporary native instrumentation

The matched-hold and clamp-removal studies were run in planning scratch. Their results are new and do not appear in the existing distribution. Integrate and rerun them with the formal dev14 baselines before selecting code.
