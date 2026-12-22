# MODEL 110 · MONO v0.0.13 development plan

**19 December 2026 · Baseline v0.0.12 · Proposed work**

The first change should give a newly struck pitch a way back into the candidate set when older notes are still ringing. Then test low-frequency alternatives against the observed partials, including cases where the tracker is already following the wrong pitch. Treat tuning lag as a separate change with its own rollback decision.

The app, version history and maintained test suite remain at v0.0.12. This plan includes additional offline measurements of that version. All v0.0.13 targets below are proposals.

## 1. What the two recordings establish

Both phone captures used Standard suppression, automatic chromatic MONO, MIC and A4 = 440 Hz. Strong is an additional host replay for the Basic default and Pro Strong. The decoded soundtracks can differ from the microphone buffers that the app processed. A phone reading, an acoustic estimate and a host result are three different observations.

The reference driver used 48 kHz mono float, 256-sample MIC gain blocks and 1,144-sample analysis hops, about 23.83 ms. Nine alignments add 0 through 2,048 leading silent samples in increments of 256. Each starts a new tuner. Times refer to the video clock with audio presentation timestamps accounted for. The nine alignments sample sensitivity on one performance. They cannot establish a population error rate.

### Baseline on complete recordings

| Measure | Standard | Strong |
|---|---:|---:|
| Kalimba 2602, strict matches over 188 attacks × 9 | 1,457/1,692 | 1,465/1,692 |
| Strict, excluding six uncertain labels | 1,439/1,638 | 1,446/1,638 |
| Strict, 156 changes excluding repeats | 1,206/1,404 | 1,206/1,404 |
| Strict, 67 changes with under 400 ms to the next strike | 474/603 | 469/603 |
| Matches with the existing grace period | 1,477/1,692 | 1,483/1,692 |
| Chromaharp 2603, midpoint crossed in 34 turns × 9 | 285/306 | 292/306 |
| Median / 90th percentile of successful crossings, ms | 199 / 395 | 202 / 495 |
| At least 500 ms late / no crossing | 19 / 21 | 27 / 14 |
| Crossed in under 500 ms | 266/306 | 265/306 |

Strict acquisition requires three consecutive published readings within 50 cents of the measured guide before the next attack or 500 ms, whichever comes first. The secondary rule permits up to 100 ms past the next attack within the 500 ms cap, except before a repeated note. Repeats can inherit the preceding pitch. Report already-present readings separately. Score acquisition time at the third reading.

For a tuning turn, use the first of three consecutive readings past the geometric midpoint in the direction of travel, within the existing bounded frequency window. Compare it with the corresponding crossing of a selected acoustic partial divided by its order. Keep both the annotated component and a second component for sensitivity analysis. Time to cross is distinct from settling and from end-to-end device latency.

### Where the false readings recur

Each cell shows **alignments with three consecutive suspect readings out of nine · suspect hops / total hops**. A hop is one engine update. A crop starts fresh at the indicated video time. The bands are local diagnostic windows, never product thresholds.

| Recording, interval in seconds and suspect band | Full Standard | Full Strong | Fresh start | Cropped Standard | Cropped Strong |
|---|---:|---:|---:|---:|---:|
| Kalimba 27.83–28.83, 76–143 Hz | 2 · 8/378 | 3 · 51/378 | 27.42 | 9 · 347/378 | 9 · 295/378 |
| Kalimba 112.20–112.62, 211–228 Hz | 0 · 0/158 | 0 · 0/158 | 111.90 | 9 · 39/158 | 8 · 55/158 |
| Chromaharp 154.90–158.30, 121–137 Hz | 0 · 2/1,284 | 0 · 4/1,284 | 152.00 | 6 · 268/1,284 | 0 · 4/1,284 |
| Chromaharp 33.65–36.52, 975–1,080 Hz | 9 · 292/1,084 | 8 · 417/1,084 | 32.00 | 9 · 371/1,083 | 9 · 530/1,083 |
| Chromaharp 119.95–122.76, 54–61 Hz | 0 · 0/1,061 | 0 · 0/1,061 | 118.35 | 0 · 0/1,061 | 0 · 0/1,061 |

