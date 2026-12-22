# MODEL 110 · MONO v0.0.14 development plan

19 December 2026 · Reference build v0.0.13 · Proposed work

**First experiment** — Let a clearly rising, independently measured pitch compete while the previous note rings. Require more evidence to suppress the previous pitch or change tracking history. Test these two decisions independently.

The objective is to recognize real instrument tones quickly and minimize wrong notes, including short octave flashes. Keep the strobe steady through beats and responsive during actual tuning. Ambient rejection takes lower priority when it conflicts with those goals. Preserve the universal C0–C8 range, A4 from 390 to 490 Hz and the existing input and suppression choices. Keep POLY, presentation design and a response selector outside the DSP work.

The production app and maintained test suite remain at v0.0.13. The following measurements come from offline replays and disposable diagnostic builds. All acceptance targets are proposed.

## 1. Freeze the baseline before changing decisions

Add the two recent recordings, their time references, confidence labels and comparison scripts to the private validation suite. Keep raw recordings private. Freeze the following measurements before tuning thresholds.

The phone recordings show Pro, automatic chromatic MONO, MIC and A4 = 440 Hz. The exact suppression setting and gate during capture are unconfirmed. Phone readings, acoustic guides and native replays are separate observations. The decoded soundtrack can differ from the microphone samples processed on the phone.

### Separate suppression from input sensitivity

The earlier two-profile driver paired Standard with −66 dB and Strong with −68 dB. The latter corresponds to Basic on MIC. Pro Strong with the unchanged slider uses −66 dB. The input level setting and suppression algorithm have separate effects. Keep the present defaults, and also verify the separate pickup and line routing.

| v0.0.13 MIC replay | Kalimba 2607, all 78 × 9 | Clear changes, 70 × 9 | C4 at 22.233 s | D4 at 26.518 s | Chromaharp 2608, timely turns, 25 × 9 | Late / missing / early | p90 delay, ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pro Standard, −66 dB | 626/702 | 573/630 | 0/9 | 0/9 | 167/225 | 37 / 18 / 3 | 699 |
| Pro Strong, −66 dB | 640/702 | 587/630 | 6/9 | 0/9 | 157/225 | 44 / 18 / 6 | 738 |
| Basic Strong, −68 dB | 639/702 | 586/630 | 5/9 | 0/9 | 161/225 | 42 / 16 / 6 | 734 |
| Standard, −68 dB control | 625/702 | 572/630 | 0/9 | 0/9 | 165/225 | 38 / 19 / 3 | 754 |

- Use 48 kHz mono, 256-sample MIC gain blocks and 1,144-sample analysis hops, about 23.83 ms. Start a fresh engine with 0 to 2,048 leading zero samples in 256-sample increments. Correct for padding and audio presentation time. Nine starts measure sensitivity on one performance. Report counts by strike and by start as well as totals.
- A strict strike hit requires three consecutive published readings within ±50 cents of the measured guide from onset up to the earlier of the next attack or 500 ms, excluding the end. Score repeated notes and uncertain labels separately. A held pitch can satisfy a repeat. This tolerance measures note identification only.
- For each selected turn, track an acoustic component in a 165 ms window and divide by the partial order. Measure delay from the guide to the first of three consecutive readings past the geometric midpoint in the expected direction. Bound both searches to the labeled interval and the endpoint range extended on each side by 1.1 times the absolute frequency change. Timely means 0 to under 500 ms. The p90 includes all finite crossings. Also measure final error, settling and reversals independently.
- Retain the exact reference waveforms, labels, guide version, replay settings, source checksums and per-hop values for side-by-side comparisons. Validate that tracing leaves all exported fields identical before using it to attribute differences.

### Where the missed strikes go

A diagnostic build reproduced all six exported fields byte for byte on the 18 Standard and Basic kalimba replays. For each missed strict strike, look for a matching candidate at the final input to the pitch tracker, then at its returned pitch and the published output.

| Reason the strict hit failed | Pro Standard | Basic Strong |
|---|---:|---:|
| No matching input candidate during the window | 19 | 12 |
| Matching input appeared, longest run one or two hops | 9 | 9 |
| At least three consecutive matching inputs, no three consecutive matching tracker returns | 29 | 23 |
| Three consecutive matching returns lost only during output processing | 0 | 0 |
| Total missed alignments | 57 | 44 |

