# Additional regression controls

[Validation](../README.md) · [Runner](../../../tests/v0.1.1-dev7/controls/run.sh)

These comparisons use matched input material from both portable engines. They complement the [larger beat and motion panels](../safety/README.md). Reused modes, time intervals and source recordings make the sample counts dependent.

| Control | Trials | Finding versus dev6 |
|---|---:|---|
| [Fading bass](bass.csv) | 216 | No changed readings |
| [Stationary companion tones](swells.csv) | 144 | No changed readings, including the [extended interval](swells-extended.csv) |
| [Unequal-line mixtures](mixtures.csv) | 60 | No changed readings over 8,100 scheduled callbacks |
| [Fixed pairs in the 432-path sweep](sweep-pairs.csv) | 108 | No changed readings on the pairs, including the troughs |
| [Synthetic motions](control-audit.csv) | 546 | All 73,710 frame rows, 546 trial rows and 2,184 ring rows agree |
| [Pitch trajectories](control-audit.csv) | 360 | All 37,080 hop rows and 360 trial rows agree |

The [audit](control-audit.csv) hashes decoded CSV content so a different gzip header does not count as a difference. The [change list](control-deltas.csv) retains its header even when empty. The static pair comparison explicitly checks unchanged non-frequency fields. It includes both early and late intervals.

## Private captures

Three verified soundtracks (2594, 2607 and 2608) were replayed under Standard, Pro Strong and Basic at nine input offsets each. The [81 complete output digests](field.csv) match dev6 over 405,906 callbacks. The 51 historical [field checks](field-protections.csv) passed. Their older comparison labels come from the historical scorer. The current direct comparison uses the dev6 and dev7 hashes. Equal output cannot establish how many original sounds were detected correctly. Microphone placement, gain control and the capture path are already baked into the recordings.

The clips are excluded from the ZIP files. The replay only publishes hashes and numerical results.
