# Instrument Tuner 110 · v0.1.1-dev17 development plan

24 December 2026 · MONO · Proposed work, before any dev17 product change

**Recommendation.** Keep dev16 as the comparison build. First isolate the abrupt return to the filtered pitch when the fundamental correction stops. Then reduce unnecessary corrections during fine motion. Investigate the remaining original failures in a separate experiment. A change to the root blend alone cannot reach most of those failures.

The analysis uses the delivered dev16 app (local 48fca19) and kit (747e360), plus dev15 develop edb2977. The identifiers refer to the analysis workspace. The development ZIP files contain equivalent sources. The selected dev16 host core digest starts with 42106501448b. No dev17 Android build, release decision or live-device measurement is implied.

## 1. Evidence and limits

### What actually changed

The frozen dev15-control panels contain 25,920 movements at nine starts and 17,280 movements at six sizes. They share 2,880 originals. A further 3,024 trials repeat affected additional size and path combinations at the other eight starts. That final panel was selected after seeing changes. The union of 43,344 unique movement conditions is useful for finding mechanisms. Its failure rate cannot be generalized to new sources.

The study reproduced all 1,446 changed native traces and 650 additional traces where only the matching untreated control changed. The observer output matched the recorded dev16 digest on every replay. On the changed movements we also ran a build with the early clamped blend disabled and a build with the root crossing correction disabled. Every non-pitch column matched in this comparison.

| Isolated route matching the dev16 output | Changed traces | Interpretation |
| --- | ---: | --- |
| reconcileRoot in mono/settling.cpp | 1,434 | All 99 new fine departures and the 55 resolved cases on the nine-start panel |
| Small-gap clampedResidual in mono/strobe.cpp | 12 | One electric guitar, including the four prevented fine departures at the original start |
| Required both changes | 0 | Applies to these changed inputs only |

Keep the early clamped blend fixed for the first experiment. Verify it independently on the wider regression suite before retaining it.

### A. Loss of support near the eight-cent limit

A new jump means that adjacent supported displays move by more than 5 cents in dev16 while the dev15 step at the same input sample was at most 5 cents. A sustained miss requires three consecutive readings. A one-frame reversal requires a change of direction. The three measures capture different behavior.

On the root-edited movement traces there were **53 new jumps** over 5 cents in the scoring window. Six occurred on the six-size panel and 47 on its targeted repeats. All were distinct waveforms from one Standard-mode hang drum, plk_han_064_013. The movements were −1, −3, −5 and −10 cents. This is a concentrated risk, not an estimate of its frequency in all instruments.

The instrumented replay reproduced the production output. At all 53 jumps the first blocking condition on the following hop was the absolute candidate-to-carrier gap reaching 8 cents. The median previous positive correction was 7.189 cents. The median absolute display step went from 1.377 to 8.505 cents. The maximum was 9.157 cents. The median is computed independently for each quantity. The displayed pitch had stayed near the fundamental while the underlying carrier kept moving. Dropping the correction exposed that difference in one hop.

Of 18 newly unresolved movements across the two size panels, 15 coincided with this guard, one with disagreement between the root slope and the candidate, and two began while the correction was still active. All 18 had lacked arrival in dev15. Twelve jump cases at −1 cent never arrived in either build. A post-arrival score alone misses them.

A purely offline test of a linear gain taper before the cutoff shows the danger of treating a smaller step as a recovery. The 157 selected movements all had at least one applied root gap above 4 cents on this same recording. Counts of steps are events. The remaining columns count movements.

| Start of taper to zero at 8 cents | New steps >5 c | Arrivals | Departures | Unresolved | Sustained >5 c |
| --- | ---: | ---: | ---: | ---: | ---: |
| dev16 unchanged | 53 | 145 | 40 | 40 | 40 |
| 7 c | 61 | 145 | 64 | 64 | 54 |
| 6 c | 47 | 145 | 102 | 102 | 61 |
| 4 c | 5 | 128 | 124 | 118 | 67 |

Reject a taper alone. A higher cutoff could merely postpone a larger jump. Test the divergent carrier and the quality of current measurements before changing any limit.

### B. Fine turns need separate denominators

