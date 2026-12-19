# Expanded recorded motion comparison: v0.0.8 to v0.0.9

Both builds replayed the same 82 recordings, 738 imposed-motion variants and 164 no-warp controls (902 replays per build). All variant and source hashes, reference tables and post-motion frame timestamps match. The v0.0.8 baseline was measured before the proposed engine changes. The final v0.0.9 candidate E run used host archive SHA-256 `be22b083bbc3a8fd66cf22ad3b295e24cb6afc7e76f033176351d5df83ef6484` and native player SHA-256 `73c60942b874f77a374f062090d5be25a370985d68e8f1e1f08b4a72aa88b289`. See `tests/motion9/recorded/README.md` for the generation and scoring methodology.

| Metric | v0.0.8 | v0.0.9 |
| --- | ---: | ---: |
| Post-motion output slots | 23,616 | 23,616 |
| Missing slots | 2,720 | 2,720 |
| Coarse wrong or >50-cent delayed slots | 1,249 | 1,249 |
| One-octave errors | 212 | 212 |
| Valid relative comparisons | 19,116 | 19,116 |
| Valid late comparisons | 9,011 | 9,011 |
| First midpoint crossings | 544 | 545 |
| Three-consecutive-frame midpoint crossings | 499 | 499 |
| 1-cent relative settled trials | 410 | 410 |
| Stricter scaled-tolerance settled trials | 384 | 384 |
| Median common late error (619 trials with ≥3 common late pairs) | 0.6663 c | 0.6588 c |

These values do not imply absolute concert-pitch accuracy or Android screen latency. A coarse wrong slot can also be a lagged wide tuning turn. Pair scoring accounts for the waveform's mapped source clock. Uncertain or absent independent spectral estimates fall back to the annotated spectral offset for coarse classification.

The frame-level audit found zero changes in missing/wrong/one-octave/two-octave or valid-pair flags, and zero changes in the mapped-control pitch values at the recorded precision. Those are frame-level comparisons rather than offsetting aggregate counts. The warped pitch estimate changed in 43 slots across two source recordings. There was one newly measured first midpoint crossing and no lost first crossings. On the common crossings, median and 90th-percentile paired delay changes remained zero. The strict scaled settlement count was unchanged at the individual trial level.

Two common late-trial median absolute relative errors improved by more than 0.5 cents, and none worsened by more than 0.5 cents:

| Clip | Mode / path | v0.0.8 | v0.0.9 |
| --- | --- | ---: | ---: |
| Meta F3 piano | Standard / wide | 30.910 | 0.362 |
| Meta F3 piano | Strong / wide | 29.079 | 0.244 |

The previously slow first midpoint crossings on these Meta piano ramps improved from 497.33 ms late to 259.00 ms late in Standard and 187.50 ms late in Strong. Iowa G5 piano Strong/Reverse improved from 416.90 to 297.86 ms late, and its Standard/Reverse first crossing became measurable at 321.67 ms late. These are single-crossing relative response metrics. The stricter three-frame crossing results remain unchanged.

The conservative final candidate also eliminates the earlier rejected candidate D's recorded late-tail regression on `iop_cello_pizz_pp_suld_d3b3_051` in Strong/Reverse. That row's common late relative error is unchanged from v0.0.8 at 18.17107 cents. It remains a difficult, unsettled response in both builds. The rejected D recorded panel and its separate diagnostic report are retained under `rejected-d-recorded/`. D was not adopted because separate controlled stationary-beating checks revealed false tuning movement.

This panel shows no new coarse detection failures and focused relative-response gains, while most recorded motion cases remain unchanged. It does not establish zero degradation of all possible instrumental trajectories. The existing broad direct-recording panel and known-truth stationary/beat controls remain separate release checks.