A late nomination can leave too little time for a stable switch. The third row calls for checking nomination time and competition with the previous note before changing the tracker. The zero in the last row applies only to this strike panel. The chromaharp has separate evidence of tuning lag after selection.

## 2. What the isolated changes taught us

The table uses the same 630 clear kalimba opportunities in every row. Each variant changes one condition in a disposable host build. Gains and losses are paired by attack and start. A return means the prior pitch matched for three consecutive readings after a strict hit within the same window.

| Diagnostic change in v0.0.13 | Standard hits | Gained / lost | Returns | Basic hits | Gained / lost | Returns |
|---|---:|---:|---:|---:|---:|---:|
| Unchanged | 573 | — | 7 | 586 | — | 6 |
| Raise the sparse rescue distance from 620 to 735 cents | 593 | 27 / 7 | 5 | 601 | 16 / 1 | 8 |
| Skip only the zero-tonal-harmonic check around scoring.cpp line 988 | 573 | 0 / 0 | 7 | 590 | 4 / 0 | 6 |
| Skip only the weak periodicity check without an onset around line 1008 | 577 | 5 / 1 | 8 | 591 | 5 / 0 | 6 |
| Skip the combined single-line check around line 1076 | 580 | 8 / 1 | 16 | 585 | 1 / 2 | 10 |

**Reject all four as direct release patches.** The three scoring changes individually left D4 at 0/9. Removing the combined single-line check increased wrong voiced readings in Standard from 2,290 to 2,338 of 11,361. Those readings include the preceding note. Count them separately from newly invented pitches.

The 735-cent probe recovered C4 and D4 at 9/9 in both tested profiles. It also exposed four risks.

1. In Standard the C6 example fell from 6/9 to 5/9 and E6 from 9/9 to 7/9. A change restricted in time to the vicinity of the earlier C4 still affected those later attacks. Always replay the full file.
2. Between 22.23 and 22.58 s, readings at 1,600–1,700 Hz fell from 107 to 18 of 133 Standard hops. Every start still produced two high readings. The app can accept a confident high jump on one update. Log short flashes and verify display timing on the device.
3. At 39.05–40.56 s, 122–138 Hz readings rose from 29 to 43 of 570 and blanks from 14 to 55. At 46.70–47.70 s, 75–112 Hz readings rose from zero to 14 of 377. Count a move from a suspect pitch to silence separately from a recovery to the guide.
4. Strict totals on earlier recordings 2602, 2599 and 2594 stayed unchanged, while 23 of 54 output files differed. Compare the actual changed frames, including the strobe.

A second probe replayed the baseline frequency protection mask during the widened-distance run. Standard reached 599/630 with 29 gains and three losses. This implicates tracking history as one contributor. The test uses an external reference and cannot be used in the app. Isolate the mask, learned noise floor and other state before changing any learning policy.

## 3. Review the hard gates in signal order

Record the scope of every rejection. An input early return can discard a whole hop. A failed spectral seed can leave another estimate of the same pitch alive. A failed rescue can leave the ordinary scorer intact. A score penalty can lose a competition without eliminating any candidate. Track the last surviving estimate for each pitch, including duplicates from other windows.

Apply the same decision rule across instruments. For each gate, count correct candidates uniquely removed, false locks uniquely prevented, cases another rule already resolves, and uncertain cases. Replay the decision with the gate active, bypassed and conditionally relaxed on the same audio. A failed condition on its own cannot establish causality.

- **Keep a hard rejection** for invalid input, explicit user constraints and demonstrated false pitches with independent contradictory evidence. Test the nearest legitimate counterexample before retaining a musical veto.
- **Reduce the score** when one uncertain feature is missing, such as a global onset, multiple partials or high periodicity during overlap. Check how often a score reduction still functions as an absolute rejection.
- **Allow a short confirmation opportunity** when the same observations support both a new note and a ringing partial. Use evidence already in the buffer to resolve clean events immediately.
- **Remove a redundant rule** only after an isolated bypass and a paired interaction test find no distinct protection on positive or negative controls. Keep an inconclusive rule under observation.

Use the same test for musical evidence in both suppression modes. Let Standard tolerate a larger ambient cost for independently rising tones. In Strong, keep extra checks for stationary or broadband MIC noise. Test handling noise over a real attack and real notes near 50 and 60 Hz before tightening either profile. Keep the distinction between suppression and the user’s level setting.

