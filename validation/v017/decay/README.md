# Decay and onset alignment

[Interactive review](index.html) · [Reproduction](../../../tests/release17/README.md) · [Baseline assessment](../pilot/summary.csv) · [Source-level trace investigation](../stages/README.md) · [Release summary](../README.md)

## Native excerpts

The common bank has 3,247 unique excerpt hashes, 2,577 upstream file hashes, 71 instrument or technique labels and eight families. We retained flagged material. Each run contributes only the available positions, with no credit or penalty after the last recorded sample. Use [paired](paired.csv) for all 32,470 paired trials and for individual strata. The primary denominator is 2,984 unflagged recordings with at least one second of material. Each full trial has 21 positions in the half-open interval from 500 to 1,000 ms. The 207 shorter screened clips and 56 review clips have separate rows. In the full group only, a blank at one position is 1/626,640 of the late total. Frames at other times should not be divided by this denominator.

The ten candidate files ending in `-17.csv` correspond to the [pilot](../pilot/) files with the same stems. Identifiers, first hop, hop size and lengths must agree before the marks are compared. The SHA in a candidate row covers the trimmed CSV block from the host frame driver. Direct means native levels entering the MIC algorithm. Mic means a simulated callback with −42 dB attenuation, gain, hold and clipping. The rates are 44.1 and 48 kHz. Pro Strong is present on the simulated path. Basic Strong and Standard are present on both.

[Changed intervals](changed.csv) include all positions that changed nominal pitch class or voice status, including early and short tails. [Cluster estimates](cluster.csv) describe the change in late on-guide percentage points. The primary estimate gives each excerpt one vote after averaging its ten trials. The other estimates weight upstream files and families equally. The intervals use 2,000 bootstrap draws of upstream hashes with replacement. They describe this regression set and its clustering. They cannot remove selection bias or predict the distribution on a particular phone.

## Fixed gaps and re-screening

[Gap list](gaps.csv) · [Group totals](gap-groups.csv) · [Local evidence](gap-hops.csv) · [Stricter check](crosscheck-summary.csv) · [Rescreen](screen-summary.csv)

The original screen retained a falling, periodic signal in the middle of 300 v016 gaps on 82 excerpts. A gap is a run of unvoiced frames after a correct acquisition. These particular gaps have at least three immediately preceding on-guide hops, at least three blanks at 500–1,000 ms and acoustic support at the center. Some start early or run past 1 s. They contain 7,339 positions in total, including 4,411 within 500–1,000 ms. These are correlated trials on 81 source files. The fixed gap table is the correct denominator for recovery. Its 90th percentile measures the longest remaining contiguous blank within each original gap. Duration clips the last hop to the available source length.

The screen does not certify an audible defect. A ringing neighbor or tremolo can pass, while very low notes may have too few cycles for a decision. For extra scrutiny, 215 events have independent support at the two edges and center. In 138 events those three windows do not overlap. We also sweep every original gap using windows contained within its boundaries, at least 100 ms or eleven nominal cycles where available. The time-domain screen checks periodicity and level, with corroborating spectral lines. The [additional spectral analysis](crosscheck.csv) evaluates candidate families at half, nominal and double frequency. It checks line coverage, scatter between partials and renewed energy. The stricter `both` view requires the original falling-signal test and the additional spectral test. Both use the same audio and nominal label, so agreement is corroboration rather than independent ground truth. None of these labels enter the tuner.

The v017 screen uses identical selection rules on its own gaps and is reported separately. A shorter gap can stop qualifying. A formerly disconnected segment can also acquire enough early evidence to enter the queue. Changes in membership and recovery of measured positions answer different questions.

### What improved

The fixed v016 gaps shrank from 170.924 s to 155.726 s in aggregate. The totals include correlated replays of the same audio. In 53 of 300 gaps there was at least one on-guide gain. Five gaps closed completely and 247 did not improve. The 90th percentile of the longest remaining blank fell from 37 to 36.1 hops. In the disjoint subset this percentile stayed at 37 hops. Very long interruptions are still common in this selected group.

| Original gap family | Gaps | Recovered / previously blank positions | With both evidence checks, recovered / eligible |
|---|---:|---:|---:|
| Bowed | 118 | 26 / 2,708 | 26 / 878 |
| Organ | 5 | 0 / 116 | 0 / 59 |
| Piano | 59 | 41 / 1,312 | 39 / 640 |
| Pitched percussion | 52 | 322 / 1,732 | 273 / 1,409 |
| Plucked | 66 | 249 / 1,471 | 245 / 876 |
| Total | 300 | 638 / 7,339 | 583 / 3,862 |

