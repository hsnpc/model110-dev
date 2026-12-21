# MODEL 110 · MONO development plan for v0.0.15

20 December 2026 · Proposed scope · Baseline v0.0.14 · Intended version code 15

**First priority is an accurate reading while the note is still playing.** Start with short C7–C8 changes and quiet top notes. Test octave decisions in an independent change. Preserve tuning response, beat stability and valid lower notes. Leave the UI, response modes and POLY algorithms unchanged. The numbers under “Targets” are proposed engineering goals. No v0.0.15 build has been evaluated.

## 1. Evidence for the order of work

### New host measurements on the v0.0.14 engine

Recording 2594 is the earlier digital piano performance. Run the entire recording through the 48 kHz automatic chromatic MONO MIC driver at A4 = 440 Hz. Shift the input by 0 through 2,048 samples in steps of 256. Each onset has nine correlated trials. The 450 treble trials represent 50 played notes. The seven repeated C8 strikes form separate groups. The recording's measured frequency guides allow for stretch tuning.

A **strict hit** requires three consecutive native outputs within 50 cents of the guide before the next attack or 500 ms, whichever comes first. **Grace** allows 100 ms beyond the next attack within the same 500 ms cap. Repeated C8s receive no extra time. Score response at the third matching output. A hop is 1,144 samples, about 23.83 ms. This test measures timely pitch identification. Fine tuning uses a separate cents-level test.

| Panel | Pro Standard −66 dBFS | Pro Strong −66 dBFS | Basic Strong −68 dBFS | Standard −68 dBFS control |
|---|---:|---:|---:|---:|
| C6–B6 strict / 216 | 186 | 206 | 206 | 187 |
| C7–C8 strict / 234 | 84 | 105 | 105 | 87 |
| C6–C8 strict / 450 | 270 | 311 | 311 | 274 |
| C6–C8 grace / 450 | 331 | 358 | 358 | 337 |
| Strikes passing all nine starts / 50 | 20 | 25 | 25 | 19 |
| Strikes missing all nine starts / 50 | 8 | 5 | 5 | 8 |
| Quiet repeated C8 / 27 | 16 | 0 | 0 | 16 |
| Louder repeated C8 / 36 | 34 | 35 | 34 | 35 |
| Louder C8 with a preceding gap / 36 | 31 | 27 | 26 | 29 |

The top group accounts for 150 of 180 Standard misses and 129 of 139 in each Strong profile. On the ascending G♯7, Standard scores 1/9 strict and 9/9 with grace. Descending G♯7 scores 0/9 and 6/9. Both G♯6 directions score 9/9 strict. The earlier upright piano report remains a separate reproduction target.

| First matching candidate at tracker input during a strict miss | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Absent throughout | 60 | 40 | 40 |
| First seen with one or two output slots left | 51 | 40 | 40 |
| Seen earlier but never for three consecutive hops | 42 | 34 | 34 |
| Present for three consecutive hops or longer | 27 | 25 | 25 |
| Total misses | 180 | 139 | 139 |

A matching input is any valid candidate within the tolerance, regardless of score. These counts describe the signal path. They do not assign fault to a single rejection rule. The tracker can bridge gaps. Of the 180 Standard misses, only 27 were fully blank, 96 had off-target output without a match, and 57 had a brief match. In each Strong profile these counts were 19, 78 and 42.

* In all 60 Standard cases with no matching tracker input, no matching candidate was visible immediately after the short-window merge. Start at peak nomination and scoring.
* In each Strong profile, 14 of 40 such cases had a match after the short-window merge. Twelve still had one after overtone suppression and none did after treble verification. Trace exact per-hop changes, including competing pitches, before proposing an exception.
* In the separate 27 quiet C8 misses per Strong profile, 16 had no matching input and 11 had interrupted input. None showed three consecutive matches at tracker input. A threshold change at the final display cannot create the missing evidence.

### Temporary single-line probes

In v0.0.14, the periodicity clause of the single-line check in `mono/scoring.cpp` already passes above 1,150 Hz. Run three temporary variants only above that physical frequency. “Shape” bypasses the lack of both a sharp main lobe and independent confirmation. “Concentration” bypasses the clean-concentration requirement. “Both” bypasses the whole rejection there. Concentration itself still uses some peak-shape information in the shape-only variant.

