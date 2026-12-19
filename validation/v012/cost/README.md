# CPU and storage observations

[Method](../../../tests/release12/cost/README.md) · [First pass](summary.csv) · [Reversed order](reversed/summary.csv)

Each row compares 4,058 full analysis calls at 48 kHz for each version. Measurements include the whole native push using pre-gained kalimba audio. The hop interval is 23.833 ms. Each cell compares v0.0.11 → v0.0.12.

| Run and profile | Thread mean, ms | Thread P95, ms | Thread P99, ms | Thread over interval | Wall over interval |
|---|---:|---:|---:|---:|---:|
| First, Standard | 2.600 → 2.612 | 4.583 → 4.744 | 7.317 → 7.497 | 10 → 5 | 11 → 7 |
| First, Strong | 2.132 → 2.220 | 3.586 → 3.785 | 5.685 → 5.466 | 1 → 0 | 1 → 0 |
| Reverse, Standard | 2.345 → 2.410 | 4.181 → 4.127 | 5.393 → 5.299 | 1 → 1 | 1 → 1 |
| Reverse, Strong | 2.070 → 2.183 | 3.410 → 3.499 | 4.587 → 5.324 | 0 → 6 | 0 → 8 |

The host MONO object grew by 552 bytes, from 254,000 to 254,552. The new history uses fixed storage. The number of ordinary C++ allocation calls in the complete push increased from 72,496 to 74,837 in Standard and from 74,498 to 79,247 in Strong. These counts repeated in both orders. They measure all branches that executed along different pitch histories. Existing periodicity and peak processing use dynamic containers. The probe does not attribute individual allocation sites.

Mean thread cost increased in all four comparisons. Timing varied across runs and some calls exceeded the audio interval, including a cluster in the reverse Strong run. The CPU clock isolates scheduling waits but still reflects host load and cache effects. Two runs on one Linux machine cannot establish a device latency or power budget. A useful next measurement is the distribution of actual Oboe callback times, allocations by call site and underruns on a handset.
