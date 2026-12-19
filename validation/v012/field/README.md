# Chromaharp and piano replay · v0.0.11 → v0.0.12

The capture contains 54 complete streams and 316,168 paired hops. The driver produced byte-identical output on 44/54 streams. Each recording ran in both profiles at nine sample offsets. Starts on the same soundtrack are correlated. These results measure host replay of recorded audio. The phone's original microphone signal and live display may differ. Single values indicate unchanged counts.

[Method, reproduction and scoring definitions](../../../tests/release12/field/README.md)

## Piano · recording 2594

A hit needs three consecutive hops within ±50 cents before 500 ms or the next strike plus 100 ms, whichever comes first. The strict column stops at the next strike. Both rules exclude the extension on C8 repeats. A sustained reading can qualify. The 212 attacks include 176 chromatic and 36 black-key notes. Bands cover the chromatic passes only. Positive delay means a later first stable reading on a paired success.

| Mode | Panel | Trials | Hits | Gained | Lost | Delay >1 hop | Strict | Strict gained | Strict lost |
|---|---|---|---|---|---|---|---|---|---|
| Standard | All 212 | 1908 | 1521 → 1522 | 1 | 0 | 1 | 982 | 1 | 1 |
| Standard | A0–B1 | 270 | 161 → 162 | 1 | 0 | 0 | 76 | 0 | 0 |
| Standard | C2–B5 | 864 | 730 | 0 | 0 | 1 | 387 | 1 | 1 |
| Standard | C6–C8 | 450 | 331 | 0 | 0 | 0 | 270 | 0 | 0 |
| Standard | F7–C8 | 144 | 61 | 0 | 0 | 0 | 32 | 0 | 0 |
| Standard | Black keys | 324 | 299 | 0 | 0 | 0 | 249 | 0 | 0 |
| Standard | Louder C8 | 36 | 34 | 0 | 0 | 0 | 34 | 0 | 0 |
| Standard | Weaker C8 | 27 | 16 | 0 | 0 | 0 | 16 | 0 | 0 |
| Strong | All 212 | 1908 | 1563 | 0 | 0 | 0 | 1080 | 0 | 0 |
| Strong | A0–B1 | 270 | 162 | 0 | 0 | 0 | 67 | 0 | 0 |
| Strong | C2–B5 | 864 | 742 | 0 | 0 | 0 | 448 | 0 | 0 |
| Strong | C6–C8 | 450 | 358 | 0 | 0 | 0 | 311 | 0 | 0 |
| Strong | F7–C8 | 144 | 76 | 0 | 0 | 0 | 46 | 0 | 0 |
| Strong | Black keys | 324 | 301 | 0 | 0 | 0 | 254 | 0 | 0 |
| Strong | Louder C8 | 36 | 34 | 0 | 0 | 0 | 34 | 0 | 0 |
| Strong | Weaker C8 | 27 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Disjoint piano frame windows cover +100 ms through the earlier of +500 ms or the next strike. Off-guide hops include residual notes during a handover.

| Mode | Hops | Near | Off | Blank | Entire hit window blank | Worst start | Best start |
|---|---|---|---|---|---|---|---|
| Standard | 11240 | 5847 → 5861 | 4743 → 4730 | 650 → 649 | 17 | 165 | 175 |
| Strong | 11240 | 6156 → 6157 | 4552 | 532 → 531 | 21 | 166 | 179 |

The [per-start counts](per_start.csv) and [event audit](piano_audit.csv) keep paired changes visible even when totals tie. A delay over one hop exceeds 23.83 ms.

### What changed on piano

All 900 chromatic C6–C8 trials and 126 C8 repeats retained their individual hit decisions, including under the strict rule. No previously stable attack in those panels slowed by more than one hop. Strong still missed the 27 weaker C8 trials. In the separate black-key sequence the A♯7 at 57.81 s stabilized 214.5 ms sooner in Standard with 512 samples of padding.

The [event audit](piano_audit.csv) contains three changes in Standard, all at the 1,024-sample offset on the descent. They explain why the small gain with the original deadline disappears under the strict rule.

