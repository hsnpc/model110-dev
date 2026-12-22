# MODEL 110 · v0.0.18 MONO development plan

December 22, 2026 · Archived proposal and v0.0.17 pre-study

[Implementation decisions](RELEASE.md) · [Completed validation](../../validation/v018/README.md)

This document records the proposal before candidate selection. The release report identifies the measurements actually performed.

**Decision.** Start with the evidence for a finished tuning movement. Separate delayed arrival from a reversal after arrival. Then address two places where an upper partial can survive a fade. Preserve prompt recognition of a genuine new note, including an octave leap. Keep automatic MONO, the existing sensitivity profiles and the current reference range. Leave POLY, the response selector and UI behavior alone.

[How to reproduce](../../tests/release18/prestudy/REPLAY.md) · [Recorded endpoints](../../tests/release18/prestudy/results/field-summary.csv) · [Controlled turns](../../tests/release18/prestudy/results/am-summary.csv) · [Late queue](../../tests/release18/prestudy/results/late-queue.csv) · [Previously added readings](../../tests/release18/prestudy/results/adverse-traces.csv)

## What the current engine did

### Recorded tuning

The archived chromaharp recording contains 25 annotated turns. We replayed the full recording at nine start positions under Pro Standard, Pro Strong and Basic Strong. All 27 native outputs matched the released v017 streams byte for byte. No active post-dip correction or stored candidate was visible at the instrumented return over the 47,514 engine hops in the union of the annotated windows. The ordinary output follower did engage. A longer post-dip timer alone has no demonstrated benefit here.

The frozen end test selects 13 turns with a usable spectral guide near the endpoint for at least 75% of the final 300 ms. Each repeat must also spend at least 75% of the whole grid within ±5 cents of that endpoint at usable positions. All 351 repeats come from those same 13 events on one performance.

| Recorded outcome | Standard | Pro Strong | Basic Strong | Total |
|---|---:|---:|---:|---:|
| Meets endpoint coverage | 65 | 62 | 63 | 190 |
| Three consecutive matches but insufficient coverage | 6 | 9 | 7 | 22 |
| No three consecutive endpoint matches | 46 | 46 | 47 | 139 |

Of those 22 brief arrivals, five later left the band toward the starting pitch while the guide stayed near the goal, 13 had further near-goal observations with no measured departure, and four had no such follow-up. Of the 139 without a run, 13 were entirely unvoiced at usable positions. Calling all 161 a reversal would direct the work toward the wrong problem. [Trial marks](../../tests/release18/prestudy/results/field-windows.csv) preserve the sequence.

**The guide is fallible.** On the 1,435 grid positions behind the guide, the period estimate was near it 1,308 times and the tracked third partial divided by three was near it 1,346 times. Several guides are themselves third-partial measurements. Their agreement can share a bias. In turn 21, the 250 ms waveform yields a candidate first partial of 212.573 Hz, a second divided by two of 213.852 Hz, a third divided by three of 214.386 Hz and a fourth divided by four of 214.837 Hz. The first and normalized third differ by about 14.7 cents. Possible causes include string stiffness and simultaneous ringing.

Only five of the 13 endpoints have another order within five cents under our two-window check. At the center of turn 21 the median reported frequency across starts and modes is 213.006 Hz. Five of 27 outputs still lag the entire observed interval by more than five cents. The other 22 fall inside the expanded interval at that instant, although none pass the old 300 ms coverage test. This sensitivity check compares different measurements. It gives no license to widen the success tolerance, equate the interval to the true fundamental, or retune the engine toward a single harmonic. See [line estimates](../../tests/release18/prestudy/results/field-partials.csv) and [center samples](../../tests/release18/prestudy/results/field-center-summary.csv).

### Controlled movement through a minimum

All 864 native streams on 48 recorded sources matched the baseline, including dry and fixed controls. The 576 moving trials use four imposed curves and three profiles. The shared v016 control and common usability mask preserve the historical comparison.