The counts above span the entire gap. Restricting the same comparison to 500–1,000 ms gives 488 recoveries out of 4,411 blanks, or 473 out of 2,485 with both checks. There was no new off-guide position inside any of the original gaps. Among the full screened trials, 27 more had three consecutive on-guide positions in the late interval. No previous three-hit success in that interval was lost. Earlier acquisition scores on all 32,470 trials were also preserved. Unflagged short excerpts and review excerpts remain in the broader comparisons.

The [new screen](screen-summary.csv) selects 289 gaps rather than 300. This number can change simply because a longer correct segment now qualifies for screening, or because the remaining gap is too short to qualify. Of the [58 replay changes](rescreen-changes.csv), 16 left the screen, 37 changed intervals and five entered it. The five entrants came from three pitched percussion excerpts. Each gained a correct reading immediately before a gap. None of the five acquired a new blank. Pitched percussion consequently shows **more** screened gaps (52 to 55) despite having 200 fewer blank positions among those gaps.

Of the [41 late matches lost between v015 and v016](prior-losses.csv), 35 returned on the felt upright C♯3. The two B4 cello pizzicato recordings still lacked one and five matches respectively.

### Precision of recovered observations

[Per-position frequency comparison](precision.csv) · [Grouped absolute differences](precision-summary.csv)

The 50-cent note band cannot establish tuning accuracy. We replayed the recovered passages and verified their hashes. On the 48 kHz direct source we compared each reading to the locally strongest peak within 10% of the label, interpolated on a zero-padded Hann spectrum. Each window was contained in the original gap. A usable reference required both signal checks, a fundamental within 12 dB of the largest peak, and a local maximum away from the search edges. This left 573 of 638 recovered positions. Median absolute difference was 0.173 cents and the 90th percentile was 1.777 cents. Of those 573, 475 were within one cent and 553 within five. Restricting observations to within 12 ms of the window center left 500 positions, of which 485 were within five cents.

These peaks are local frequency estimates. They can move with partial interference and differ from the slower tuning reference. The piano result is one recording. The engine gave 137.993–138.079 Hz across its 41 restored positions while the surviving local reference varied substantially. On the 29 eligible comparisons its median absolute difference was 6.65 cents. This is a clear recovery of note identity with unresolved fine tuning accuracy. Plucked and pitched percussion trials supplied 518 of the 573 eligible positions and dominate the aggregate.

## Start phases

[Per-condition summary](start-summary.csv) · [All changed rows](start-changes.csv) · [Upright C♯3](upright.csv) · [Displaced or adverse readings](investigate.csv) · [Unique trial counts](all-positions.csv)

The dense panel combines all 82 positive excerpts with one deterministic unflagged example from each available instrument label. That gives 152 distinct excerpts after deduplication. All ten conditions run on all nine phases, including phase zero. The other 3,095 excerpts use all ten original zero-pad conditions and eight added starts in one condition per excerpt. This assignment rotates through all ten configurations within groups sorted by instrument and clip hash. We kept the zero-pad scores separate in all-positions.csv. In start-summary.csv each panel includes its matching zero-pad start. Do not add the two kinds of summaries.

Every shift adds a rounded multiple of 1/9 of one analysis hop before the original lead-in. Scoring subtracts the exact sample pad and stops at the original recording end. All additional starts use new v016 and v017 passes. The completed design contains 32,470 + 12,160 + 24,760 = 69,390 paired trials. It samples the entire bank at nine phases with denser coverage for the targeted panel. It is not the 292,230-trial Cartesian product. Positions gained and lost can cancel on the same trial. Inspect the strings for isolated gaps that merely changed time.

## Supplemental tests

The [long generated signals](long-summary.csv) contain eight post-onset seconds, a 500 ms lead, and a separate 500 ms hard mute. The late score includes 2–8 s. Twelve off-grid carriers, two sample rates, six A4 settings, slow rates from 0.25 to 0.81 Hz and two modes make 24 trials per scene. The second oscillator in the stationary pair is 92 percent of the first in amplitude. The pair interval is the accepted range for that scene. Each of the three stationary scenes kept all 6,048 later readings inside the five-cent margin in both builds. No trial was voiced 120 ms or more after the cut. Without AM, all 24 turns and reversals reached three consecutive readings within a cent in the next 600 ms. With AM, 23 outward turns and 20 returns met that criterion in each version. These are generated signals, with no looped recording or claim of a natural eight-second decay.

The [threshold alternatives](alternative-summary.csv) are isolated v016 experiments on 299 selected replays only. `time` halves the front threshold while voiced. `level` halves the early return threshold on low musical energy. `both` combines them. `longer_sub` extends eligibility of the downsampled same-track pass from five to 68 hops. `both_modes_sub` additionally allows Standard at that one merge check. Earlier filtering still applies. The first-blank column counts events, while gains and losses compare whole streams in that subset. None of these variants ships. A screen of known dropouts alone cannot establish handoff safety on a general-purpose tuner.