- G5 at 30.45 s stabilized in 124.50 ms, down from 243.67 ms. It became a strict hit.
- A♯3 at 34.93 s stabilized in 244.33 ms, up from 196.67 ms. It lost its strict hit. The new track stayed on the prior B3 near 246.9 Hz for two extra hops before reaching 233 Hz. This was the only shared hit delayed by more than one hop.
- F1 at 41.43 s reached three consecutive near readings in 322.33 ms. This gained one legacy hit, but all three readings fell after the 41.66 s start of E1. Neither version registered a strict F1 hit on that alignment.

One further local loss appears in the disjoint frame counts. For Standard at the same offset, E5 at 31.04 s already missed the deadline on v0.0.11. Its six disjoint hops changed from three off and three blank to all blank. The event itself remained a miss with some off-guide output earlier in the interval.

## Chromaharp · recordings 2592 and 2593

Near, off and blank partition the output hops. Suspect counts the subset of off-guide readings within ±50 cents of the listed alternative. Three consecutive suspect hops flag one window at one offset. The primary panel combines the fifth and two fourths.

| Mode | Panel | Hops | Near | Off | Blank | Suspect | Flagged | Longest suspect run |
|---|---|---|---|---|---|---|---|---|
| Standard | Primary | 1908 | 1734 | 14 | 160 | 8 | 0 | 2 |
| Standard | 2592 · 192 / 973 Hz | 869 | 771 | 3 | 95 | 0 | 0 | 0 |
| Standard | 2593 · 236 / 948 Hz | 616 | 540 | 11 | 65 | 8 | 0 | 2 |
| Standard | 2593 · 261.5 / 1,050.7 Hz | 423 | 423 | 0 | 0 | 0 | 0 | 0 |
| Strong | Primary | 1908 | 1625 | 267 | 16 | 263 | 8 | 38 |
| Strong | 2592 · 192 / 973 Hz | 869 | 869 | 0 | 0 | 0 | 0 | 0 |
| Strong | 2593 · 236 / 948 Hz | 616 | 333 | 267 | 16 | 263 | 8 | 38 |
| Strong | 2593 · 261.5 / 1,050.7 Hz | 423 | 423 | 0 | 0 | 0 | 0 | 0 |

- Standard had 0 of 283 hops near 963 Hz in the exploratory 2592 interval, with 0 of 9 starts flagged.
- Standard had 136 of 272 hops near 311 Hz in the exploratory 2593 interval, with 136 blanks and 0 near 366 Hz.
- Strong had 0 of 283 hops near 963 Hz in the exploratory 2592 interval, with 0 of 9 starts flagged.
- Strong had 74 of 272 hops near 311 Hz in the exploratory 2593 interval, with 193 blanks and 0 near 366 Hz.

These extra checks cover mixed decays on 2592 at 108.35–109.10 s and 2593 at 88.31–89.03 s identified during development. They stay separate from the primary panel. The ambiguous 43.15 Hz interval also stays separate because it contains real low-frequency energy.

All 36 chromaharp replays matched the earlier complete driver output byte for byte across 238,728 hops. The Strong failure around 948 Hz remains unresolved. Eight of nine starts contained sustained suspect runs, the longest spanning 38 hops or about 906 ms. In Standard the longest suspect run was two hops.

The smaller tuning rise on 2593 also remains unresolved. During 123.87–124.90 seconds the median of voiced pitch medians across starts was 258.59 Hz in Standard and 258.57 Hz in Strong, while the measured first partial was 261.09 Hz.

## Full streams and residual issues

| Recording | Mode | Identical streams | Changed Hz | Gained voice | Lost voice | Pitch shift >50 cents |
|---|---|---|---|---|---|---|
| 2592 | Standard | 9 | 0 | 0 | 0 | 0 |
| 2592 | Strong | 9 | 0 | 0 | 0 | 0 |
| 2593 | Standard | 9 | 0 | 0 | 0 | 0 |
| 2593 | Strong | 9 | 0 | 0 | 0 | 0 |
| 2594 | Standard | 4 | 3929 | 14 | 8 | 25 |
| 2594 | Strong | 4 | 1476 | 1 | 0 | 0 |

The [full-stream differences](changes.csv) include unlabelled audio. A change alone cannot establish accuracy. The moving passages on 2593 are reported in [motion.csv](motion.csv).

