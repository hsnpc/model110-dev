# MODEL 110 · v0.0.17 development plan

**Status** · Pre-development study on frozen v0.0.15 and v0.0.16 Linux builds. The app is unchanged. The experiments below are temporary interventions with limited controls. No v0.0.17 release has been built.

**Objective** · Keep a measured MONO note through a real decay, hand off promptly to the next note, and respond to actual tuning through beats without converting phase reversals into peg movement. Prefer a valid instrument reading over extra background rejection. Preserve the separate Standard and Strong profiles. Keep the response UI, POLY, the musical range and target mapping unchanged.

## 1. What the full replay found

The bank has 3,247 distinct excerpts from 2,577 original files in 71 instrument and playing technique labels, grouped into eight families. It contains Iowa, VSCO2, VCSL, MetaPiano and FreePats. The audio hashes and lengths matched the catalog. Each old and current build ran all ten conditions per excerpt, giving 32,470 paired trials. At each of 44.1 and 48 kHz, direct input used Standard and Basic Strong. Simulated mic input used Standard, Pro Strong and Basic Strong with 42 dB attenuation before callback gain. These are host trials without phone acoustics. Each replay used the native tuning, A4 set to 440 Hz and the original 500 ms pre-roll. Start offsets and additional detuning are separate experiments.

Of 3,019 excerpts with a full second after onset, 2,984 passed the existing catalog screen. The other 35 remain visible in review. Across all lengths, 207 screened clips are shorter than a second and 56 clips have review flags. Eighteen clips end before 500 ms. The available samples were scored up to the file end, at most 1.2 s. A missing recording tail earns no penalty. The existing 48 kHz direct early status strings matched on all 12,988 version/profile/clip combinations. The 169-clip historical late panel matched on all 676 comparisons.

### Separate current failures from version changes

| Question | Finding |
|---|---|
| Initial lock on at least one of ten conditions | 2,882 of the 2,984 full screened clips in v0.0.16 |
| At least three blank late hops with three correct immediately before the gap | 458 clips. Natural releases and muted notes can qualify. |
| Additional evidence of a falling, periodic signal in the gap with a fundamental or coprime partials | 82 unique clips, 81 upstream files, 300 gaps across 299 replays. Of these clips, 57 have a qualifying gap that begins at or after 500 ms. |
| Evidence near the beginning, center and end of a gap | 60 clips. In 37 of these, the three 160 ms windows are disjoint. Windows within shorter gaps can overlap or coincide. |
| Reproduction | 62 clips in two or more configurations, 40 at both rates, 31 on both input paths. Eleven clips have at least one gap followed immediately by three on-guide hops. |
| Same early lock in both releases | 25,911 paired trials. The acoustic screen flags 267 trials in v0.0.15 and 266 in v0.0.16. Two entered the screen, both on one upright C♯3. Three dropped out because the early track changed, with identical 500–1,000 ms strings. |
| All late frame differences, full screened group | 626,640 positions per version. 333 gained and 41 lost on-guide readings. No newly off-guide positions. The 41 lost readings comprise 35 on C♯3 and 6 across two cello pizzicato B4 clips. |
| Outside that denominator | A short violin spiccato A4 lost one late match. A short clarinet A♯5 lost two following a failed initial acquisition on simulated Basic Strong. One trumpet G4 lost a hop beyond 1 s. All remain visible in losses.csv. |

The 82 clips are a review queue. The screen does not estimate the prevalence of defects. It favors long gaps with clear periodic sound. A periodic tremolo, overtone or resonating neighbor can pass. Low fundamentals can have too few cycles to qualify. Conditions overlap within files. For the cello B4 losses, RMS in the changed late spans was about −87 and −77 dBFS, much lower than the upright at −34 dBFS. Do not force these tails to stay voiced based on the label alone.

| Family | Full screened clips | At least one qualifying v016 gap | With a qualifying gap starting from 500 ms |
|---|---:|---:|---:|
| Bowed | 464 | 34 | 30 |
| Plucked | 449 | 23 | 12 |
| Piano | 552 | 13 | 9 |
| Pitched percussion | 345 | 11 | 5 |
| Organ | 69 | 1 | 1 |
| Brass | 408 | 0 | 0 |
| Woodwind | 636 | 0 | 0 |
| Free reed | 61 | 0 | 0 |

Sustained winds and reeds often have little decay within the recording. Keep them in handoff and pitch-response controls, and test forced decays on all families. In particular the current screen cannot clear a family of all tracking problems.

### First blank and later recovery

Instrumented replays reproduced the unmodified driver output on every selected event. The following categories describe the first missing output only. They do not identify a single causal line for each event.