The kalimba low band after a cut at 27.42 s also appears at **3/9 and 79/378** in Standard when the original block and hop alignment is restored. The 130 Hz harp case similarly gives **1/9 and 9/1,284**. Preserving sample alignment changes the amount of silent warm-up. Gain, tracked history, floor estimates and the analysis schedule can all change. Keep all three protocols separate.

## 2. Where to intervene

Temporary host builds logged valid observations just before sub-bass merging, immediately before the HMM, the HMM winner, the filtered estimate and the published result. Checks compared the ordinary output with the v0.0.12 driver on the same audio. The HMM is the temporal note selector. A missing observation there can coexist with a strong spectral peak upstream.

### A. Recover independent attacks first

In the kalimba cut at 27.42 s, the remaining F4, A4 and C5 lines near 347, 438 and 522 Hz can fit roughly the fourth through sixth harmonics of 87 Hz. The subsequent E5 and G5 become prominent in the soundtrack. The previous notes have independent attack histories.

| New strike and interval | Standard hops with a matching HMM input | Strong hops with a matching HMM input | Matching published hops in either mode |
|---|---:|---:|---:|
| E5, 657.23 Hz, 27.907–28.272 s | 0/138 | 0/138 | 0 |
| G5, 784.61 Hz, 28.272–28.732 s | 0/174 | 25/174 | 0 |

In Standard the same 312 hops also lacked a matching candidate immediately before sub-bass merging. The unpadded run already had an 87 Hz alternative at that stage. A veto confined to the sub-bass path would leave the real pitches missing. In Strong, some G5 candidates persisted through scoring and still lost the selection.

1. Trace peak discovery, seed rejection, observation merging, prior-note suppression and HMM transition cost on failed and successful alignments. Confirm that the same peak is visible in the engine input before changing a gate.
2. In `mono/attack.cpp`, `scoring.cpp` and `legato.cpp`, evaluate a short history of measured lines independent of the current winner. Compare the local pre-rise level with the new line, the decay of existing lines and agreement between short and middle windows. Keep a bounded pre-rise reference while the peak sharpens.
3. First log the proposed candidate without changing scores. Then test nomination alone, followed by a separate, short-lived change to the transition cost only where the new observation survives and still loses. Allow sparse, non-harmonic tines. Require independent evidence before treating an existing bright partial as a new attack.
4. A newly audible line must supply the proposed frequency. Reset evidence on discontinuity, input or mode changes, expiry, a contradictory attack or a cleared track. A short history must never keep a silent note alive.

Use the A5 at 95.667 s over the D5 tail and the B4 at 111.727 s beside C5 as independent checks. Both were missed in every full replay in both modes. Preserve the following E5 at 111.962 s and the earlier successful F4 to G4 changes. Also revisit the E4 to F4 losses at 82.591 and 86.897 s in recording 2599.

### B. Distinguish a divided series from a real bass

A separate failure occurs when several components of a single string all fit higher orders of a false lower note. In the Standard harp cut at 152 s, **76 of the 268 suspect 121–137 Hz frames** also had a candidate within 50 cents of 391 Hz at the HMM input. At 155.218 s in the unpadded run, the 392 Hz observation scored about 4.3 against 3.6 for 131 Hz, and the selector chose 131 Hz. In other frames the higher candidate had disappeared. A global change to the hysteresis would affect many correct holds.

- Compare both explanations before committing a transition. Count distinct observed lines once, including peaks seen in multiple analysis windows. Ask whether the putative lower note has support outside the orders shared with the higher explanation. Include common pitch motion, independent amplitude rises, inharmonicity and the age of each line.
- Separate staggered attacks from a single rising and decaying series. A pattern close to orders 4, 5 and 6 can be a legitimate missing fundamental. Absent 1f alone cannot reject bass. If the same measured components support both hypotheses without a reliable distinction, preserve the existing decision.
- Test entry prevention separately from recovery after a lock. On recovery, require a measured alternative and fresh supporting evidence. Allow a transfer even after the wrong low note has become the anchor. A previous pitch or an integer multiple by itself cannot authorize a switch.
- Inspect `mono/bass.cpp`, `persistence.cpp`, `attack.cpp`, `transitions.cpp`, `selection.cpp` and `tracker.cpp` at the merge and decision boundaries. The existing narrow safeguards for sub-68 Hz overlaps and sparse pairs below about 80 Hz address different cases. Keep the current low-bass recovery in `octave_decision.cpp` independently testable.