| Stage and v0.0.13 source | First decision for v0.0.14 | Evidence needed for a change |
|---|---|---|
| Input level, weak wake, time-domain gate in analysis.cpp | Keep settings and hard limits on invalid or empty input. Log RMS, actual thresholds, active state, onset and early exits. | If a real tone dies here, try a bounded spectral check on borderline frames with recent coherent energy. Include cold starts as a separate test. |
| Frequency bounds, peaks, candidate capacity in candidates.cpp and scoring.cpp | Preserve valid sample-rate limits, selected tuning range, explicit locks and input routing. Trace lost slots, window and refinement drift. | Reserve room only if a supported pitch actually loses the last usable slot. Verify extreme A4 and low-frequency limits. |
| Harmonic count, onset, periodicity and concentration in scoring.cpp | Keep the current rule as the ordinary path. Log each failed subcondition and its distance from the threshold. | A coherent raw line with independent growth can justify a limited retry. Use a bounded penalty for borderline evidence. Avoid charging the same missing partial through several correlated tests. |
| Sparse attack fallback in attack.cpp | First implementation experiment. Reconsider distance only after existing local tests for line quality, fresh rise, older tail and competing series. | Check onset timing, neighboring frequencies and previous partials. A wide interval by itself supplies no confidence bonus. |
| Harmonic, octave and dyad decisions in bass.cpp, overlap.cpp, scoring.cpp, treble_guard.cpp and octave_decision.cpp | Keep explicit evidence against false divisors and overtones. Trace which observed line explains each candidate. | Compare two independent decays with a single changing series. Retain a weak fundamental when supported by a coherent progression of partials. |
| Competition in selection.cpp, legato.cpp, transitions.cpp and tracker.cpp | Audit handoff boosts, previous-note attenuation, jump costs, carry-over, bridge outputs and release timing separately. | Require fresh independent evidence before giving a candidate control of the previous note. Measure later reversions and the cost of a late nomination. |
| Noise learning and persistence in analysis.cpp and the MONO state | Record the first divergence in voiced state, protected frequency, noise estimate, FFT choice, remembered transitions and release state. | Use matched, finite, host-only state substitutions to isolate the cause. Preserve legitimate learning and decay. |
| Published pitch and strobe in strobe.cpp | Leave the beat and phase rules intact in the attack experiments. | Only test a separate tuning change when the tracker follows a real turn and the published pitch or bands lag. |

### First implementation slice

At **26.518 s**, a change from about 437.6 Hz to 295.9 Hz spans about 678 cents. In the zero-pad Standard replay near 26.595 s the short window sees a line with SNR 19.6 and coherence around 0.97. The ordinary scorer lost the target. The distance condition also stopped its rescue. The target never reached the tracker in any of the nine Standard or nine Basic starts.

The **620-cent** condition is local to the sparse attack fallback for a line without a qualifying separate upper mode and without the existing takeover exception. It does not cap ordinary note changes. Preserve the scope of that path in the first experiment.

At **22.233 s**, a change from about 390 Hz to 260 Hz competes with an upper line near 1,658 Hz. In Standard, matching tracker inputs appear about 172–209 ms into a roughly 330 ms opportunity. Trace the high choice from the first hop as well as the eventual C4. Do not assume that a late switch alone solves this event.

1. Use the existing short-window peak history to evaluate whether a measured line rose independently of the old series. Compare its current and previous strengths with the third and fourth prior hops, roughly 71 and 95 ms back. Check raw and cleaned energy, coherence, sharpness, competing lower lines, and whether other partials move with it. A global onset may be weak when notes overlap.
2. Allow one extra plausible pitch to compete under the existing capacity budget. Use measured confidence, with a bounded distance penalty in the disputed branch. Keep its evidence local until corroborated. Expire it on loss of support, a contradictory series, a new attack, a reset or a mode change. Do not infer an absent root solely from an isolated upper mode.
3. Compare admission alone, controlled handoff alone where measurable, and their combination. In the widened-distance probe the new line entered at 3.50 against an older score around 4.40. The verified legato path can raise it to the old score plus 0.55 and cap the old score at 0.45 or 0.58. Keep those actions and any jump-cost discount conditional on confirmation. Reuse prior observations when they already suffice. Avoid an extra fixed delay on clean attacks.
4. Prevent a provisional entry from directly overwriting the protected pitch, suppressing the old note, resetting the strobe or starting a long hold. Trace any indirect effects through ordinary tracker decisions. For ambiguous cases compare immediate competition with a short, renewable window for gathering evidence. Retain the existing direct route for clear strikes.
5. Sweep both directions across 600–800 cents, including both sides of 620 and a mistuned fifth. Add close intervals, wider jumps, repeats, true octaves, inharmonic strikes, rapidly fading high notes and one note with a rising partial. Include unrelated instruments, dynamics, pitch references and playback levels. Keep all recording IDs, timestamps, named pitches and tuning-specific exceptions out of production decisions.