| Outcome | v016 | v017 |
|---|---:|---:|
| Three consecutive endpoint matches across 576 attempts | 96 | 106 |
| Arrivals with any later paired observation | 84 | 88 |
| At least one later out-of-tolerance observation among those | 35 | 41 |
| Three consecutive later observations outside tolerance | 12 | 12 |
| Accurate on the last three among 176 with full coverage there | 17 | 18 |
| Adjacent paired steps greater than 5 cents against travel | 116 | 122 |

The later misses can include tiny errors, overshoot and source drift. Eighteen of the 106 arrivals lack any later paired observation. Six of the ten newly successful arrivals lack further paired evidence. This makes a longer observation interval a priority. The first and last three-reading scores have different denominators.

The six added reverse steps are two chromatic harmonica events repeated under three profiles. The [boundary log](../../tests/release18/prestudy/results/am-boundaries.csv) identifies two different mechanisms.

- During a slow downward turn in Standard, the correction entered with an upward step of 7.57 cents. Compare the direction against a fresh pre-dip trajectory before accepting a correction.
- During a fast downward turn, the full candidate was about −58 cents relative to the previous target, outside the ±56-cent margin. Only its final half correction entered at −49.96 cents. The next raw output rose 8.09 cents. Distinguish accepted motion from a pending proposal. Test genuine crossing of the neighboring note separately from this one-hop pulse.

### Upper partials in fading recordings

We screened all 32,470 archived native tracks from 3,247 clips, 71 instrument or technique labels and eight families. We replayed the 981 selected streams on 252 clips with stage logging. All matched the original output hashes. The screen includes three or more consecutive off-guide readings at or after 500 ms, up to the available end or 1.2 s. It permits runs that began earlier.

| Screening step | Runs | Clips |
|---|---:|---:|
| Sustained off-guide run | 1,070 | 252 |
| Dominant upper order 2–8, also present for at least three consecutive readings | 346 | 132 |
| Falling periodic signal and competing-root spectral check both support the lower guide | 60 | 24 |
| Of the 60, a previous run of three on-guide readings | 35 | 11 |
| Of the 60, no such previous run | 25 | 13 |

The 60 are **review candidates** from two analyses of the same waveform. They include 33 second orders, 19 third orders, seven fourth orders and one seventh order. All 776 late positions in these runs were already voiced by normal selection, including its bridging and smoothing. The following two stages left those frequencies unchanged. Of the 35 after a prior lock, only 25 began at or after 500 ms. Of the same 35, 24 came from three electric guitar C♯6 clips. Keep both run counts and source counts. Re-run without that cluster. A zero in this screen still leaves short or ambiguous errors to investigate.

Separately, all 19 newly off-guide frames in the v016→v017 comparison were supplied by measured decay recovery into a blank. Nine prolonged prior upper errors on Hang F4, viola C3 and violin A3. The other ten match the detuned đàn tranh within 1.8 cents in the historical local analysis. The nine include short extensions and different start positions. They are not nine additional independent runs to add to 60.

## Implementation sequence

### 1 · Freeze measurements before tuning constants

- Preserve the historical guides and all denominators. Add a separate source-only assessment. Track relative changes of the same partial through time with energy, coherence, competition and phase confidence. For absolute pitch prefer a reliable first partial, then a supported period and a consistent multi-order fit. Reuse the existing stiffness estimate where justified. Report conflicts and unavailable references. No offline target may enter the runtime algorithm.
- For controlled movement use the known cents curve and a time-mapped control, alongside an independent source estimate. Freeze the reference mask before scoring either engine. Count missing output separately and as a failure whenever the reference remains usable. Report the common-output subset as a secondary comparison.
- Split by upstream recording digest before choosing thresholds. Group all transformations, channels, modes and start offsets together. Set aside new combinations on untouched upstream sources for motion. Since the native bank has already been screened, describe that bank as a regression panel. Track the three C♯6 sources together. Give recordings from different origins the same inclusion rules.
- Record first motion, midpoint, first three in tolerance, stable coverage, dropouts, returns toward the old value, overshoot, signed endpoint error, median and 90th-percentile latency, and time to resume after a deliberate reversal. Analyze absolute cents independently from the displayed note name. Save per-order phase increments, level, target, frequency and rejected observations.

