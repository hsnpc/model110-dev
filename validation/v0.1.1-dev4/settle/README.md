# Dev4 MONO settling audit

The historical long panel includes 96 recordings across eight families and 36 generated signals. Each source supplies five movement paths and two no-turn controls in three modes. That yields 1,440 recorded movements, 540 generated movements and 792 controls. A change replicated in all three modes still comes from one source.

The dev3 baseline reproduced the archived manifest for all 2,772 streams. It also reproduced the historical per-movement arrival, hold and departure counts. [Reproduction and definitions](../../../tests/v0.1.1-dev4/settle/README.md) cover the two panels.

## Verification after the cycle handoff revision

The final core (f275dd7b) was captured again after a separate post-vibrato experiment exposed an abrupt return in the earlier candidate (3036192c). All 7,074 stream digests in this audit matched between those two candidates. This number covers 2,772 long streams, 2,688 off-grid streams, 1,398 historical controls and the 216 new bass trials. It excludes field recordings and the separate post-vibrato experiments. Relative to dev3, 14 long streams and 28 bass trials changed. [Three-build comparison](revision.csv)

## Changes after the stop

The historical window covers 100–600 ms after each stop. A **historical hold** requires at least 90% of all scheduled readings in range and all three final readings in range. The strict tolerance is the smaller of ±1 cent and ±25% of the imposed movement. Three consecutive usable hits confirm arrival. Three consecutive paired misses after confirmation count as a departure. Missing output or a missing guide interrupts these runs.

| Recorded comparison | Dev3 | Dev4 |
|---|---:|---:|
| First strict arrivals | 856 | 856 |
| Scorable follow-up | 811 | 811 |
| Strict departures | 119 | 110 |
| Departures over 1 cent | 58 | 58 |
| Departures over 5 cents | 9 | 9 |
| Departures with no final recovery | 56 | 56 |
| Strict final three in range | 739 | 739 |
| Historical strict holds | 237 | 237 |
| Historical ±1 cent holds | 489 | 489 |
| Historical ±5 cent holds | 877 | 877 |

The nine fewer departures are all on one B1 harp recording, `orch_harp_035_mf_284034`, at −1 cent. Slow, quick and paused trajectories each improved across all three modes. The historical strict threshold for this input is ±0.25 cent. The original excursions were small and followed by recovery. The wider departure thresholds and historical hold counts did not change. These gains concern the brief interruption between first arrival and recovery.

For each of the nine trials the number of misses after arrival dropped from five to two, equivalent to about 119 ms and 48 ms. The mean of the nine post-arrival peak errors fell from 0.445 to 0.336 cent against the paired guide. Using the same timestamps as the original dev3 peaks, the mean absolute movement error against the independent same-order estimate fell from 1.105 to 0.746 cent. The mean first arrival remained 251.87 ms. The final uninterrupted run was still confirmed after 458.22 ms on average. Two later misses remain in every affected harp trial.

### Alternative guides and trade-offs

| Guide | Trials with follow-up | Strict departures | In-range readings | Summed absolute error in cents |
|---|---:|---:|---:|---:|
| Frozen paired response | 811 | 119 → 110 | 12,696 → 12,723 | 67,340.20 → 67,331.17 |
| Own unturned response | 811 | 118 → 109 | 12,691 → 12,718 | 67,413.85 → 67,404.82 |
| Source-spectrum estimate | 315 | 153 → 153 | 4,684 → 4,681 | 94,761.39 → 94,751.83 |

The spectral guide gives different coverage and absolute offsets. It shows lower total error in all 14 affected movements. One paused harp frame in each mode moved about 0.21 cent farther from this estimate, costing three individual hits. On the E1 felt upright, six of eight changed readings moved farther from the paired control, by at most 0.157 cent each. All eight moved closer to the source-spectrum estimate. Neither guide supports a claim of exact physical pitch for these recordings.

Only 38 pitch outputs on 14 streams changed. All other fields in the long probe matched, as did every generated and no-turn stream. The 540 generated movements retained 531 arrivals, 341 historical strict holds and one departure. At the 15 ends of contiguous changed output, the largest raw backward movement within four subsequent hops rose from 0.079 to 0.307 cent. All 15 had measurable follow-up. None crossed 1 cent. A small return step remains when the extra bass evidence ends.

[All groups](summary.csv) · [Every trial](cases.csv) · [Metric changes](deltas.csv) · [Changed readings](frames.csv) · [End-of-run follow-up](handoffs.csv) · [Stream identity](streams.csv)

## Evidence behind the 119 departures

The dev3 failures span 32 recordings and 58 recording/path pairs. A temporary observer reproduced the public outputs of all 119 trials and their 76 distinct controls by digest. None of those streams used a refinement, post-dip or motion-output override. The ordinary filtered pitch matched the output at the worst subsequent paired error in 114 trials and throughout the comparable post-arrival region in 111. Extending the earlier turn correction could therefore miss most of these failures. [Observer results](observer.csv)

The paired control can itself drift with the recording. To check relative movement, an independent offline estimator compared the same partial orders at arrival and at the later peak error. Of 119 trials, 28 lacked enough agreeing partials. In 26 the dev3 movement was within 1 cent of the independent estimate, 47 differed by more than 1 and at most 5 cents, and 18 differed by more than 5 cents. Those 18 came from six recordings. These comparisons use two fixed timestamps and address motion. They do not establish the absolute pitch of the instrument. [Positions and estimates](peaks.csv) · [Individual orders](orders.csv)

The original G1 harp issue remains. In the Standard slow descent on `orch_harp_031_mp_f9fa1a`, the output moved −8.71 cents while the same-order estimate moved +0.11 cent and the frozen control moved −1.80 cents. A printed note name refers to the source catalog. Playback was deliberately detuned.

## New bass stress panel

The frozen build was also tested on 216 synthetic trials with very weak fundamentals. Eighteen independent configurations covered 34.84–106.47 Hz, A4 from 390.68 to 483.68 Hz, and signed adjustments from 0.25 to 20 cents. Test cases included a split second harmonic, a common amplitude notch near the stop, and stationary beating. Each configuration ran in all three modes. The known reference is the imposed pitch curve.

Here a **continuous hold** requires every scheduled reading to be voiced and in range. Both the 500 ms and the 1,000 ms checks start 100 ms after the stop. Each duration has the same pass count in this panel.

| Check | Dev3 | Dev4 |
|---|---:|---:|
| Tracked readings in scoring interval | 12,756 | 12,756 |
| Readings more than 5 cents off | 320 | 320 |
| Error jumps over 5 cents | 25 | 25 |
| Continuous ±1 cent holds, 500 ms and 1,000 ms | 170 | 170 |
| Continuous ±5 cent holds, 500 ms and 1,000 ms | 201 | 201 |
| Summed absolute error in cents | 7,638.40 | 7,632.91 |

All 54 stationary beating streams and 54 unsplit turning streams were identical. On 28 streams containing both a real adjustment and split second harmonic, 91 changed readings moved closer to the commanded curve and five moved farther away by at most 0.024 cent. Three trials reached ±1 cent 23.81 ms earlier. These are the same dip case in three modes. None reached it later. All 37 probe fields other than MONO Hz and cents matched. The combined dip still presents a challenge, with only 20 of 54 trials holding within 1 cent continuously. [All comparisons](bass.csv) · [Changed callbacks](bass-frames.csv)
