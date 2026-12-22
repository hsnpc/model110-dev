# MONO movement, handoff and native field evidence

The change shortened response on a small subset of imposed turns. Long recorded holds rose by four trials, all on two development saxophone recordings. The reserved long subset had the same hold count. The off-grid panel gained two arrivals on the reserved subset, both followed by a later departure under the strict test. These results leave substantial room for improvement.

## Dev1 and dev2

The table keeps the historical paired guides. Arrival is the third consecutive reading inside the strict tolerance. The timing columns describe cases with a measured event. Timing improvements among shared arrivals are listed separately from changes in event count.

| Movement panel | Attempts | Arrivals | Faster / slower among shared arrivals | Median arrival in ms | Strict holds | Holds within 1 cent | Holds within 5 cents |
|---|---:|---:|---:|---:|---:|---:|---:|
| Recorded long | 1,440 | 856 → 856 | 6 / 0 | 269.74 → 268.42 | 231 → 235 | 483 → 487 | 874 → 877 |
| Generated long | 540 | 531 → 531 | 4 / 0 | 185.15 → 185.15 | 340 → 341 | 434 → 435 | 514 → 514 |
| Recorded off-grid regular | 1,536 | 797 → 799 | 9 / 0 | 233.92 → 232.69 | 198 → 198 | 298 → 298 | 608 → 609 |
| Recorded off-grid late | 384 | 92 → 92 | 1 / 0 | 113.91 → 111.89 | 38 → 38 | 70 → 70 | 103 → 103 |

No previously successful hold failed under any of the three thresholds in these panels. No prior three-reading arrival disappeared. The majority of measurements were identical. The strict threshold is one quarter of the displacement with a one-cent maximum. A half-cent turn requires one eighth of a cent. The late window is much shorter than the regular window. Missing, out-of-band and unsupported attempts remain in the denominators.

### Where the changes occurred

- On the 720 long development trials the strict score moved from 147 to 151. Three gains were the same fast tenor saxophone turn in three profiles and the fourth a soprano saxophone reversal in Standard. The 720 reserved trials remained at 84 strict holds. Using the recorded dev1 control instead of the historical guide yields 226 to 230 strict holds and 876 to 879 within five cents over all 1,440 trials. Measuring each build against its own control gives exactly the same paired results as the frozen dev1 guide.
- In the recorded long window there were 3,666 paired readings over five cents, down from 3,675. Trials with three consecutive such errors fell from 303 to 300. Absolute jumps in reference-relative pitch over five cents fell from 376 to 372 in this window. No target, detection state or strobe column changed on the affected raw streams. The 11,088 long phase rows including controls matched across all orders.
- The strict long arrival count and the count ending with three correct readings stayed at 856 and 739. Median confirmation of an uninterrupted final run stayed at 309.60 ms. A total of 498 trials arrived late or recovered from an interruption, 115 arrived then finished outside the strict band, and 257 lacked sufficient reference coverage. First arrival and stable settling are distinct outcomes.
- On the reserved Iowa E3 piano recording, a fast 20-cent downward turn reached the one-cent band in 172 ms instead of 410 ms in both Strong profiles. Correct occupancy went from 10 to 15 of 21 readings. Both earlier arrivals were followed by a short departure, with peak paired error near 2.45 cents during that excursion. These cases raised later strict departures from 119 to 121. Neither lost its five-cent hold. The independent spectral guide gives worse summed error for this recording even though its paired guide improved. Across all 1,440 recorded movements, the independent count within five cents increased from 15,188 to 15,195 observations.
- The regular off-grid reserved split gained arrivals on a 75-cent Renaissance organ movement and a 20-cent bass recorder reversal. Both subsequently departed from the strict band, increasing this count from 172 to 174 across the panel. No corresponding losses appeared among the previous arrivals. A separate soprano recorder reversal gained a five-cent hold. The 90th percentile of regular arrival time moved from 406.55 to 404.96 ms. All 768 unchanged off-grid control streams reproduced. The two off-grid scoring methods agreed exactly.
- The long generated test gained a strict hold on a slow 20-cent shift. It also added one forward step exceeding five cents in the scoring window on this case. The new value was within 0.01 cent of the programmed target. Across the full post-stop interval generated jumps fell from 152 to 150. No additional backward step or two-step snapback over five cents was recorded.

### Handoffs and limitations

The two movement panels with complete baseline replays of changed streams had 29 correction runs in 29 streams. Of 147 altered observations, 143 had a matching dev1 control or oscillator reference. Of these 142 moved closer and one moved farther on a slow organ shift. Errors over five cents on those same observations went from 80 to 7. This comparison deliberately selects affected observations and cannot estimate accuracy on other recordings.

Of the 29 runs, 26 had four usable updates after the correction ended. No return toward the earlier output exceeded five cents. A quiet flute moved back 1.49 cents over two updates while its paired error also rose. On the other three runs, an organ, bass recorder and clarinet, the recording ended during the correction. They provide no evidence about a later handoff. See [handoffs.csv](handoffs.csv) for these censored observations. The reserved recorder examples were inspected during development and informed the final revision. Treat the reserved analysis as a regression check. Confirmation of generalization needs new recordings.

### Companion controls

- The 546 synthetic cases changed only on four G7 upward movements. Both clear profiles reached the settling test in 107 ms instead of 179 ms. Both decaying profiles reached it in 107 ms instead of 274 ms. No stationary case changed.
- All 60 stationary beat holdouts and all 432 independent sweep streams matched exactly. The 360 shaped traces changed only on two non-vibrato movements across three profiles, affecting nine pitch readings. All nine were closer to the programmed center. The 180 vibrato traces were identical. Shaped movement crossing counts, pause compliance, availability, late errors and adjacent jump counts were unchanged.
- The three native field performances reproduced all 81 streams, covering 405,906 hops across modes and start positions. All 51 protections passed. The historical chromaharp endpoint score stayed at 190 of 351 repeats of 13 supported turns. This panel cannot demonstrate faster response on the original hand tuning. The different start and stop placements and local plateau tests address label sensitivity on the same recordings.

## Evidence and reproduction

See [the runner](../../../tests/v0.1.1-dev2/motion/README.md), [aggregate comparisons](overview.csv), [all paired groups](paired.csv), [changes by trial](changes.csv), [stream identities](identity.csv), [complete changed-stream list](changed-streams.csv), [endpoint checks](settlement-summary.csv), [raw field comparison](field-streams.csv) and [field protections](guards.csv). Timing distributions use available events. Increased and decreased columns count matched values. Use added and dropped columns to see changes in event availability.

P10 ran all 6,939 streams. The final implementation only narrows the initial condition and changes the continuation of an existing correction. The [source check](../../../tests/v0.1.1-dev2/verify_scope.py) passed. A replay with the final archive covered all 42 streams that differed between P10 and dev1 from the beginning, including three generated reversal trials where it now leaves the initial reading alone. The other 6,897 traces were identical to dev1 and could not have entered correction. The final stream comparison found 39 differences. See [the exact per-panel accounting](provenance.csv) and the corresponding follow-up manifests for [long](long-follow.csv), [off-grid](travel-follow.csv), [synthetic](synthetic-follow.csv) and [shaped](shapes-follow.csv) captures. The complete final-build reproduction path does not require earlier pilot captures.

This host replay observes native pitch, target and available strobe outputs. It cannot characterize Android display latency, the live microphone, or unrecorded instruments. Variants from one instrument and repeated modes and alignments are correlated.
