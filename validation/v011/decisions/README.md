# Decision trace on the 2592 chromaharp recording

This is a paired replay of the first 127 seconds after 1,792 silent samples, at 48 kHz in Standard MIC mode. All 5,330 published rows in each version matched its original play executable byte for byte. All 5,330 partial records per version also matched an output-only observer linked to its unmodified core archive. The four CSVs retain only a 16-hop neighborhood per version and selected scoring details. No microphone audio is included.

## Transition at 123.900 seconds

At 123.875771 s, one hop before the old transition, v0.0.11 fitted eight lower peaks and predicted a ninth at 1,808.893 Hz. The disputed line was 1,808.339 Hz, a difference of −0.53 cents. The new guard withdrew the forced legato nomination. At the next hop the upper state was absent at HMM input.

At 123.899604 s, sample 5,945,368, v0.0.10 gave the 191.795 Hz candidate a score of 4.116 and the short-window 1,807.997 Hz candidate a score of 3.373. The legato override changed these scores to 0.45 and 4.666. It wrote a suppression entry for the old note with a 64-hop limit. The entry appeared at the next ten sampled hops and cleared before relative hop 11. The initial limit is separate from the observed duration.

| Native result | v0.0.10 | v0.0.11 |
|---|---:|---:|
| HMM winner at the transition, Hz | 1,807.997 | 191.795 |
| Published frequency at the transition, Hz | 1,807.189 | 192.007 |
| Tracked published partials at the transition | 2/4 | 4/4 |
| Published frequency at 124.066437 s, Hz | 972.293 | 191.549 |
| Hops within ±50 cents of 192 Hz, offsets 0 through 13 | 0/14 | 14/14 |
| Missing hops, offsets 0 through 13 | 4/14 | 0/14 |

The old replay first published three readings near 1,808 Hz, then four missing readings, then seven near 972 Hz in the retained post-transition excerpt. The new replay remained near the acoustic guide. Both builds published identical pitch and partial values on the two preceding hops. They differed in the pending legato nomination at offset −1. These observations describe the complete builds and cannot isolate the effect of a single code edit. A fitted partial alone does not identify the played string, and the replay does not reproduce Android display timing.

## Longer recovery window

The independent full-recording CSVs matched all 5,330 prefix rows for each release. Over the next 2.60 seconds including sample 5,945,368, the 110 native frames fell into these disjoint bins. The guide tolerance was ±50 cents.

| Reading | v0.0.10 | v0.0.11 |
|---|---:|---:|
| Near 192 Hz | 0 | 108 |
| Near 973 Hz | 103 | 0 |
| Near 1,808 Hz | 3 | 0 |
| Other tracked | 0 | 0 |
| Missing | 4 | 2 |

This interval begins earlier than the field suite's 124.10–126.40 s window. Its counts concern one replay start only.

See `tests/release11/decisions/README.md` in the Dev archive for reproduction, table definitions and optional 2593 probes. The paired diagnostic records here are limited to 2592. Whole-file performance across clips and offsets is scored separately in the field suite.