### C. Keep a fading partial from becoming a new treble note

The chromaharp line around 250–257 Hz moves with components near its third and fourth orders. In the 32 s cut, a candidate near 257 Hz survived to the selector on only 2 of the 371 suspect Standard hops and 2 of 530 Strong hops. At 34.550 s in the unpadded Standard cut, the filtered pitch was around 1,032 Hz while the final published pitch was near 257 Hz. The existing post-selection recovery already helps intermittently.

- Compare the last supported root with newly proposed upper lines before committing a switch. Permit modest string stiffness. Verify whether multiple partials moved together and whether the upper line has a distinct attack or an independent partial family. Measure support expiry during decay.
- Test changes in `transitions.cpp`, `treble_guard.cpp` and `octave_decision.cpp` independently. Inspect raw selection, published pitch and 1f–4f records for the same hop. Avoid counting post-selection recovery as successful tracker entry.
- At 83.40–83.80 s the kalimba briefly shows about 2.51 kHz over G4 and E4. Its bright mode is inharmonic. Test independent lower-line evidence here without assuming an integer ratio. Preserve genuine upper attacks, including a faint new attack exactly four times the ringing pitch.
- If usable root evidence has expired, a blank is preferable to an invented pitch. Count blanks separately through the fade. Require improved pitch coverage while the acoustic guide is reliable.

### D. Reduce the long delays during real tuning

At 61.063 s the 181.5 to 189.2 Hz turn crosses its acoustic midpoint. At 105.013 s the 151 to 163 Hz turn does the same. The table compares the first qualifying midpoint crossings, in ms after the acoustic guide. Each row uses a complete stream from its beginning through the event.

| Standard replay | HMM winner | Filtered pitch | Published pitch |
|---|---:|---:|---:|
| 61 s, no padding | 107 | 203 | 203 |
| 61 s, 256 samples of padding | 174 | 865 | 865 |
| 105 s, no padding | 106 | 201 | 201 |
| 105 s, 256 samples of padding | 220 | 1,102 | 1,102 |

Across those two turns, 6 Standard and 9 Strong replays took at least 500 ms. In all 15, the HMM had crossed within 230 ms. The filtered and final crossing times matched. These results locate the delay after pitch selection for those examples. They do not establish which guard should change.

The instrumented driver reproduced the ordinary chromaharp CSV byte for byte on all 18 complete streams, covering 179,026 hops. Across the 34 turns, **13 of 19 late Standard crossings and 21 of 27 late Strong crossings** already had a winning pitch past the midpoint within 300 ms. Among turns with no published crossing, the winning pitch still crossed within 300 ms in 14/21 and 13/14 trials. All six remaining late Standard crossings belong to the turn at 196.785 s, where selection itself was already late. Diagnose that turn separately.

Use **167.96 s** as the primary test for a stalled output. During a 372 to 378 Hz turn, the winner crossed about 375 Hz in 138–249 ms in all nine alignments per mode. Only one alignment in each mode crossed at the published output by 169.20 s. At 169.038 s, unpadded Standard selected 378.01 Hz and published 373.03 Hz. The original phone display crossed in about 253 ms. This is a repeatable host failure and an important example of a device and replay disagreeing in the opposite direction.

1. Record the median estimator, phase agreement, crest count, overlap and re-pluck counters, fused cents, slew evidence, Kalman state, `commonNull` and the eligibility of `followContinuingOutput` in `mono/strobe.cpp`. Compare fast and slow alignments of the same turn. Test whether a new onset flag, a real second note, a clamp or stale phase evidence accounts for the difference.
2. Prototype a bounded correction to an already voiced output first. Require a consistent direction across successive independent observations and agreement between multiple moving partials or an independently confirmed phase trajectory. Keep detector state and transition decisions untouched in this experiment. Verify that the next hop receives the original detector state.
3. Cancel the correction on a common amplitude null, phase reversal, contradictory motion, a separate attack, overlapping independent notes, lost evidence or a discontinuity. Require fresh agreement after recovery. Keep the existing slow fine-turn path, strobe phase continuity and independently measured band directions.
4. Exercise the descending turn near 213 s, small peg turns, stops, reversals, vibrato, re-plucks, unequal decay and a genuine turn through a beat minimum. Measure crossing, settlement, overshoot, incorrect direction and any return to the old pitch. A correction that only advances the number while the strobe lags fails.

