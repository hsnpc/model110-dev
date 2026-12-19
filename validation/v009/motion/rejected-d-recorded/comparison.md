This diagnostic is preserved for the rejected candidate D. Separate controlled stationary-beating checks prevented its adoption. It is not the v0.0.9 release result.

# Rejected candidate D: expanded recorded motion comparison against v0.0.8

Both builds replayed the same 82 recordings, 738 imposed-motion variants and 164 unmodified-envelope controls (902 replays per build). All variant and source hashes, reference tables and post-motion frame timestamps match. The v0.0.8 baseline was measured before the proposed engine changes. The candidate D run used host archive SHA-256 `30ccf547bf81f66e8ea4f40d804fa85131ab3f0331a1313222f0f964fa95ef64` and native player SHA-256 `f34a14397228d91625c9b41e4d76abaa02822070f558be080c1a510ea6910444`. See `tests/motion9/recorded/README.md` for the generation and scoring methodology.

| Metric | v0.0.8 | Candidate D |
| --- | ---: | ---: |
| Post-motion output slots | 23,616 | 23,616 |
| Missing slots | 2,720 | 2,720 |
| Coarse wrong or >50-cent delayed slots | 1,249 | 1,249 |
| One-octave errors | 212 | 212 |
| Valid relative comparisons | 19,116 | 19,116 |
| Valid late comparisons | 9,011 | 9,011 |
| First midpoint crossings | 544 | 547 |
| Three-consecutive-frame midpoint crossings | 499 | 500 |
| 1-cent relative settled trials | 410 | 410 |
| Stricter scaled-tolerance settled trials | 384 | 384 |
| Median common late error (619 trials with ≥3 common late pairs) | 0.6663 c | 0.6588 c |

These values do not imply absolute concert-pitch accuracy or Android screen latency. A coarse wrong slot can also be a lagged wide tuning turn. Pair scoring accounts for the waveform's mapped source clock. Uncertain or absent independent spectral estimates fall back to the annotated spectral offset for coarse classification.

The frame-level audit found zero changes in missing/wrong/octave or valid-pair flags, and zero changes in the mapped-control pitch values at the recorded precision. The warped pitch estimate changed in 96 slots across four source recordings. There were three newly measured first midpoint crossings and no lost first crossings. On the common crossings, median and 90th-percentile paired delay changes remained zero. The strict scaled settlement count was unchanged at the individual trial level.

Six common late-trial median absolute relative errors changed by more than 0.5 cents:

| Clip | Mode / path | v0.0.8 | Candidate D |
| --- | --- | ---: | ---: |
| Meta F3 piano | Standard / medium | 2.813 | 1.598 |
| Meta F3 piano | Standard / wide | 30.910 | 0.362 |
| Meta F3 piano | Strong / wide | 29.079 | 0.244 |
| Iowa G5 piano | Strong / reverse | 22.305 | 15.008 |
| VSCO2 viola pizzicato | Standard / medium | 12.269 | 4.184 |
| Iowa D♯3 cello pizzicato | Strong / reverse | 18.171 | 26.887 |

The cello row is a remaining relative-response regression. Both builds fail to settle after the reversed 32-cent motion. The independent source spectral fit is unavailable in the final plateau, so the error is measured relative to the same-version time-mapped control. In that tail, the baseline warped estimate holds approximately −25.497 cents relative to the catalog nominal pitch; the candidate holds approximately −36.392 cents before catching up toward −26.909 cents near the end. The unwarped control remains approximately −19.326 cents in both builds. Inspect this weak, decaying source separately before adding further tuning-state changes.

This panel shows no new coarse detection failures and modest relative-response improvement, with a sparse late-tail tradeoff. It does not establish zero degradation of all possible instrumental trajectories. The existing broad direct-recording panel and known-truth stationary/beat controls remain separate release checks.
