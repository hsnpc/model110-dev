# Ocarina and chromatic harmonica

[Explorer](../index.html) · [Ocarina starts](../bank/ocarina-summary.csv) · [Harmonica clocks](reeds-summary.csv) · [Perturbation tests](../safety/README.md)

## Ocarina C♯5

Each of the 27 alignments is tested at 44.1 and 48 kHz with and without the host microphone gain stage, in Standard, Pro Strong and Basic. The [input list](../bank/ocarina-streams.csv) uses the legacy label strong for Basic. In the 540–760 ms window a three-reading group must be continuously tracked on one target. A jump is the distance of the middle pitch beyond the interval between its two neighbors. A monotonic turn has zero such excursion. A count of one-cent excursions is different from a count of readings that miss an acoustic guide by one cent.

| Three-reading measurement | Dev6 | Dev8 | Dev9 |
|---|---:|---:|---:|
| Excursions over 1 cent at 48 kHz, 1,494 groups | 10 | 30 | 10 |
| Excursions over 1 cent at 44.1 kHz, 1,494 groups | 14 | 24 | 16 |
| Combined | 24 | 54 | 26 |
| Peak excursion in cents | 1.394 | 2.282 | 1.394 |
| Excursions over 3 cents | 0 | 0 | 0 |
| First five affected starts, 45 groups | 0 | 7 | 0 |

All [seven original excursions](../bank/ocarina-flagged.csv) are below one cent. On the five original starts, readings nearest 650 ms go from three over one cent to zero. Their MAE to the separate guide falls from 1.106 to 0.269 cents. Across all 324 starts that MAE falls from 2.012 to 1.961 cents. The sample rate difference remains measurable. Repeating one clip 324 times cannot establish the response of every ocarina.

## Chromatic harmonica C6

The [729 measurements](reeds.csv) cover three clips, 27 offsets, three profiles and three builds. The common dry guide is dev7. The input falls by 20 cents from 250 to 440 ms, pauses until 580 ms, then rises to +12 cents by 800 ms. First latency is measured from the programmed halfway point at 345 ms to the first downward crossing of −10 cents. A missing first crossing or one at or after 580 ms counts as late. Return latency starts at the programmed halfway point of 690 ms and uses the subsequent upward crossing of −4 cents. Both timestamps use native callbacks, with no interpolation between callbacks.

| Recording | Measure | Dev7 | Dev8 | Dev9 |
|---|---|---:|---:|---:|
| 198e6c53 | Late first out of 81 | 0 | 10 | 0 |
| 198e6c53 | First p50 in ms | 217.61 | 220.26 | 217.61 |
| 198e6c53 | First p90 in ms | 228.20 | 237.90 | 228.20 |
| 198e6c53 | Return p50 in ms | 59.57 | 59.57 | 59.57 |
| 1d8652cf | First p50 in ms | 172.64 | 172.64 | 172.64 |
| 705f8bf4 | First p50 in ms | 145.29 | 145.29 | 145.29 |

Both other clips retain zero late trials. The ten corrected starts cross one callback earlier. On the affected clip the total over-five-cent count falls from 1,508 to 1,498 of 2,892 against the paired control, and from 1,528 to 1,521 of 2,760 supported readings against the spectral guide. Between 580 and 800 ms the paired-guide mean absolute error rises slightly from 5.8831 to 5.8848 cents with the same 606 over-five-cent readings out of 750. [Changed readings](reed-edits.csv) and [complete affected windows](reed-traces.csv) expose the small following differences. The focused tests do not demonstrate universal improvements at fast direction changes.
