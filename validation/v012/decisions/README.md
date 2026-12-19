# Which change helped?

[Experiment definitions](../../../tests/release12/decisions/README.md) · [All counts and stdout digests](comparison.csv) · [Standard decisions](standard.csv) · [Strong decisions](strong.csv)

These experiments run from the beginning of the kalimba recording without leading silence. Each cell lists Standard / Strong. Counts use identical labels and input samples. The observed final builds reproduce every byte of normal driver output. Use the [nine-start review](../kalimba/REVIEW.md) for the main comparison.

| Components | Hits of 146 | Rapid changes before next strike of 49 | Four F4 → G4 changes | High alternatives in 3 windows | Voiced below 240 Hz in full file |
|---|---:|---:|---:|---:|---:|
| v0.0.11 | 117 / 118 | 22 / 22 | 0 / 0 | 38 / 34 | 45 / 2 |
| Admit candidate only | 127 / 125 | 31 / 25 | 0 / 0 | 24 / 34 | 33 / 2 |
| Add handoff | 140 / 143 | 43 / 44 | 4 / 4 | 8 / 0 | 9 / 0 |
| Add low-pitch protection | 140 / 143 | 43 / 44 | 4 / 4 | 8 / 0 | 0 / 0 |
| Octave change alone | 117 / 119 | 21 / 21 | 0 / 0 | 38 / 34 | 48 / 2 |
| Full v0.0.12 | 141 / 144 | 43 / 44 | 4 / 4 | 8 / 0 | 0 / 0 |

A new candidate alone recovered some notes. Only the combination with a verified change of track recovered these four G4 attacks. The low-pitch step removed nine Standard low readings without losing a legacy hit here. The direct rejection of adjacent upper orders did not fire at this alignment. The count reflects the additional competition from the measured line. The octave-only build gained C6 in both modes but lost a fast strict match in each. The full build retained the handoff results and added C6. Changes interact through note history. The table does not estimate independent effects across instruments.

## Selected decisions

- At 23.447 s, the live octave flag reached the tracker at 23.517 s with the prior pitch still near 522 Hz. Both profiles reached a stable C6 in 118.0 ms.
- At 58.076 s, a 261 Hz rise with a high component near 1,661 Hz was nominated at 58.147 s. Both modes confirmed C4 in 118.833 ms, down from 476.333 ms. Standard subsequently reported eight high readings before returning. First acquisition alone understates that problem.
- At 70.401 s, a peak near 389 Hz with a high component near 2,510 Hz was nominated at 70.469 s. Both modes confirmed G4 at 115.667 ms. Both previously missed it.
- At 82.591 s, Standard kept E4 and missed F4. Strong temporarily selected a 300 Hz line and then reached F4 in 342.833 ms. At 86.897 s both modes succeeded in 112.333 ms on this alignment. Other starts frequently failed the same change. Inspect both events in the [viewer](../index.html).

The two full traces contain 72 and 71 rise events, 429 and 421 checks of the resulting evidence, and 75 and 74 nominations, respectively. Nomination can repeat as long as current measurements support it.