## 4. Challenge the same logic with counterexamples

**False bass and genuine missing fundamentals.** In 2607 the 39–40 s region can supply components near 390 and 522 Hz that resemble the third and fourth harmonics of 130 Hz. Compare the timing and decay of those components with genuine bass, including filtered microphone signals, line input and a weak or missing first partial. Match the spectrum while varying which components start together. Do the same at 46.70–47.70 s and treat the mixed 50.22–51.18 s window as ambiguous. Separate correct recovery, continued old pitch, a new error, and silence.

**Chromaharp harmonics.** At 134.23–138.75 s, outputs in the 980–1,030 Hz band occupied 183/1,706 Standard hops and 63/1,706 Basic hops while a series near 166 Hz was present. In one Standard run the low candidate was absent at tracker input near 136.169 s, disappeared during treble verification near 136.240 s and lost after reaching the tracker with a higher local score near 136.264 s. Trace the whole sequence. Test a real high attack over a low tail alongside the overtone case. Check the 14.22–17.96 s and 44.07–45.36 s octave windows separately. The prolonged phone indication near 82 Hz did not reproduce in the 132.50–136.14 s window of either full reference replay. Keep it open for matched device tracing.

**History and start position.** In the 39–40 s region, sustained low readings affected 1/9 full Standard runs, 6/9 aligned crops starting near 37 s and 4/5 tested fresh starts. Preserve the full prefix as the primary test. Compare fresh cuts, aligned cuts retaining the 36,608-sample joint block and analysis phase, and small real trims. Vary gain below clipping. Keep denominators distinct. Compare the first changed state, the immediate outcome and every later changed note through the end of the file.

**Real tuning and beating.** At 172.920 s in one Standard replay the tracker was near 213 Hz while published output was near 207 Hz. Check the direction and persistence of the change before touching output smoothing. For a separate experiment require agreement of spectral motion and quadrature phase on reliable crests. Preserve trough, vibrato and reversal protection. Compare the main output with all four strobe bands, including sign and settling. Verify late weak tails and small bidirectional peg movements. The new-note experiment must leave the existing beat tests intact.

## 5. Decide what ships

Use Pro Standard / Basic Strong order below unless a third profile is named. Pro Strong at −66 dB gets its own paired baseline in all expanded panels. The historical suite retains its original settings for comparability. Treat each row as a separate check. A gain on one recording cannot cancel a newly confirmed octave lock on another.

