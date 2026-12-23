# Response on the same input clock

[Report](../README.md) · [Primary](primary-summary.csv) · [Early and late differences](window-deltas.csv) · [Offset summary](offset-summary.csv) · [Reversal panels](../safety/README.md)

## Dev5 comparison

All versions use the historical control and one set of native times. Identical dev5 and dev6 streams are reused only where their archived digests match. For each other movement the original dev5 core must reproduce its stored digest before the trial is accepted. The [individual rows](primary.csv) retain the original mode and direction.

| Recorded turns | Dev5 | Dev6 | Dev7 |
|---|---:|---:|---:|
| Reached the strict band, of 1,440 | 856 | 856 | 856 |
| Arrival median among the same 856, ms | 268.42 | 266.66 | 266.66 |
| Readings over five cents in the first 100 ms, of 5,126 | 1,692 | 1,691 | 1,691 |
| Mean absolute error in the first 100 ms, cents | 5.5283 | 5.5259 | 5.5259 |
| Mean absolute error from 250 to 600 ms, cents | 2.1690 | 2.1552 | 2.1544 |
| Strict departures, of 811 eligible | 107 | 102 | 94 |
| Strict holds, of 1,440 | 237 | 242 | 242 |
| Final three readings inside | 739 | 742 | 742 |

Four arrivals were earlier than dev5, none later. All dev7 arrival times match dev6. The primary arrival statistic only starts 100 ms after the stop. The separate early measures cover the part this misses. In the early rows a single change can affect the threshold count.

## Shifted reversal timing

The [offset test](offsets.csv) uses nine analysis starts and three settings. It retains observations through the surrounding interval. The [summary](offset-summary.csv) uses the first 100 ms on both saxophone directions. The ocarina test samples a matched instant near 650 ms on direct and attenuated microphone routes. These were selected to examine observed regressions.

| Test | Dev5 | Dev6 | Dev7 |
|---|---:|---:|---:|
| Saxophone up then down, over five cents out of 114 readings | 88 | 97 | 88 |
| Saxophone down then up, over five cents out of 114 readings | 96 | 108 | 96 |
| Both directions out of 228 readings | 184 | 205 | 184 |
| Both directions, mean absolute error in cents | 10.815 | 11.458 | 10.486 |
| Ocarina, over one cent out of 54 readings | 44 | 42 | 40 |

The offset guide comes from the local spectral trajectory for the saxophone and a frozen historical control for the ocarina. The broader reversal panel also gives a fixed-guide result. The guide choice changes the absolute error at the same instant. At 80.95 ms after the saxophone stop, dev6 and dev7 errors are 10.61 and 0.74 cents on the fixed guide and 10.21 and 0.35 cents on the offset guide. At 644 ms, both Standard ocarina routes return to about +0.75 cents after a dev6 error near −2 cents.

## Timing of the primary gains

[Alignment](alignment.csv) shifts the muted horn reversal and four bass recorder motions across nine start positions, two directions and three modes. A fresh unturned dev6 reference is measured at every position. Among 270 trials, 242 arrived and 235 had enough follow-up. Departures fell from 82 to 74, strict holds rose from 24 to 25 and terminal agreement remained 149. The improvement in departure counts occurs at the original padding of both recordings. No other padding adds an avoided departure.

There were 27 [changed readings](alignment-frames.csv) on 25 paths. One reversed Standard recorder reading at padding index four moves from 0.083 to 0.964 cents of absolute error against the paired control. The local spectral reference favors the later reading. See [alignment summary](alignment-summary.csv). These targeted resamplings share recordings with the main panel. They are a measure of timing sensitivity and must be excluded from independent sample counts.
