# MONO tuning and continuity, v0.0.9 to v0.0.10

This report covers the fixed 638 controlled cases, 738 imposed-motion comparisons and six previously tested phone recordings. The seventh recording and new harmonic controls are scored separately. [Reproduction](../../../tests/release10/motion/README.md) · [Baseline audit](baseline.json) · [Candidate summary](summary.json)

## Baseline provenance

The archived v0.0.9 field panel contained a stale build identifier in `field/final_candidate_build.json` that also appears in the rejected prototype's build record. We checked the final v0.0.9 core and player against the top-level native manifest, synthetic panel and recorded-motion digest. We verified the v0.0.9 app headers and sources, the six archived PCM digests and all 82 recorded-motion source files. A fresh v0.0.9 replay of the six private recordings in both modes matched all **18/18** archived field streams byte for byte. Those streams contain 90,786 MONO frames plus six harmonic logs. The preserved measurements remain usable.

The v0.0.9 controlled tests and recorded-motion reference tables were taken from the frozen v0.0.9 kit. We checked generator hashes, case and frame counts, and recorded decompressed stream digests. The earlier field shots show v0.0.5 or v0.0.8, so only the replays directly compare v0.0.9 with v0.0.10. All clips ran continuously with no resets at the scored windows. A frame's time refers to its input sample, including the recorded audio offset where applicable. The MIC host player approximates capture gain but cannot reproduce the Android audio path or screen latency.

## Controlled motion and stationary beats

See the [546-condition table](synthetic/summary.csv), [beat holdout](beat-holdout/physical_bounds.csv), [four-band comparison](synthetic/ring-paired.csv) and [overlap results](overlap/paired.csv). All controlled MONO traces match at the stored precision. The 546 primary and 60 stationary mixtures also match on the logged harmonic phase, confidence and availability of all four native strobe bands. The 32 overlap tests log MONO and target behavior only.

| Diagnostic | v0.0.9 | v0.0.10 |
|---|---:|---:|
| Primary acquisition by 500 ms | 536/546 | 536/546 |
| Primary late missing / outside 50 cents / outside 200 cents | 2 / 192 / 0 | 2 / 192 / 0 |
| Successful MIC midpoint delay, median, Standard / Strong | 91 / 91 ms | 91 / 91 ms |
| Primary moving trials settled within one cent, MIC Standard / Strong | 163 of 190 / 166 of 190 | 163 of 190 / 166 of 190 |
| Stationary unequal-source holdout acquired | 60/60 | 60/60 |
| Holdout late missing / outside 200 cents | 0 / 0 | 0 / 0 |
| Holdout frames >0.5 cents beyond both physical pitches, Standard / Strong | 324 / 239 | 324 / 239 |
| Largest excursion beyond that range, Standard / Strong | 25.03 / 30.87 cents | 25.03 / 30.87 cents |
| Overlap successors acquired | 28/32 | 28/32 |
| Overlap missing / large ghost frames | 0 / 288 | 0 / 288 |

The preserved deviations on stationary mixtures and the common-divisor errors on overlapping A2 to D3 remain open issues. A mixed phase derivative can fall outside the two physical source frequencies near a null. The comparison tests for changes on identical inputs, without treating a mixture midpoint as an exact pitch.

## Recorded instruments with imposed pitch trajectories

The test compares 738 trajectories in eight instrument families against their unwarped controls. [Paired summary](recorded/paired-summary.csv) · [Strict response](recorded/paired-response.csv) · [Frame changes](recorded/frame-integrity.json)

| Post-motion diagnostic | v0.0.9 | v0.0.10 |
|---|---:|---:|
| Sample clocks | 23,616 | 23,616 |
| Missing | 2,720 | 2,720 |
| Outside 50 cents of the warped reference | 1,249 | 1,249 |
| One-octave / two-octave errors | 212 / 0 | 212 / 0 |
| Valid control pairs | 19,116 | 19,116 |
| Midpoint crossings, one frame / three frames | 545 / 499 | 545 / 499 |
| Settled within one cent / stricter scaled tolerance | 410 / 384 | 410 / 384 |
| Median late error on common eligible pairs | 0.6588 cents | 0.6588 cents |

All 23,616 exported frames match byte for byte after decompression. This includes all 386 C6–C8 trajectories. The existing midpoint delay distributions and late errors on common control pairs remain unchanged. The panel provides evidence for retained behavior without establishing faster fine tuning.

## Six earlier recordings

The [per-mode comparison](field/summary.json) pairs all 90,786 MONO frames. The previous 428 attack anchors retain exactly the same acquisition flags, first-match times, in-range counts, other active counts and missing frames in each mode. No previously tracked frame becomes missing.

| Diagnostic | Standard, v0.0.9 → v0.0.10 | Strong, v0.0.9 → v0.0.10 |
|---|---:|---:|
| All anchors acquired | 373 → 373 of 428 | 374 → 374 of 428 |
| Digital piano C6–E7 | 90 → 90 of 93 | 90 → 90 of 93 |
| Digital piano F7–C8 | 78 → 78 of 99 | 80 → 80 of 99 |
| Guitar 86, estimated 108 Hz crossing delay | 359 → 359 ms | 359 → 359 ms |
| Chromaharp 88 first wide upward sweep, within 50 cents | 10 → 10 of 14 | 9 → 9 of 14 |
| Chromaharp 88, maximum MONO deviation near the measured dips | 5.516 → 5.516 cents | 3.090 → 3.090 cents |
| Total active frames | 33,898 → 33,911 | 32,755 → 32,755 |
| Already-active frames with a pitch change ≥50 cents | 4 | 2 |

The selected tuning ramps, all guitar crossing times, the three fine steps and the 170.56–173.86 s beat-like interval with four native bands preserve the measured v0.0.9 results. The acoustic origin of these amplitude dips is uncertain. The controlled stationary pairs provide the known no-turn reference. See the individual [Standard](field/standard/) and [Strong](field/strong/) tables.

### Review of changed field intervals

The [changed intervals](field/changed-intervals.csv) all fall outside the annotated attack windows. They are reported separately from attack successes. The tables also retain changes in four harmonic bands from the tuning replays.

- In chromaharp 84, two six-frame Standard runs at 185.87–186.18 s recover approximately 331 Hz from a previously missing result. The recording contains components near 330, 660, 992 and 1,658 Hz plus overlapping resonances. The recovered note is acoustically plausible but there is no single intended note label for that interval.
- In 84, two Standard frames and one Strong frame near 198.60 s move from 1,139 Hz to about 380 Hz. The preceding 379.5 Hz string decays into a segment dominated by its third partial. The competing interpretation of a residual high line is ambiguous. This is too brief to establish stable recovery.
- In chromaharp 88, isolated frames near 216.20 s in Standard and 220.16 s in both modes move from the high line toward its approximately 356 Hz and 311 Hz roots. The surrounding outputs remain high. At 235.82 s one missing Standard frame becomes a 335 Hz estimate just before the existing 334 Hz estimate. The isolated low readings improve agreement with the surrounding series in some frames but can also add a momentary native jump. These changes do not establish a sustained lock or a visible screen improvement.

The older 36 Hz guitar common-divisor error and the Strong chromaharp octave error remain. Raw acoustic input, attack intent and display polling cannot be reconstructed from these recordings alone.