### Why the lower front gate did not ship

The [threshold sweep](alternative-summary.csv) fixed the first blank in 39 of the 43 cases that stopped at the front gate. A separate [quiet transition test](quiet-summary.csv) used 36 paired trials per scene on the experimental build with only that gate halved during sustain. All 216 trials first established the intended pitch in both versions. After a 44 ms crossfade ending at 500 ms, we counted readings within 50 cents of the initial note during 600–1,150 ms. A higher count helps only in the first row below.

| New signal near the threshold | Original v016 | Lower gate |
|---|---:|---:|
| Same note | 52 | 492 |
| Pure second harmonic | 45 | 235 |
| One semitone higher | 49 | 249 |
| Frequency ratio 1.513 | 49 | 252 |
| Silence | 0 | 0 |
| White noise | 0 | 0 |

The original and modified builds both released on silence and noise. The modified build persisted through many more real pitch changes. A mute-only regression would have missed this problem. The [individual tracks](quiet-controls.csv) include input hashes and the number of voiced positions regardless of pitch. The v017 release was also run on all 216 trials. All 216 tail status strings matched unmodified v016. Only the experimental v016 variant used the lower front gate.

### Which change recovered the note?

[Isolated runs](branches.csv) · [Contributions](branch-summary.csv)

The 380 paired replays are the union of the 299 preselected trials and every native trial with a changed status. To isolate effects we kept the v017 class layout and strobe unit, compiled the prior scorer against the same headers and substituted a no-op for the tail measurement where needed. Disabling both changes matched v016 on all selected status strings. Enabling only the fourth-partial exception recovered 41 positions in two gaps on the upright. Enabling only the measured tail recovered 597 positions in 51 other gaps. The combined version recovered 638, with no off-guide position inside any of those original intervals.

On the entire timelines of those 380 trials the scoring change added 54 on-guide positions, including ten corrections from other pitches. The measured tail added 703 on-guide positions and eight previously blank off-guide positions. An established overtone can still have enough energy and coherence for the fresh measurement to prolong it. The effect is visible even though the net count of off-guide positions on the native panel declined by two. The isolated replays explain changes in the selected rows. They do not measure cancellations or unobserved regressions of each alternative across the rest of the bank.

## Adverse readings across all starts

[Nonduplicated totals](whole-trials.csv) · [Trial-level review](investigate.csv) · [Verified Hz differences](frame-review.csv) · [Source spectra](off-guide.csv)

Across 69,390 trials, counting each input and pad only once, the three panels contributed 5,096 gained and two displaced accurate readings. No trial lost a three-hit success early, late or overall. No trial lost total correct coverage. The two individual losses were a single missing observation that moved from 403 to 522 ms on a C3 piano and one from 604 to 628 ms on a B♭2 tuba. Both were in Basic Strong, direct at 48 kHz.

| Panel, whole available span | Trials | Newly off-guide | Off-guide to on-guide | Trials with an off-guide run ≥3, v016 → v017 |
|---|---:|---:|---:|---:|
| Native | 32,470 | 8 | 10 | 2,121 → 2,120 |
| Dense panel, extra starts | 12,160 | 2 | 34 | 1,231 → 1,230 |
| Other excerpts, extra starts | 24,760 | 9 | 82 | 1,582 → 1,580 |

None of the 19 new off-guide readings created a first run of three consecutive errors on a previously unaffected trial. Each extended an existing run. We extracted the actual frequencies for every concern, replayed both traces and checked the status strings. We then measured the source over up to 95 ms on each side of each newly off-guide position. These comparisons retain the original catalog score regardless of interpretation.

* **Ten** positions were 53.8–55.3 cents above the C♯4 catalog pitch on a đàn tranh already flagged by the source review. The local fundamental was 285.69–285.88 Hz and was the dominant line. Each added reading was within 1.8 cents of that line. These ten catalog errors have physical pitch support.
* **Six** positions prolonged the third harmonic of a Hang F4 in three Strong replays at 44.1 kHz. The nominal root was only 8.55–9.07 dB below the dominant line at 1,051.4 Hz. A real competing root was available.
* **Three** positions extended an octave-high estimate by one hop each, twice on viola C3 and once on violin A3. The low root was about 49 and 22 dB below the strongest line respectively.
* An additional two trials on the same B2 piano acquired a three-hop octave run where a three-hop third harmonic had occurred. The near-octave decision improved two earlier readings per trial but still did not resolve that later run. Across all panels the number of trials with a sustained octave or double octave fell from 2,125 to 2,124. An unchanged or lower aggregate can conceal this change in error type.

The dense panel deliberately oversamples failures and selected controls. Its totals should not be interpreted as a uniform distribution across the bank. All on-guide, octave and blank metrics describe sampled engine reports. A listener may not perceive a single changed hop on the display.