At 0.5 and 1 cent the historical tolerance is ±0.125 and ±0.25 cent. The six-size panel had nine new departures and four removals. The selected follow-up had 90 new departures and no removals. Of these 99 added cases, 98 came from plk_cg_058_014. Settings share source waveforms. For example, the 46 common failures below represent just 24 distinct PCM inputs.

| New fine departures | Previously eligible | First arrival in dev16 |
| --- | ---: | ---: |
| Original position plus extra starts | 6 + 40 | 3 + 50 |
| First bad sample on entry / renewal / release | 16 / 30 / 0 | 0 / 34 / 19 |
| Full-window mean absolute error, dev15 → dev16 | 0.161 → 0.315 c | 0.865 → 0.417 c |
| Final strict triple, dev16 | 45 of 46 | 0 of 53 |
| Departures using dev16's own control | 5 of 46 | 53 of 53 |

For all 46 common cases, the three readings that established departure in dev16 were inside the tolerance in dev15. All three received correction in dev16. Strict holds were lost on 44 of these movements. Eight additional fine holds were lost without a new departure. On the 53 newly arrived cases, the correction enabled a real gain in the relative score, followed by loss of support. Removing those arrivals would cosmetically lower the count.

The choice of reference matters. With dev16's untreated control, the 46 shared losses fall to five, while the dev15 movement outputs scored against that same control show 38 departures. The control also moves. Use the frozen dev15 control for continuity, plus both cross-comparisons. On the 540 changed, supported readings of those 46 cases, the first-partial proxy gives 0.413 → 0.454 cent at zero offset and 0.422 → 0.362 at a 48 ms offset. Neither proxy is a ground truth. Do not select a lag after seeing a favorable outcome.

The median peak correction in these 46 cases was 0.423 cent and the median total absolute movement in the scoring window rose from 0.216 to 0.954 cent. In 303 movements whose unresolved flag disappeared across the deduplicated union, the median peak correction was 2.328 cents. Of these, 279 ended with a strict triple. The other 24 illustrate why final confirmation must be checked separately. There is overlap in the distributions. Peak correction is measured after the fact and must never be used as an online feature.

### C. Response to a turn and shared displacement can move in opposite directions

Pair the two signs at the same source time. Compare the midpoint of their outputs with the midpoint of aligned untreated controls. Separately subtract the imposed half-difference from the output half-difference. All values below are means of absolute errors in cents over supported pairs, among conditions with a changed motion trace. There are 19 requested source times per pair. Partial coverage is retained.

| Selected pairs | Supported samples | Midpoint error dev15 → dev16 | Response error dev15 → dev16 |
| --- | ---: | ---: | ---: |
| 336 fine | 6,381 | 0.200 → 0.261 | 0.617 → 0.513 |
| 909 larger | 17,233 | 1.337 → 1.023 | 2.354 → 2.427 |
| 42 pairs containing the 46 shared fine losses | 795 | 0.198 → 0.228 | 0.267 → 0.241 |

The third row is a subset. A correction may follow the imposed movement better and simultaneously move both signs away from a common center. A global increase in smoothing is unlikely to preserve both properties.

A second diagnostic held the original dev16 decisions fixed and changed just the displayed correction at each root publication. A half-gain replay lost 46 dev16 arrivals in the fine size panels, and a two-hop ramp from zero raised the 46 common losses to 66. Multiplying by a linear weight from zero at 0.5 cent to full at 1.5 cents, based on the largest absolute candidate gap in the current and previous two consecutive supported hops, removed the 46 common losses and the 52 lost holds. It also lost 35 dev16 fine arrivals and worsened unresolved counts on the six-size panel from 637 to 641. This is a rejected diagnostic. Weighting based only on the size of the gap cannot tell whether a small real adjustment needs help.

### D. The remaining historical failures need a separate investigation

All 67 original unresolved dev16 cases have byte-identical dev15 and dev16 streams. They cover 18 sources. The final sample was behind by over one cent on 34, ahead on 12, in the strict band without a final triple on 15, within one cent but outside the strict band on two and insufficiently supported on four. Do not count missing evidence as a pitch correction opportunity.