### E. Separate unresolved phone observations

| Phone observation | Next discriminating check |
|---|---|
| Harp near 174 Hz appears near 87, 34.8 and 58 Hz. About 58 Hz persists from 119.96 to 122.76 s. | The 58 Hz hold did not recur in the listed replays. Test reduced fundamental levels, altered start history and measured input gain. Keep the phone case open. |
| Kalimba 219 Hz followed by a blank from roughly 112.61 to 114.64 s | The crop reproduces the brief low reading. Full Standard playback acquires D5, G5 and F5 on every alignment. Score the low reading and the long blank independently. |
| Harp 173.95–174.86 s, acoustic 1f about 389.45 Hz, phone about 393.95 Hz, outer band often moving left | Full Standard replay medians were 389.49–389.58 Hz. Match the device sample sequence, accepted frame, target, cents, 1f confidence and actual band source. Distinguish a genuine difference between partials from stale rendering or fallback. |

Use the existing debug-only `device_trace.cpp` and app polling records first. If they cannot distinguish a measured band from a fallback, add only the necessary debug fields. No recording or debug logging in the release path. Do not force 1f to agree with the main number. A simulated reduction in a related frequency band cannot close a phone-only observation.

## 3. Proposed acceptance criteria

The numerical improvements are engineering targets chosen before prototyping. Treat the regression checks as proposed release conditions. If a change misses its target, report the shortfall and keep that change separable. If a protection fails, isolate or revert the responsible change and rerun the combined build.

| Priority and unit | v0.0.12 Standard / Strong | Proposed target for v0.0.13 |
|---|---|---|
| A · 27.42 s kalimba crop, suspect low hops out of 378 | 347 / 295 | At most 173 / 147 and at most four affected starts per mode |
| A · E5 and G5 in the same crop, each out of nine strict hits per mode | Both 0 / 0 | At least five starts per note in each mode. Blank hops at most 24 / 67 of 312 |
| A · A5 and B4 across full replays, 18 trials per mode | 0 / 0 | Recover at least six per mode, including both notes. Keep the next strike |
| B · 152 s harp crop, suspect low hops out of 1,284 | 268 / 4 | At most 134 / 4. Affected starts at most 3 / 0. Increase Standard near-391 Hz hops from 846 to at least 946 and retain Strong at 1,241 or better |
| C · Full harp 33.65–36.52 s, suspect high hops out of 1,084 | 292 / 417 | At most 146 / 208. Improve the reliable early portion and reduce the longest high run. Report the late fade separately |
| C · Full kalimba 83.40–83.80 s, bright-mode hops out of 151 | 110 / 108 | At most 55 / 54. Raise guide matches from 24 / 28 to at least 60 in each mode |
| D · Full harp turns, crossing delay ≥500 ms | 19 / 27 | At most 13 / 18. Preserve every previously crossed turn and offset. Target at least 272 / 274 timely crossings of 306 |
| D · 167.96 s turn, published before the window closes | 1/9 in each mode | Target at least 6/9 within 500 ms per mode. Preserve the successful alignment and check the endpoint |
| D · Missing crossings and 90th percentile | 21 / 14 missing, 395 / 495 ms | No increase in misses or 90th percentile on common hits. Report median, 90th percentile and worst case on both common hits and all hits |

For the 391 Hz comparison use a broad ±50-cent register check only. It cannot certify accurate fine tuning. For the early harp portion, freeze the moving acoustic guide through 35.30 s and a confidence mask before changing the detector. For the bright kalimba case, switch the guide from G4 to E4 at 83.682 s. Report correct, previous-note, other wrong, suspect and blank hops with mutually exclusive bins. A reduction in suspect hops accompanied only by silence or a different wrong pitch earns no credit.

### Protections that apply to every accepted change