| Panel | v0.0.13 reference | Proposed decision rule |
|---|---|---|
| 2607 clear changes | 573 / 586 of 630, Pro Strong 587 | Aim for at least 590 / 600 and Pro Strong 600. Aim for 8/9 or better on each of the two difficult attacks in each profile. Review every newly lost start. |
| 2607 stability | 7 / 6 returns, 651 / 490 blank hops | No increase in returns or blank hops. Preserve C6 and E6 by start. No new sustained wrong octave, divisor or high lock. Record one- and two-hop flashes separately. |
| 2608 timely turns | 167 / 161 of 225, Pro Strong 157 | Preserve or improve each count. Reduce harmonic exposure with correct readings. No increase in missing turns or paired p90 delay. Keep early crossings separate. |
| 2602 and 2599 kalimbas | 1,559 / 1,537 of 1,692 and 1,245 / 1,240 of 1,314 | Protect previous totals, including 525 / 506 of 603 rapid changes on 2602. Review all changed octave and divisor events. |
| 2603 chromaharp | 289 / 286 timely, 300 / 304 crossed of 306 | Protect both counts and inspect slow, missed and reversed movements. |
| 2594 piano | 984 / 1,096 strict of 1,908, C6–C8 with grace 331 / 358 of 450 | Preserve both criteria separately. Break out louder C8 at 34 / 34 of 36 and weaker C8 at 16 / 0 of 27. The weak Strong result remains a known gap. |
| Natural and transformed instruments | 3,012 / 2,919 of 3,191 natural, including 456 / 447 of 500 treble. Transformed 4,687 / 4,421 of 5,252 | Preserve counts and audit changes by instrument family, range, level and tuning. Use new held-out material for confirmation where available. |
| Fixed-pitch amplitude valleys | No blanks or errors over 5 cents in 2,948 readings. Errors over 1 cent at 96 / 97 | Keep the zero counts, avoid additional excursions, and compare strobe direction. |
| Two-tone beats | 51 / 35 of 513 excursions over 0.5 cents beyond the interval. Worst 16.96 / 18.83 cents | Do not increase counts or worst excursions. Inspect the entire path through each valley. |
| Pitch-warped recordings | 499 crossings and 384 settlements of 738. Fine changes 96/164 settled. Treble 170/386 settled | Preserve counts, compare common-case delays and identify every regression over one hop. |

Run the existing 259 guarded daily checks, 250 active Gemini checks, 1,432 boundary comparisons, overtone and strike controls, legacy recordings and POLY smoke tests. Record unavailable fixtures as skipped. Add negative controls for knocks, rubbing, fan noise, mains hum, silence and broadband attacks. Report the cost of additional ambient triggers separately from missed real sound. Keep the slowest analysis times, callback overruns and allocations visible. Prefer accuracy when deciding among real-time implementations.

### Order of work and rollback

1. Land only the private labels, reproducible replay matrix and diagnostics. For every pitch log the first spectral evidence, last candidate loss, tracker input and return, published frequency, four bands and previous state. Keep logging out of the production audio callback. Reconcile phone timestamps separately.
2. Experiment with sparse admission, then confirmed switching. Compare each against v0.0.13. Inspect paired failures, feedback through the noise estimate, later treble, and control passages before merging.
3. Test one scoring rule at a time on misses that remain unexplained. Revisit initial input gating only if those attacks are absent from the analysis entirely. Test interactions only after identifying the individual effects.
4. Address low-divisor and high-overtone competition in a separate change. Retain genuine missing-fundamental and high-attack controls. Defer an ambiguous case when resolving it would introduce a reproducible new wrong note.
5. Consider a separate tuning change only if measured lag remains downstream of correct tracking. Revert that change independently on any beat or settlement regression.
6. Run full comparisons on the exact candidate release. Publish gained and lost cases, short and long wrong runs, blanks, offsets, latency tails, and remaining limitations. If no DSP change clears the protected cases, keep the v0.0.13 engine for the compatibility build.

## 6. Android compatibility and delivery

Keep Android changes independently buildable throughout these experiments. For the next package propose versionCode 14, versionName 0.0.14, compileSdk and targetSdk 36, minSdk 26 and the existing application ID com.model110.tuner. Confirm installed SDK and toolchain support before building. Preserve existing signing ownership and the user's manual Git and Play workflow.

- Check Android 16 edge-to-edge insets, cutouts, rotation and back navigation with the existing activity and callbacks. Exercise microphone permissions, pause and resume, input switching and the WebView. Check older supported Android versions as well.
- Inspect the release bundle configuration and generated APKs for 16 KB alignment. Check ELF load segments and actual packaging across shipped ABIs, including the tuner, shared C++ runtime and any packaged dependency. Run on a 16 KB environment when available. The current linker option alone cannot establish bundle compliance.
- Keep changes in conventional C++ source and header files. Keep code comments and the private engineering record in English. Retain the brief README, include the ignored local.properties for the existing D drive SDK in the source archive, and document only shipped changes in the English and Korean in-app history.
- Deliver the app source and private development archive separately. Put updated tests, per-case results and the English validation record under the private development tree, including validation/v014. Name any unverified Android or device steps explicitly.

Android references for implementation are [Android 16 behavior changes for targeted apps](https://developer.android.com/about/versions/16/behavior-changes-16) and [16 KB page size support](https://developer.android.com/guide/practices/page-sizes).