At the first departure triple, 49 cases had three out-of-band raw estimates. In 35 of those the fused estimates were also out throughout. In the other 14 at least one fused reading was in band. Nine cases had an in-band raw reading but all fused readings out. The other nine comprise two with in-band evidence at both stages and seven with missing evidence. Only 15 of 67 had a measurable change due to the limiter in this triple. These are stage associations. The effective analysis times differ.

| Diagnostic target | Current observation | Experiment |
| --- | --- | --- |
| Piccolo and alto recorder | 12 + 9 unresolved. All 12 piccolo triples were out at raw and fused stages. All nine recorder triples had some in-band fused evidence. | Align raw and fused estimates at their effective times. Separate partial selection from filter lag. Check register and alias margins. |
| Tuba, −3 cents | Seven severe events on one note. Six show a numerical limiter effect. | Reconstruct the unclipped trajectory at the same timestamps. Compare clipping, median and phase consensus, including opposite-direction controls. |
| Piano | Seven unresolved, all lagging by the endpoint criterion. | Test decay and plateau behavior. Retain the nine previously exposed D♭2 failures under the inherited guide. |
| Bowed instruments | 72 of the 212 most start-sensitive fully supported conditions. | Trace the first differing decision across adjacent starts. Separate natural vibrato and tremolo from a change in the estimated partial. |

Only 34 of the 46 large signed endpoint errors had a supported first partial at all five time offsets from 0 to 96 ms. Just five retained the same error direction and exceeded 1 cent at every offset. This strict sensitivity test does not exonerate the remaining cases. Use known trajectories to establish timing before modifying the tracking loop.

Only 24 of the 2,112 fully supported nine-start conditions changed RMS dispersion by more than 1e−9 cent, including two in the worst 212. The 768 incomplete conditions require a separate support report. The P90 remained 3.72219 cents. Improving this tail requires looking outside the current correction path.

## 2. Development sequence

### Phase 0 · Freeze tests before changing production code

1. Keep the original 2,880 scorer and both dev13 and dev15 untreated guides. Reproduce dev15 and dev16 hashes and aggregate counts. Use dev14 for the original and inherited comparisons. Keep 100–600 ms and the original three-reading and tolerance rules. Report all trials, common eligible trials, fixed dev15 arrival clocks, and net eligibility changes.
2. Promote the 53 jump cases, 46 common fine losses, 53 newly arrived fine cases, 52 lost fine holds, 18 newly unresolved cases and 303 resolved cases to named lists. They overlap. Always rerun the full panels. Score true physical intervals, step amplitude, cumulative travel, duration outside tolerance, maximum and terminal errors independently of arrival.
3. Cross every size and every start on all 96 sources for the two finalists. This is 155,520 signed movements per build, with the current 43,344 as a subset. Cache identical PCM and mode inputs, and score each panel separately. On intermediate builds use the 43,344 existing conditions, then the full matrix for the six affected sources and each newly affected source.
4. Add a side-channel observer that logs the actual evaluation order, current candidate, uncorrected pitch, time of each estimator, target, harmonic levels, slope spread, velocity, clamp amount, applied offset and reason for stopping. Measure the raw and displayed divergence before and after every publish. Assert complete production output equality with instrumentation.
5. Generate known-frequency tones with independent fundamental motion and evolving harmonic envelopes. Cross stationary, genuine drift, fine ±0.3/0.5/0.75/1-cent motion, larger turns and reversals with strong or weak fundamentals, modest or stretched upper partials, decay, vibrato and beat minima. Sweep measured gaps through 8 cents in both directions, including a return on the next hop. Keep 44.1 and 48 kHz, irregular callback sizes, cold starts and altered pre-roll separate. Test complete original-speed 900 and 1,200 ms tails on sufficiently long input. Do not manufacture successful returns by padding.

### Phase 1 · Resolve the abrupt handoff first

Work in mono/settling.cpp and the final publication check in mono/mono_engine.cpp. Keep the tracking state and all four strobe channels read-only. Log earlier positions from two hops before the first correction through at least ten hops after the last one.