| C6–C8 strict / 450 | Baseline | Shape | Concentration | Both | Shape gains / losses |
|---|---:|---:|---:|---:|---:|
| Pro Standard | 270 | 275 | 270 | 275 | 9 / 4 |
| Pro Strong | 311 | 304 | 309 | 305 | 6 / 13 |
| Basic Strong | 311 | 303 | 309 | 304 | 6 / 14 |

Of 140 previously blank Standard frames that became voiced in the shape probe, 53 matched the target, 77 matched the prior note and 10 fell elsewhere. Another 25 voiced frames became blank. Quiet C8 fell from 16 to 15 in Standard and stayed at zero in Strong. A prior note may be a ringing tail. An off-target reading alone does not demonstrate a harmonic error. Reject all three unconditional bypasses for release.

### Earlier evidence to preserve

The previous audit found 43 whole-candidate exits in the outer SWIPE scoring loop in both v0.0.5 and v0.0.14. Six sites gained explicit exceptions or a changed boundary. Only three exits had individual bypass experiments. The new probes split one of those three. The count excludes early wake, nomination, downstream suppression, tracking and output correction. There is no defensible percentage of all gates proven necessary or removed.

On the archived octave controls a genuine upper attack succeeded in 24/24 and an ordinary lower restrike caused 0/24 false upper locks. A sudden increase of only the second partial and a periodic modulation of that partial each caused 24/24 sustained upper locks, unchanged in v0.0.13 and v0.0.14. Each set combines six roots, two rates and two modes. These are deliberately difficult synthetic cases. Their frequency in real performances is unknown.

## 2. Implementation sequence and stop rules

### A. Freeze the evidence before changing decisions

1. Put a trace-only build and scorer in the separate development suite. Pin the source, PCM, output clocks and profile settings. Require identical ten-field outputs with tracing on and off. Never write files or allocate diagnostic buffers on the production audio callback.
2. Give each scorer exit a stable name. Record the frequency before and after refinement, first rejection, margin to threshold, window, competing root, onset, phase evidence and score. Follow the matching and rival hypotheses through the short and long merges, overtone suppression, treble verification, tracker input, winner and both sides of output correction. Mark “no usable peak” separately. An exit that sees a candidate cannot explain failures where no candidate was ever proposed.
3. Use the attached 43-row inventory as the starting list. First isolate nomination, zero-tonal and single-line checks, weak or diffuse high peaks, competing lower components, score floors and the first-hop caps. Test 880–1,150 Hz separately for periodicity. Keep target resolution and frequency bounds as explicit contract checks. Add low-level wake, preset and locked-target controls for paths that the chromatic recording misses.
4. For each proposed relaxation, compare unchanged, one-condition bypass and a bounded alternative. Test pairs only where a subsequent rule masks the first change. Replay the complete history and the same onset from fresh and phase-aligned cuts. A rescue on a cropped attack that loses the next real note in the full replay fails review.
5. Label results as useful protection on named controls, over-restrictive in a measured context, no measured effect, untested, or a contract check. A zero count is not proof of redundancy. Defer low-register retuning without paired evidence of benefit and risk.

### B. Recover short high notes in Standard

Inspect `mono/scoring.cpp`, `mono/treble.cpp`, `mono/treble_guard.cpp` and `mono/selection.cpp` in that order.

* For misses without a short-window candidate, first distinguish an absent peak from a rejected, displaced or under-scored peak. Trace a near-threshold tonal line through the existing short window. A missing raw peak calls for a separate nomination experiment.
* Compare the current direct path with a provisional observation held outside the tracker for at most one hop, then separately test two hops. Keep evidence from the current strike only. Test agreement within the existing 20-cent neighborhood, coherent phase on disjoint sample blocks, and fresh energy or a separately supported overtone series. Reuse the existing two-block strike test. Accept immediately when enough independent evidence already exists. Do not impose a mandatory wait on good signals.
* Count the same samples in overlapping FFT windows only once. If the high-band sidecar is asleep, allow a credible peak to request verification in a separate experiment. Its normal wake already depends on a valid high candidate or an active high track. Do not require the sidecar to justify its own wake or require harmonics that are beyond the available bandwidth.
* Reject clicks, a competing established lower series that explains the peak, and uncorroborated decay of the old note. Absence of a lower peak alone is weak evidence. Never synthesize a frequency from a ratio. A provisional observation cannot change the current note, release anchor, persistence, rival scores, tuning filter or strobe. Clear it on conflicting evidence, new attack, expiry, reset or a configuration change. Keep the existing confirmed path first.
* Inspect the remaining selection failures only after rescoring. In particular, measure how often the 1.54 / 1.74 score caps and 1.58 / 1.78 legato entry thresholds actually delay a verified note. Keep the global thresholds unchanged during these experiments.