| First blank | Events | Interpretation |
|---|---:|---|
| No matching candidate at merged, persistence and final observation checks | 208 | Study nomination, scoring and competing hypotheses before changing release policy. |
| Input below the active time-domain threshold | 43 | Of these, 39 occurred on attenuated simulated mic. |
| Low musical spectrum with insufficient PLL support | 35 | The early return in MONO clears the track before candidate merging. |
| Candidate present at the tracker, no winning voice | 12 | Examine probability margins, valid transitions and competing notes. |
| Mic settling | 2 | Check short attacks around initial floor learning. |

In 44 gaps from 21 clips a valid candidate encountered an active release guard with the −1.60 observation penalty. Another veto can coexist. On Standard 48 kHz direct, cello pizzicato C4 lost 12 hops from 501 to 787 ms. The tail flag appears on 11. Strumstick F♯3 lost nine hops from 382 to 596 ms with no merged candidate on any hop. They need different fixes.

### Upright C♯3 and counterfactuals

On MetaPiano meta_049_3, the v016 acquisition rule admits a correct reading at 143.5 ms instead of 167.3 ms. Keep that gain. In Standard the switch to a 4,096-sample spectrum at 358 ms produces a flux-only onset flag. From 524.8 through 572.5 ms the fractional harmonic test treats the strong 138 Hz candidate as a possible fourth partial of a much lower note. Weaker peaks near 104 and 240 Hz contribute. The existing onset flag also disables phase-based sustain. The tracker loses three consecutive candidate observations despite six PLL tracks and a strong 138 Hz period. The next valid observation is blocked after release. First blank to first returned reading spans 500.5 ms in Standard and about 476.7 ms in Strong. Strong has another isolated blank after that return.

| Temporary intervention | Correct C♯3 late frames over nine starts, Standard / Strong | Rapid transitions acquired out of 960 | Sustained other pitch | Decision |
|---|---:|---:|---:|---|
| v016 | 132 / 125 of 189 each | 604 | 76 | Reference |
| Suppress flux on discontinuous 4,096 windows | 189 / 149 | 464 | 154 | Reject broad change |
| Remove onset exclusion on PLL sustain | 189 / 189 | 596 | 85 | Reject broad change |
| Exempt the active fourth-partial hypothesis in the two-hit branch | 189 / 189 | 604 | 75 | Six changed transition rows, inspect further |
| Permit near-anchor re-entry without the tail test | 181 / 184 | 604 | 76 | Useful lead with risks on actual mutes |
| Require continuous lock, matching period and carrier, no surge and only two conflicting hits | 189 / 189 | 604 | 76 | Primary experiment |

All retained the 259 guarded daily passes. The narrow experiment reproduced all 960 transition records and the tracked daily metrics. Among 64 selected direct replays of 41 clips it added 35 late matches on only the upright, with no lost matches. This is good evidence for the specific mechanism but limited evidence of transfer. The near-anchor re-entry experiment gained 100 and lost 3 late matches on that selected panel. This supports a separate bounded re-entry study. No intervention has passed release validation.

## 2. What the tuning measurements show

Two different questions need different references. In the archived real timbre panel with imposed pitch travel and amplitude modulation, 242 of 576 crossings and 96 of 576 settlements passed. The late ±5 cent movement settled in 8 of 144 cases. Of the 144, 48 had no usable control for settlement and one lacked a usable rendered run. Keep those in coverage totals. The 87 remaining failures need direct review. For stationary amplitude modulation on recorded timbres, 248 of 1,224 valley readings were blank. Among 902 comparable readings, 85 differed from the dry result by over 5 cents. The corresponding synthetic fixed-minimum panel had zero blanks and zero errors over 5 cents in 1,474 readings per mode. Maintain both panels.

For two physical components, the release suite simulates a louder upper string moving up 12 cents over 350 ms while the lower one stays fixed. The motion starts at opposed first-partial phases. These 36 synthetic mixtures are replayed through three profiles. Reanalysis of the stored v016 hops adds the sustained endpoint criterion below.

| Opening pair | Recovered inside the interval for 3 frames | Within 1 cent of moving string for 3 late frames | Within 1 cent for ≥75% of last 300 ms |
|---|---:|---:|---:|
| Lower-to-upper amplitude 0.48 | 51/54 | 17/54 | 10/54 |
| Lower-to-upper amplitude 0.88 | 54/54 | 0/54 | 0/54 |
| Total | 105/108 | 17/108 | 10/108 |