### 2 · Ordinary turn, stop and immediate re-turn

Use the existing motion and phase history in MONO. First add observer-only logs around pitch fusion, the Kalman update and publication. Distinguish a late candidate, a slow filter and an incorrect short-lived override. Compare motion from equal-order carriers on reliable crests. A slowly stretched string can retain a large static offset between orders while their relative motion agrees. Reject isolated phase jumps, changes of dominant carrier and oscillation that reverses with amplitude. Do not propagate phase across a null.

Prototype a bounded, measurement-backed catch-up for a continuing voice. Test a publication-only variant against a separate variant that lets fresh evidence increase the existing filter response for a limited time. Never feed a corrected output back as independent evidence. As soon as verified travel stops, remove extra velocity and return smoothly to ordinary damping when the measured carrier and slow estimate converge. Limit motion when confidence is lost. Do not wait for a timer to expire before accepting a genuine new direction. A new strike, note handoff, mute, missing evidence, input reset or reference change ends the correction. Check both the main frequency and independently measured strobe bands.

### 3 · Boundary and deep-minimum correction

In the existing post-dip path, track proposal, accepted correction and handoff separately. Do not start an expired or tapered correction that never passed at full strength. Compare direction and velocity with pre-dip evidence and require fresh post-dip support. A genuine semitone crossing goes through the existing chromatic target resolver with its continuity rules. Preserve the 56-cent boundary and end guards during the first experiment. Give fixed AM, unequal stationary pairs, deliberate reversals and natural beats equal veto power in evaluation. Keep two-source separation experimental until stationary controls and known moving-source labels both pass.

### 4 · Fade recovery and ordinary selection, in separate experiments

- **Recovery into a blank.** Record whether the previous anchor was established from a credible root, inferred from an upper line or already contested. On recovery, remeasure current evidence for the anchor and plausible lower families. A single strong line or a long previous lock cannot certify its order. When a lower family still competes and the upper cannot be verified as a new root, decline the extra repair. If the root still has strong support, prefer a current measurement. Preserve the recovery budget, immediate mute release and the rule against a repaired frame extending itself.
- **A correct root was followed by an upper.** Trace the first divergence through nomination, scoring, tracker and publication. When a former root is still measured or independently supported by nonshared orders, compare the competing series and energy evolution. Give the established hypothesis modest preference only while fresh evidence continues. A distinct rising upper series, new transient, or new legato evidence must be able to win immediately. Test the 24-hop established-voice dependency and register restrictions in existing repair paths individually. Never divide a high note by two on ratio alone.
- **No established root.** Audit the 25 runs separately. Evaluate alternative roots only on contemporary period and spectral support. Include genuine high isolated notes, missing fundamentals and inharmonic percussion. Keep inconclusive changes behind the offline experiment. No instrument, note, A4 or clip-specific exception.

Use existing MONO files and properly compiled C++ units if new state is required. Do not concatenate implementation fragments. Compare each branch alone against v017, then test the combined candidate and remove each change once to check interactions.

## Proposed acceptance tests

These are experiments and decision rules for the next build. The pre-study ran only the v017 replay and archived comparisons.

### Motion and settlement