### C. Treat quiet top notes in Strong independently

The earlier experiment that enabled the Standard B7+ fallback unchanged in Basic Strong gained six quiet trials but lost five louder trials, from 34 to 29. In both Strong profiles first record why the normal evidence disappeared. Test a separate provisional path only when ordinary acquisition lacks a credible line. Compare same-hop evidence with next-hop confirmation. A stronger valid attack takes precedence and cancels the provisional result. Respect the configured A4 grid and analysis limits. Keep ordinary weak onset, active sustain and repeated attacks distinct. Inspect whether a gap really preceded each repeated-note hit and whether an acoustic reattack occurred. Never manufacture silence to improve this metric.

### D. Separate octave switching from final-output repair

Keep this change independently reversible. In `mono/octave_decision.cpp`, trace when the established-root repair replaces a real winner in the 880–1,150 Hz band. The earlier d044 transition mixes two recorded flute notes at 515.50 and 1,045.03 Hz, A4 = 390 Hz and 44.1 kHz. It took 533.2 ms in both historical profiles. Disabling the repair restored 390.4 and 342.7 ms but increased suspected chromaharp readings at the original H134 alignment from 1 and 7 to 18 each.

* Test an earlier release of the repair when a distinct upper onset is supported by its own evolving phase or partials and the old series is fading. If the old root and independent lower partials persist and the upper line follows their harmonic motion, retain the root. A louder or longer second partial alone cannot force an octave switch.
* Locate the synthetic false octave first at candidate, tracker or output level. Test any upstream fix separately from the d044 repair. Vary detuning through exact ratios, phase, envelope, vibrato, hammer noise, unison spread and old-string decay. Match onset energy across opposite labels. Mark acoustically indistinguishable mixtures as ambiguous and report them separately. Never key decisions to a fixture, pitch name or timestamp.
* Repeat d044 on other flute, bowed, plucked, keyboard and mallet sources before adopting it. Retest G♯6 and G♯7 against wrong G♯5 locks separately. If this change harms real upper attacks, H134 or tuning, keep the v0.0.14 correction and carry the unresolved cases forward. A safe treble improvement can ship independently.

## 3. Targets and adoption rules

These are proposed milestones for deciding which separate changes to keep. A gain of nine means 3.85 percentage points in the upper group. Require gains on at least two physical strikes so one lucky strike cannot meet the target. Report gains and losses by strike and start. Keep a profile unchanged if its candidate fails the protections. Do not offset a regression in one profile against a gain in another.

| Test | v0.0.14 | Proposed v0.0.15 milestone |
|---|---|---|
| C7–C8 strict, Standard / Pro Strong / Basic Strong | 84 / 105 / 105 of 234 | 93 / 114 / 114 or better |
| C6–B6 strict in the same order | 186 / 206 / 206 of 216 | Preserve each count and review every lost strike |
| Quiet C8 | 16 / 0 / 0 of 27 | Preserve 16 in Standard and reach 9 or more in each Strong profile across at least two strikes |
| Louder C8 | 34 / 35 / 34 of 36 | Preserve each total and the 31 / 27 / 26 gap-qualified counts |
| Flute d044 third match, historical Standard and Strong | 533.2 ms each | Under 400 ms in both with a sustained correct endpoint |
| Synthetic true upper attack and lower restrike | 24/24 hits and 0/24 false upper locks | Preserve both without extra delay or silence |
| Second-partial surge and modulation | 24/24 false upper locks in each | First milestone at most 18/24 per scene, with the root restored |