Only 15 initial upper locks met the historical criterion, of which four crossed the movement midpoint. The endpoint metric includes acquisition failures. It requires ten of thirteen final readings. A unison arrival alone cannot identify which string was tracked. In a balanced mono mixture the musician's intended target can be unknowable. Track evidence of coherent motion and disclose ambiguity in the test data.

## 3. Implementation order and decisions

### A. Freeze the evaluation before editing MONO

1. Keep the full paired native table and repeat the v016 baseline with identical rendering for every new condition. Preserve the 56 review cases and separate short-clip counts. Give each excerpt a single vote in the headline table, report the eight family rates and an equal-family mean, and give a separate source-file-weighted view. The ten replays, shifted versions and offsets are correlated. Cluster uncertainty estimates by upstream hash. Use new source files and previously untried transformations for confirmation. The inspected bank is a regression set.
2. For every screen-positive input, annotate onset, last usable time, confidence and partial support from the source independently of the app. Sweep a short local window across the entire gap, including each edge, and use longer period-scaled windows for low notes. Check a candidate against half and double frequency fits, competing lines, decay and any renewed attack. Use a second off-line estimate and review disagreement. Prioritize the 37 disjoint-window positives, then the 23 remaining edge-supported clips, then the other 22. Compare short gaps, octave substitutions, low-level and near-threshold negatives. Retain the 458-clip audit pool and surface failures missed by the strict screen.
3. Run nine input start phases over one hop for the original bank on both rates and routes. Score from true onset without adding trailing samples. Test dry and constructed −6, −12 and −24 dB fades on all families, including winds, free reeds and organ. Include explicit damping, rests, a fresh same-note attack, an octave attack and overlapping fourths, fifths, semitones and leaps. Stop the credit clock at an independently determined end. For partial tails record observed duration and censor longer latencies. Obtain or use longer recordings for 2–8 s decays and slow beats. Looping a short sample is unsuitable as independent evidence of natural decay.
4. Reuse live A4 changes and C0–C8 limits. Decouple physical pitch from reference and sample rate. Compare identical PCM with A4 at 390, 415, 440, 442, 465 and 490 Hz where in range, and change physical pitch separately at noninteger offsets including ±49.9 and ±50.1 cents. Repeat with neighboring samples shifted near both analysis guards, A0 down to C0, and tones outside the valid boundary. Keep native, time-scaled and generated cases separate. Preserve signed physical error through changes in displayed target.
5. Freeze a new motion set with no source overlap with the original 82 and the follow-up 48 where practical. Split by original file. Test real tuning clips and public samples under the same evidence rules. Use independently identifiable stretches of kalimba, chromaharp, guitar and piano for field checks. Preserve unknown or overlapping segments as ambiguous. Give a slow time-varying natural note an aligned dry twin to separate imposed movement from vibrato or natural drift. A missing reference counts toward lost coverage. No inferred success from a silent or held reading.

### B. Prevent false releases before attempting re-entry

- In mono/scoring.cpp begin with the narrow continuation probe. It requires an established current hypothesis, matching waveform period and phase carrier, no partial surge and only the weak two-hit fourth-partial conflict. Keep stronger evidence for a genuine lower root, cold entry, competing notes, pickup handling and range checks intact. The numbers in narrow.py are experimental. Vary them on independent low-fundamental positives and neighboring timbres. Do not create a special case for an instrument, note number or start position.
- Tag whether an onset came from energy growth, a high-band attack, or flux alone on a newly resumed window. When revisiting a spectrum, previous phase may be initialized from the preceding hop while the clean magnitudes used for flux come from an older analysis. Compare a same-size, adjacent-hop estimate or corroboration from a continuously running window. Keep independent attack evidence live. The broad flux experiment failed. Avoid a global change to shared spectrum behavior.
- Extend stage logging backward from each first blank through the previous four hops. Track seed, refinement, score exit, winning competitor, release margin, carrier support and any actual re-attack. Run one-site removals and paired interventions where a candidate rejection, onset flag and taper interact. Check all 208 missing-candidate cases. The single upright example explains only part of them.
- In mono/persistence.cpp and mono/tracker.cpp separately test a short recovery path for a recently verified same note. Start with one to three hops of decaying evidence. Require a fresh measurement with coherent frequency and partial structure. Reject upper-only residual multiples and give a real new pluck priority. Blindly copying the last value into blank frames earns no credit. Forget the anchor on damping, silence, competitor takeover, a reference reset or expiry. Never use this path to start a new note.
- Investigate the 43 time-gate and 35 low-musical-energy cases independently in analysis.cpp and mono/mono_engine.cpp. Compare a period-supported sustain threshold with the present threshold in each noise profile. Prefer a narrow relaxation for real decays over a global gain change. Document background-only tradeoffs separately. Reject changes that turn noise or surviving partials into confident false notes.