1. Freeze a longer, balanced movement panel from every family with available signal. Cross physical detuning with independent A4 settings covering 390–490 Hz, including 440 and 442. Include off-grid starts on both sides of ±50 and ±56 cents, fractional detuning, rotations of the onset and reference changes during tracking. Separate out-of-range target behavior.
2. Apply ±0.5, 1, 3, 5, 10 and 20-cent movements, slow ramps, fast steps, pauses, continuing motion, a second turn in either direction and crossing a semitone. Test no dip, shallow and deep AM, differing crest times, true beating, vibrato and one moving component against one stationary component. Match each with the same source and amplitude without the turn. Use absolute frequency truth for generated signals. For real audio, keep movements and control on the same signal clock. Include sources without a clearly isolated 1f.
3. Preserve at least 600 ms of genuinely observed audio after the stop for the primary long panel, with a separate one-second tier when available. Start the turn earlier when this preserves a real attack and stable pre-turn interval. Use longer recordings or separate generated controls where needed. Never invent a repeated tail. Short clips stay in the short-window score. A truncated reference gets its own outcome.
4. Keep legacy ±5-cent endpoint coverage for the chromaharp and the legacy controlled tolerance of min(1 cent, one quarter of imposed travel). On the new primary panel require three consecutive matches, at least 90% coverage from 100 through 600 ms after stop, and all final three on target. Score signed and absolute errors at 100, 300 and 600 ms, plus every backstep over 5 cents. Report a separate 1-cent and 5-cent view. Small movements below the resolution of a recorded control belong in the calibrated synthetic tier. A return after a known reversal is valid motion.
5. Seek a source-balanced gain on held endpoints in multiple families on reserved audio. Preserve prior successful cases, examine any new loss and compare the same trials at the same times. Require improvement that survives removal of the strongest benefiting source cluster. If a branch improves initial crossings alone, leave it out of the settlement change.

### Detection, release and safety checks

| Check | v017 reference | Proposed decision |
|---|---|---|
| Existing controlled movement | 255/576 midpoint, 106/576 three consecutive, 18/176 final three, 122 opposite steps | Preserve successes, eliminate the six identified excursions without exchanging them for stalls, and target at most 116 opposite steps on the identical mask |
| Recorded chromaharp | 167/157/161 timely out of 225 each, held 65/62/63 out of 117 each | Report both old and multi-order results in profile order. Investigate every lost crossing or new blank |
| Static controls | Per profile 0/1,474 failed single-tone minima. Recorded fixed AM has 248/1,224 blanks and 85/902 paired errors over 5 cents | No new stationary false motion, long reversals or increase in blanking. Include unequal two-tone controls and two-string openings |
| Previously added readings | Nine upper extensions and ten real off-grid matches | Target zero extra extensions on the identified cases while retaining the ten valid measurements |
| Late upper queue | 35 after a prior lock and 25 without, 24 source clips combined | Reduce supported upper runs and duration across sources. Reclassify every changed position as correct, other error or blank. Re-screen all trials for new runs. Review true high notes and octave transitions separately |
| Recovery of fades | 583/3,862 supported fixed-gap positions recovered over v016. Upright C♯3 at 48 kHz direct has 189/189 in Standard and Basic Strong | Preserve this gain. Require prompt release after damping on all 288 controls and no extra delay for a quiet successor |
| Acquisition and range | 27,820/32,470 initial runs, 9,210/10,504 shifted runs, 200 weak attacks, 36 treble transitions | Recheck per case, including the 604/960 balanced and 856/1,062 C7–C8 transition panels. Keep C0–C8 boundaries, transformed A0 and below, and device profiles separate |

Replay the entire 3,247-clip bank in all ten archived conditions and, where possible, all nine onset positions (292,230 combinations). Report the old 69,390-trial panel independently. Run the historical checks, full three-video comparison and independent fades. Include deliberate octave/fifth changes, genuine isolated treble, bass overlap, sympathetically vibrating strings and silence. Report both micro counts and equally weighted upstream source changes with uncertainty grouped by source, with before/after case lists. A removed upper that becomes blank is a suppressed error, not a recovered note. Examine whether the original sound remains measurable.

Do not weaken global thresholds for noise rejection or trade real-note recall for silence. Measure callback cost with and without each accepted change. Check device capture and the visible strobe separately when hardware is available. The replay in this archive measures engine output only. If a proposal fails its controls, retain the v017 behavior for that branch.

### Release handoff

Once independently validated, record only the accepted changes in the in-app localized history, advance versionCode to 18 and versionName to 0.0.18, and keep the Android and English development archives separate. Keep existing project packaging conventions. No application, release history or version number has been changed in this study.