### Protection checks

* **Timing and errors.** Compare identical trials and report strict, grace, first correct, third correct, last correct, prior returns, entirely blank windows and no-hit strikes across all nine starts. Split off-target frames into prior, octave, divisor, other and uncertain. Inspect every new run of three or more wrong readings and every additional delay of at least one hop. Reject a new confirmed sustained harmonic or octave error, a new fully lost strike or a gain that depends on carrying an old reading. Require no worsening of paired median or p90 beyond one hop, and investigate smaller systematic delays. Track one- and two-hop flashes separately.
* **Chromaharp.** On H134 over nine starts keep suspect 980–1,030 Hz frames at or below 93 / 19 / 19 of 1,706, the longest runs at most 57 / 6 / 6 hops, and guide 160–171 Hz frames at least 1,413 / 1,681 / 1,681. Do not substitute blanks. The inferred acoustic guide carries uncertainty. Check H14, H44 and earlier harp recordings separately.
* **Note changes.** Preserve 607/630 strict kalimba 2607 hits and 62/70 all-start strikes per profile, with previous pitch returns at most 4 / 6 / 7. Protect 2599 and 2602. Keep all 198 quick switches of 600–800 cents in each profile. Report the remaining upward octave and semitone misses. Review the 232-case transition panel and 88 retention controls separately.
* **Tuning.** For 2608 keep at least 167 / 157 / 161 timely turns in 225 trials at 0 to under 500 ms, without increasing early or missed turns. Compare p90 on common crossings. On 738 imposed movements from 82 recorded sources preserve 499 crossings, 384 settlements, 96/164 fine and 170/386 treble settlements. Compare paired delays against the 162.62 / 337.14 ms median and p90. Include reversals, decay and genuine turns through valleys. Leave tracking filter gains and global slew limits unchanged in the acquisition experiments.
* **Beating and strobe.** On the fixed-pitch amplitude test keep zero blanks and zero errors over five cents among 1,474 valley observations per historical profile. The two-source panel still has 51 / 35 excursions beyond the physical interval by over 0.5 cent among 513 valleys per profile. Do not worsen the counts or peaks. Compare harmonic bands 1–4 against their matching targets for direction, cents error, discontinuities and dropout. Keep native readings and device strobe motion separate.
* **Generalization.** Freeze held-out sources by instrument and recording identity before tuning. Keep pitch-shifted siblings in the same split. Run the 3,191 original and 5,252 transformed instrument panels including keyboard, plucked, bowed, wind and struck instruments. Preserve the historical 456 / 447 of 500 natural treble hits. Reproduce the separate Pro Strong baseline on its own inputs. Test A4 = 390, 440 and 490 Hz, detuning across semitone boundaries, C0 and C8 limits, both sides of 880 and 1,150 Hz, 44.1 and 48 kHz, MIC and pickup. Include weak starts, legato, repeated notes, buzzing strings, missing fundamentals and overlapping bass.
* **Operational checks.** Stress fresh and aligned crops, gain changes, impacts and mixed noise. Prefer genuine note recovery when only benign background suppression conflicts. Retain safeguards against convincing false pitches. Run older suites, boundary, preset, fixed target and POLY compatibility checks. Report skipped fixtures and untested devices. Measure callback deadlines, dropped audio and redundant work before considering CPU tradeoffs.

## 4. Release handoff

Compare each independent change against v0.0.14 and test the combined candidate again. Publish an English report with per-case gains, losses, remaining failures and rejected experiments. Reserve versionCode 15 and versionName 0.0.15 for the accepted build. Update the in-app history in the existing languages with shipped behavior only. Keep the short README, English code comments, an app-only source ZIP and a separate English development ZIP. Include the known local Android SDK configuration in the private source package, keep local.properties ignored and add /app/release/ to the root .gitignore. Exclude signing material and generated outputs. Git commit and push stay with the owner.

**Evidence boundaries.** This plan combines new v0.0.14 piano replays, the previous MONO gate audit and archived v0.0.14 validation. No full regression run, Android device measurement or release build was performed for this planning pass. The companion ZIP supplies the planning tables and definitions. The v0.0.14 app and development packages remain unchanged.
