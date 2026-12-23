# Response on the same recordings

[Validation](../README.md) · [Detailed response data](primary.csv) · [Aggregate windows](primary-summary.csv) · [Crossing times](../focus/README.md)

The long panel uses identical source-time controls for dev7, dev8 and dev9. The historical digest of each changed dev7 stream must be recovered. Equal digests reuse the dev8 values. The latest two versions use all 2,772 native streams per build, including controls and generated signals. The table below describes the 1,440 imposed turns on the 96 recorded sources.

| Recorded outcome | Dev7 | Dev8 | Dev9 |
|---|---:|---:|---:|
| Confirmed arrival | 856 | 856 | 856 |
| Median to confirmation in ms | 266.66 | 266.66 | 266.66 |
| Departures on the 811 eligible turns | 94 | 91 | 88 |
| Within tolerance on the final three readings | 742 | 750 | 750 |
| Strict holds | 242 | 244 | 244 |
| More than 5 cents over first 100 ms, out of 5,126 | 1,691 | 1,691 | 1,691 |
| MAE over first 100 ms, cents | 5.52589 | 5.52589 | 5.52589 |
| MAE from 250 to 600 ms, cents | 2.15438 | 2.15098 | 2.15090 |

Each dev9 arrival matches the same dev8 and dev7 trial and time. A zero median change alone could hide a gain and a loss. The [window deltas](window-deltas.csv) identify every change in summed absolute error.

## Low-note start positions

Seven recordings, two directions, nine positions within one hop and three profiles yield [378 paired turns](alignment.csv) with a dip in amplitude. Each path uses a dev8 control with the same notch and alignment. In all, 220 arrive and 210 have sufficient follow-up. The [summary](alignment-summary.csv) shows 47 → 44 departures with no additions or arrival changes. All three reductions come from the same original fixture at padding index 2. On the double-bass descent, three of 27 trials depart in dev8 and none in dev9. The reverse copy stays at six. The other six recordings are unchanged. These cases include the three primary gains and cannot be added to them.

## Further checks

The [14 other chromatic harmonica recordings](other-reeds-summary.csv) exclude the original seed clip. They include the affected second C6 clip. The 378 streams consist of 126 each for dry, up then down and down then up. Only one descending input changes. Its fixed-guide errors over five cents drop by one. On the 252 moving streams that count goes from 5,140 to 5,139 of 8,859 paired readings. No difference appears in the first or return subwindow counts. This is an overlapping sensitivity test.

See [reversal and interference tests](../safety/README.md) and the [expanded transfer tests](../transfer/README.md) for short and rapid turns, vibrato and unfamiliar sources. Absolute pitch error depends on the reference, especially for natural pitch drift. In eight changed readings on the historical short-turn test the average absolute error improves slightly under the fixed control but worsens slightly under the spectral guide.