- Compare the uncorrected estimate with the continuing first partial, independent phase track and upper orders under measured changes of relative level. Identify the earliest point where the carrier drifts toward another partial. Include a same-pitch envelope swap and a genuine bend with the same envelope.
- Test whether a separate estimate computed from current supported measurements can bridge the crossing. Require ongoing agreement of the first-partial slope, phase and fresh spectral evidence. Treat a rising discrepancy as a request to reassess reliability. Evaluate a separate veto if an alternative order becomes dominant. Preserve the current limit in a control arm. A proposed extension must demonstrate that the same discontinuity does not recur later.
- If a safe crossing is infeasible, keep the guard and investigate the upstream estimator in an isolated experiment. Do not freeze the last frequency, extend an offset for a fixed timer, force pitch through missing evidence or add a second continuous pitch engine. A genuine change of note, attack, reset, loss of tracking or unsupported input must invalidate any continuation.
- Compare jumps at matched times and over the entire transition. Count delayed jumps up to the next turn and report the largest aligned step even when neither version arrives. Do not reward a reduction caused by fewer valid callbacks.

### Phase 2 · Reduce small false movements without losing genuine turns

Run separately against unchanged dev16 before combining with Phase 1. Preserve the early clamped blend and its +19-cent electric-guitar guard cases.

- Measure the motion accumulated by the uncorrected pitch and the same partial over trailing, time-aligned intervals. Compare a stationary carrier with changing partial balance against a coherent small turn. Use only prior and current evidence. A near-zero velocity at the crossing alone is insufficient.
- Compare two proposals. The first requires confirmation of an increasing separation before assigning the whole residual. The second weights the residual by the uncertainty of repeated same-order estimates and recent coherent carrier travel. Prefer bounded continuity while the measurements agree. Track entry, renewal, release and re-entry separately. Do not encode source identity, mode, command size, nominal note, test clock, future peak or scoring tolerance in the algorithm.
- Inspect every prior hit lost, every new arrival followed by departure and each newly eligible failure. Evaluate both signs against fixed and own controls, with a fixed control as the primary reference. Keep the differential response improvement while testing whether the midpoint shift shrinks. Compare A only, B only and the combined build from sample zero.

### Phase 3 · Trace untouched failures and start dispersion

Start with read-only probes on the four groups in section 1D. Use a matched neighbor with the same recording, displacement and profile at each failing start. Check first divergent frame, onset and state initialization, threshold crossings, effective group delays and individual partial replacement. Add a causal estimator change only if the error survives timing alignment and known-frequency controls. Keep this branch optional and separately revertible. Do not increase the global downward gain or relax the attack clamp on aggregate evidence.

### Phase 4 · Freeze the candidate and confirm it independently

The proposed reserve.csv contains 120 distinct upstream files. No dev17 reserve scores have been measured. The balanced set has 12 recordings in each of eight families. There are 12 additional classical guitars and 12 additional hang drums. The 120 are disjoint from the 96 original settling recordings and 48 dev16 confirmation recordings by upstream digest. Earlier detection-bank exposure remains possible. Eleven free-reed files and four organ files overlap the earlier duet or off-grid rosters. Report both the full set and the 105-file subset, with the latter's limited family balance clearly identified.

Run ±0.5, 0.75, 1, 2.4, 3 and 5 cents over five paths and three settings. The balanced set has one fractional start per file, giving 17,280 movements. The target set uses five starts, giving 21,600. Count untreated and matched-dip controls separately. Use the rate, reference setting, initial displacement, gain and start samples in the reserve file. Hash and verify the rendered inputs before evaluating a candidate. Freeze the build before opening outcomes. If used to tune later, relabel the set as development data and replace it for confirmation.

Cluster by upstream recording, report all eight families and both signs, and repeat after excluding the largest contributor. For a general improvement claim, require improvement on multiple independent files, source-cluster uncertainty bounds supporting the direction and no reversal after removing the largest contributor. Otherwise describe the scope narrowly.

## 3. Proposed decision rules

These are proposed before implementation. The counts are engineering targets, not forecasts. If two versions make different trials eligible, compare both the transition rows and the complete denominator. Do not trade away a previously supported arrival or delay publication to improve a count.