### C. Improve tuning under beats in two stages

**Single moving pitch with a deep amplitude dip.** Track note continuity and permission to increase tuning speed independently. In mono/strobe.cpp keep the common-null brake on catch-up. Store time, confidence, signed displacement and frequency of clean partials around strong parts of the beat. A trough casts no direction vote and cannot increase velocity. Retain a short, aging pre-trough reference without carrying open gain across the phase reversal. Do not unwrap phase across a null. On recovery, compare reliable phase slopes estimated within separate good windows, normalized by partial number and inharmonicity, against independent spectral motion. Allow a bounded catch-up only on renewed agreement. One surviving partial requires longer confirmation. Clear motion history on a re-attack, contradictory evidence, reversal, a new note or timeout. Back off immediately when the turn ends. Measure the carrier and 1f–4f strobe direction and phase continuity separately from the published pitch.

**One stationary string plus one moving string.** First run an offline observer, then test the same idea with causal windows. Compare one drifting harmonic family against two families with one stationary line. Fit frequency, phase and slowly varying amplitude per partial, accounting for stiffness. Only subtract a stable component if independent partials and the next observations confirm a better fit. Track displacement of the residual component relative to the prior trajectory. Use a confidence threshold and hysteresis for handoff. With unresolved components, leave the current safe MONO behavior in place and report ambiguity. Never pass the synthesized answer, string identity or future samples to the engine. Quantify false pursuit of the stationary string and the delay introduced by any extra window. Ship this branch only if it improves held-out real mixtures and fixed-pitch controls stay safe.

**Counterexamples** · Pair every travel with the same audio held still, the same movement without beating and a fixed two-tone mixture. Cross the lower and upper moving strings, louder and quieter targets, opening and closing, passage through unison, relative phase, beat rates near 0.25–6 Hz, unequal decay, and re-plucks. Use single-voice AM and actual two-source interference separately. Sweep ±0.5, 1, 3, 5, 10 and 20 cents in 80–800 ms, at crests, flanks and minima, with stops, reversals and vibrato. Include actual source pairs of the same instrument as well as generated and modulated inputs. Use balanced subsets for the full interaction grid and an unseen subset for final selection. A smaller 0.5-cent displacement needs a tolerance tied to the step size, capped at one cent.

### D. Acceptance and packaging

| Panel | Decision before release |
|---|---|
| Decay | Retain early acquisition gains and upright 189/189 in each profile on the nine direct offsets. Reduce independently supported blank duration and worst recurring gaps across more than one family. Compare per-clip losses, p90 recovery, wrong-target runs and time held after mute. A lower blank count alone cannot pass. |
| Detection and handoff | Preserve the 259 guarded passes, 200 weak treble attacks and 36 treble transitions. Check all 960 balanced transitions individually against the existing 204/200/200 successes and 26/25/25 sustained other pitches. Replay the nine-start field piano C7–C8 baseline of 112/138/138 out of 234, plus low notes, wrong octaves, real reference changes and overlap controls. Inspect every lost prior success. |
| Stable beats | Maintain zero blanks and zero excursions over 5 cents at 1,474 synthetic minima per mode. Compare real AM versus dry at fixed coverage, absolute error, spurious direction, phase slips, overshoot and static false motion. Preserve or improve error outside the two-source interval. |
| True motion | Protect the historical 499/738 crossings and 384/738 settlements. Improve measured late ±5 cent tracking beyond 8/144 and compare to the 96/576 full motion set. Score direction, time to halfway, first three valid hits, endpoint occupancy, time outside tolerance and signed strobe movement. Show the all-trial denominator, the common-lock subset and control coverage together. |
| Moving strings | Report pre-lock, in-range, three matching readings and sustained endpoint separately. Improve on the 10/108 endpoint baseline and show progress in the 0.88 ratio stratum on an independent panel before enabling two-component pursuit. Keep the experimental path out if ambiguous mixtures degrade the working single-note path. |
| Cost and release | Profile callback deadlines and dropped samples on real devices. Optimize redundant work after accuracy. Compare v016, each candidate alone and their combination. Retain only verified branches. Keep app and Dev packages separate, English development notes under docs/v017, and preserve the local Android SDK setting and release ignore rule. Record shipped changes only in the in-app history. |

If the two-component model is inconclusive, release the validated decay and single-pitch movement changes independently. Keep MONO automatic and defer a new response selector.

See the [pilot guide](../../tests/release17/pilot/REPLAY.md) for the methodology and results tables. The plan sets proposed acceptance tests. Unmeasured improvements remain objectives.
