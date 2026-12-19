# Third-partial stress test

The [protocol and generator](../../../tests/release10/thirds/README.md) define 96 same-string cases and 48 independently attacked high notes. The reference run used the frozen v0.0.9 host core. The first run, the stored result and a second full comparison against the same v0.0.9 binary produced matching trial records. Every baseline trial had an established earlier pitch. See [baseline summary](009/summary.csv), [individual trials](009/trials.csv) and [executable, script and input identities](009/identity.json).

| v0.0.9 scene | Conditions | Three-frame hit | Three-frame hit from 140 ms | Three-frame upper run | Wrong voiced frames | Missing frames |
|---|---:|---:|---:|---:|---:|---:|
| Same string, swell | 24 | 24 | 4 | 20 | 253 | 0 |
| Same string, bend | 24 | 24 | 6 | 23 | 285 | 0 |
| Same string, gap | 24 | 8 | 5 | 19 | 310 | 19 |
| Same string, fast pluck | 24 | 10 | 7 | 17 | 148 | 20 |
| Independent upper over tail | 24 | 24 | 24 | 24 | 99 | 0 |
| Independent upper after gap | 24 | 24 | 24 | 24 | 43 | 20 |

On the same-string probes the reference stays near the root on 163 of 960 late frames. Of 1,440 full-window frames, 405 are correct, 916 are near the third partial, 80 have other pitches and 39 are untracked. Despite a three-frame hit on every swell and bend, 43 of these 48 runs also lock to the high line for three or more frames. Prior pitch carryover makes the first-hit statistic insufficient here.

On the independent high controls the new pitch is acquired in all 48 cases, with a median time of 94.643 ms to the first of three correct frames and 566 of 576 late frames near the upper root. The 142 off-target frames in the full 816-frame window include earlier legitimate tones during handoff. Score losses and delays individually. Avoid aggregating this group with the opposite same-string objective.

## Final v0.0.10 comparison

The final host archive SHA-256 is `fb6dc97d6afe921d8d8b228ca0ff9dcad3375ab5362063545793e31eafb45034`. Both v0.0.10 panels used the same host player. The input PCM and generator hashes match the corresponding v0.0.9 baselines. Every scored tracked/untracked flag is unchanged across both panels. All timings refer to native simulation only.

| Same-string measure | Development v0.0.9 → v0.0.10 | Reserved v0.0.9 → v0.0.10 |
|---|---:|---:|
| Trials with a late run of three correct frames | 22 → 96 of 96 | 19 → 38 of 48 |
| Trials with three consecutive near-3f frames | 79 → 0 | 34 → 11 |
| Correct frames in full window | 405 → 1,321 of 1,440 | 394 → 641 of 816 |
| Frames near the third partial | 916 → 0 | 363 → 119 |
| Other off-target voiced frames | 80 → 80 | 58 → 55 |
| Missing frames | 39 → 39 | 1 → 1 |
| Correct frames from 140 ms | 163 → 954 of 960 | 194 → 421 of 576 |

The development panel has 916 off-target frames now on the lower root and no loss of correct frames. Every original three-frame late success remains. The six late off-target frames are in the swell and gap scenes. Three correct frames sometime in the late window can coexist with other wrong estimates. The full-window total of 80 other errors includes 76 frames in the gap and fast pluck scenes.

The reserved matrix and its v0.0.9 baseline were frozen before testing a release candidate. The initial candidate (archive SHA-256 `bf0dba24b4492efe4632fd435cd4681e3147ee09d9291dad93b867e060aa61ba`) was evaluated once on the reserved panel. A separate low-note transition and a single kalimba frame in other regression tests led to a revision. Both panels were rerun on that revision (archive SHA-256 731b21c078e3c42f6348c5ce49acd65fd36e6eb66283ec79fda1da9500485c4b) and again after a separate strobe phase reset fix. Generators and baselines stayed unchanged. Each rerun reproduced all four CSV tables per panel byte for byte, including individual host output digests. The host output here records MONO frequency, target, tracked state, clarity and RMS. Phase correctness is assessed separately. These reruns repeat the original challenge and supply no additional independent validation samples. The v0.0.10 run converted 247 off-target frames to correct estimates. It retained all earlier late successes and added 19. The restrike scene improved from 10 to 16 late hits out of 16, and the weak return after the gap improved from 5 to 14 of 16. The downward turn and reversal remain difficult with 4 → 8 of 16 late hits and 9 remaining held third-partial errors in 16 conditions.

| Independent upper-note measure | Development v0.0.9 → v0.0.10 | Reserved v0.0.9 → v0.0.10 |
|---|---:|---:|
| Acquired and also acquired in the late window | 48 → 48 of 48 | 45 → 45 of 48 |
| Median time to start of first correct run, successful cases | 94.643 → 94.643 ms | 118.095 → 118.095 ms |
| Correct frames in full window | 654 → 654 of 816 | 502 → 500 of 720 |
| Correct frames from 140 ms | 566 → 566 of 576 | 442 → 442 of 480 |
| Slower successful handoffs | 0 | 2, one input in both modes |

All 48 independent upper-note outputs in the development panel match their v0.0.9 host output hashes exactly. In the reserved set one 48 kHz upper attack shares the stretched third of the decaying prior string, 364.066 Hz → 1,092.604 Hz. The engine stays on the earlier string for one extra hop in each suppression mode. The first three-frame run starts at 142.667 ms instead of 118.833 ms, a delay of about 23.83 ms. All other reserved upper trials retain identical host output hashes. Late per-frame categories are unchanged for every independent high attack. Three short upper attacks missed by the prior version remain missed.

[Final development measurements](010/summary.csv) · [Development changes](010/changes.csv) · [Development trial pairs](010/paired.csv) · [Reserved reference](holdout009/summary.csv) · [Reserved final](holdout010/summary.csv) · [Reserved changes](holdout010/changes.csv) · [Reserved trial pairs](holdout010/paired.csv)