| Endpoint | dev16 | Proposed dev17 target |
| --- | ---: | ---: |
| New >5-cent single steps versus dev15 on the 43,344 movements, around root publication | 53 | 0, with no comparable new step elsewhere |
| 53 original jump cases with dev16 arrival | 41 | Keep all 41 or improve, inspect all 12 previous misses |
| Shared-eligible new fine departures versus dev15 in the two size panels | 46 | ≤10 |
| Previously lost fine holds, six sizes and repeats | 52 | Recover ≥40 without new losses |
| Newly arrived fine cases followed by departure | 53 | Keep all 53 arrivals and restore a strict final triple in ≥27 |
| Newly unresolved downward cases, sizes and repeats | 18 | Keep all 18 arrivals and resolve ≥9 with final confirmation |
| Six sizes, fine departures / holds | 743 / 881 | ≤738 / ≥889 |
| Six sizes, all departures / unresolved | 1,610 / 637 | ≤1,610 / ≤637 |
| Nine starts, all departures / unresolved | 2,235 / 936 | ≤2,235 / ≤936 |
| Nine starts, eligible / strict holds | 14,901 / 4,465 | ≥14,901 / ≥4,465 |
| Nine starts, inherited other eight failures | 488 / 203 | ≤488 / ≤203 |
| Historical departures / unresolved / sustained >5 c | 232 / 67 / 19 | Preserve all three. Stretch goals 230 / 65 / 15 |
| Historical arrivals / eligible / final confirmations / holds | 1,715 / 1,632 / 1,454 / 460 | Maintain or improve each |
| Supported nine-start dispersion median / P90 | 0.44995 / 3.72219 c | No increase on fixed support, retain ≥2,112 full conditions |

The hard safety checks are preservation of detection, timing, target, observation support, interference protection and routing, plus elimination of the guard-induced >5-cent discontinuity without moving it in time. The other proposed improvements determine whether a candidate is worth promoting. Treat the release and small-turn experiments independently. If either fails a safety check, leave that portion out. Keep dev16 as the development baseline if the combined build is inconclusive.

### Regression checklist

- Reproduce 69,390 starts across 3,247 clips and 71 labels, 60,126 nominal locks and 9,090 of 10,944 C6–C8 locks. Compare all classifications, onset, target, tracking and optical streams directly. Replay 24,693 auxiliary trials.
- Retain the same 217 of 288 reversals and 513 of 1,152 continuous halfway events by 240 ms. Check all matched times, including medians 110.08 and 168.54 ms. Track response at true bends, the 216 harmonica interruptions and the D4 trombone plateau.
- Keep one-hop retreats above 1, 3 and 5 cents at or below 16,500 / 3,153 / 973 on the original 2,350,058 windows. Report 0.1 and 0.25-cent counts, two- to four-hop retreats and opposing travel. Compare the natural Kawai A5, kw_066_L, meta_050_1 and the D3 electric guitar. Recheck the off-grid −2-cent attack and the lost independent hang-drum hold. Target recovery without losing the +2-cent midpoint.
- Replay 9,694 interference streams, including 864 unisons. Keep late fixed unison steps above 1 cent ≤524 and near-dip steps ≤533. Include true motion through nulls and equal-pitch harmonic swaps. Run the 5,184 original stationary controls, 216 bass and 144 companion-tone controls, 2,688 off-grid cases, the 48-source confirmation roster and 93 field traces when available. Never fill in absent recordings or unsupported endpoints.
- Test both Android microphone rates, bridge chunking, reset, pickup, locked and preset targets, POLY and strobe equivalence. Preserve Basic and Pro settings, reference range, release history and versionCode 19 for development unless a separate distribution decision changes it. Set the two version labels only on implementation. Run sanitizers, the 20 host suites, an idle timing pass, Debug APK, unsigned Release APK and AAB checks on all three ABIs. Separate host results from live microphone latency, thermal and power checks. Never infer live results from a file.
- Ship a source-only project and a separate developer kit after validation. Include paired rows, hashes, adverse cases, all rejected trials and the confirmation status. Keep this plan and the analysis package separate from any future dev17 results.