- Keep the full-stream counts in section 1 or better, including fast changes and the 182 higher-confidence labels. Report paired gains and losses by note, source, profile and alignment. Track the longest uninterrupted error, recovery after the first wrong lock, delayed acquisition by more than one hop, early false triggers and later reversions. Review every repeatedly lost attack even if totals rise.
- Preserve recording 2599 at 1,244 / 1,237 strict matches of 1,314 and 384 / 376 fast matches of 441 or better. Keep its three bright-strike windows at or below 33 / 39 suspect hops of 615. Keep the independent 232-change panel at or above 183 / 180 stable acquisitions with the 88 controls intact. Identify previously examined sources as regression material.
- Preserve direct recordings at 3,011 / 2,918 stable acquisitions of 3,191 and transformed material at 4,687 / 4,421 of 5,252. Check all eight families separately. Preserve C6–C8 at 456 / 447 of 500 real clips, the piano at 331 / 358 of 450 and louder C8 at 34/36 per profile. Track weak C8 separately at 16 / 0 of 27. Include rapid short plucks, clean upper octaves and the 1,432 boundary cases across A4 = 390–490 Hz.
- Maintain the 738 recorded-source motion trials at 499 crossings and 384 strict settlements or better. Protect the 96/164 fine changes and 170/386 treble settlements. Compare paired timing with the 162.62 ms recorded-source and 91 ms synthetic MIC baseline medians. Require an explanation and a rerun for a systematic delay or a new directional error on any protected group.
- Keep fixed-pitch AM trough failures at 0/2,948 for missing readings or deviations over five cents. Also check the tighter one-cent counts of 96 / 97. Keep two-tone trough excursions over 0.5 cents outside the physical interval at or below 51 / 35 of 513 and the worst excursions at or below 16.96 / 18.83 cents. Review 1f–4f individually, including phase resets and reversals. The field dips around 70.13, 70.45 and 190.76 s are partial-level checks. They cannot replace controlled deep beat minima.
- Require zero new sustained octave or divided-bass locks on previously successful critical controls. Preserve the 24/24 genuine upper attacks and the 24 clean re-strikes. Report the known second-harmonic surge and modulation failures separately. Run the 259 daily and 250 active legacy checks, and list unavailable inputs explicitly. Keep POLY and preset behavior under regression checks.

## 4. Build and validation order

1. **Freeze before coding.** Add the two recording manifests, hashes, sample clocks, measured labels, 34 turns, ambiguity flags, scoring rules and v0.0.12 traces to the private suite. Recreate full, aligned-cut and fresh-cut inputs for both modes. Retain raw per-window results. Run the existing six input trims of −24, −18, −12, −6, +6 and +12 dB separately from the primary comparison, and record clipping. Reserve 73 and 421 samples as additional alignment stress tests.
2. **Build matched controls.** Pair a single bass with weak or absent 1f against separately excited lines at the same nominal partial frequencies. Vary relative timing, detuning, decay and lower-note evidence. Include actual C0–C2 bass, legitimate downward leaps, 2-to-3 and 4-to-5-to-6 relationships, bright plucks, genuine high notes and a continuing string whose fourth partial swells. Test MIC and direct or pickup paths. Reserve previously unexamined source recordings where available. A transformed copy of a reviewed source is a robustness check.
3. **Implement and compare A, then B, then C.** Preserve a baseline build and separate switches in the host experiments for nomination, selection, recovery and upper-line handling. Compare each alone and in combination. Adjust only the step demonstrated to be losing evidence. Recheck after removing diagnostic code.
4. **Try D independently.** Start from the accepted detection build. For an output-only experiment, verify identical candidate, winner, voicing and next-hop detector streams. If it harms beat stability, clean treble, slow turns or strobe continuity, ship the validated detection work separately and leave the response change pending.
5. **Verify and package only accepted changes.** Repeat paired comparisons from a clean build. Check warnings, sanitizers, state reset, call-time tails and allocations. Prioritize detection accuracy while avoiding redundant per-frame analysis. Compare Android behavior on a device when available and explicitly identify any unverified platform steps.

Keep substantial new logic in ordinary C++ translation units registered in `core_sources.cmake`. No implementation fragments, instrument-specific frequency gates, special cases keyed to recording time, general noise-gate relaxation, response-mode switch, UI redesign or POLY feature work are planned.

Once validated, set versionCode 13 and versionName 0.0.13. Record only shipped changes in both in-app history languages. Keep the short app README and the ignored local SDK configuration in the app-only source ZIP. Keep English development records, the test suite and paired results in the separate development ZIP. Store results under `validation/v013`. Exclude private recordings, host binaries and temporary observers from both distributions.
