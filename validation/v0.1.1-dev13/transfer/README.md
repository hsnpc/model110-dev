# Direction and continued tuning in 0.1.1-dev13

[Test design and replay](../../../tests/v0.1.1-dev13/transfer/README.md) · [Receipt by panel and version](receipts.csv) · [Frozen baseline](baseline-receipts.csv)

The comparison spans 6,768 replays per engine across five panels. The original 1,440 shifts used for pairing the reflected panel are counted separately in the main stop study. The 48 added recordings use distinct source hashes outside the 384 recordings in the primary, relative, direction, long-pause, series and shelf rosters combined. They include six per instrument family. The new inputs ran on dev11 and dev12 before the candidate test. We authenticated and rescored earlier native captures for the historical panels and ran dev13 on every schedule.

## Continued adjustments

[Historical direction](series/common-summary.csv) · [Per-arm outcomes](series/summary.csv) · [Nearby steps](series/neighbors.csv) · [Additional recordings](unseen/common-summary.csv)

The paired response is half the separation between rising and falling outputs at the same source position. The response MAE compares it with the programmed displacement. The sign classes apply only when this displacement is at least 0.1 cent. Opposite movement exceeds 0.1 cent in the wrong direction. Weak response is within ±0.1 cent. The separate step counts use the raw tracked signal and include the pitch movement of the recording.

| Panel | Build | Paired readings | MAE at 100–240 ms (cents) | Opposite | Weak | Correct | Steps against >1 cent | Steps against >5 cents | Halfway in 240 ms | Median (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Historical | dev11 | 2566 | 3.375790 | 145 | 542 | 1879 | 410 | 68 | 513 / 1152 | 168.54 |
| Historical | dev12 | 2566 | 3.375400 | 145 | 542 | 1879 | 412 | 68 | 513 / 1152 | 168.54 |
| Historical | dev13 | 2566 | 3.375677 | 145 | 542 | 1879 | 410 | 68 | 513 / 1152 | 168.54 |
| Additional | dev11 | 1213 | 1.678237 | 49 | 392 | 772 | 205 | 27 | 218 / 576 | 166.85 |
| Additional | dev12 | 1213 | 1.678237 | 49 | 392 | 772 | 205 | 27 | 218 / 576 | 166.85 |
| Additional | dev13 | 1213 | 1.678237 | 49 | 392 | 772 | 205 | 27 | 218 / 576 | 166.85 |

The 1,728 historical replays changed on 17 streams versus dev12. The largest differences in the paired MAE came from two harmonicas. The diatonic harmonica improved slightly on the paired metric at about 229 ms while the single-arm error increased. A separate chromatic harmonica returned to dev11 at 208 ms. In Pro Strong and Basic, the latter's two same-target rises changed from approximately +0.121 and +1.025 cents to +0.830 and +0.316 cents. Both samples moved opposite the downward turn. The two-hop change stayed near +1.146 cents even though the peak dropped below the 1-cent threshold.

In another chromatic harmonica sequence the two signs and the neutral control all rose about 0.248 cent during a level minimum. This common component contributes little to paired error. The [editing details](series/changes.csv.gz) use dev11 as the reference. The neighbors table combines all changed times versus dev11, so it also exposes the callback that returned to dev11.

## Reversing every original shift

[Mirror stop outcomes](mirror/summary.csv) · [Detailed outcomes](mirror/trials.csv.gz) · [Matched trajectories](mirror/cross-summary.csv)

| Build | Arrived | Eligible | Departed | Above 1 cent | Unresolved | Terminal | Strict holds | Holds at 1 cent |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dev11 | 854 | 818 | 178 | 90 | 70 | 685 | 212 | 507 |
| dev12 | 854 | 818 | 178 | 90 | 70 | 685 | 203 | 507 |
| dev13 | 854 | 818 | 178 | 90 | 70 | 685 | 212 | 507 |

The mirrored panel uses the opposite displacement on 96 original recordings and keeps the same controls. There are 1,440 shifts and 576 unshifted control streams per version. The unchanged tolerance depends on the programmed amount. A trial with an excursion of three consecutive readings above 1 cent and no final strict triple counts as unresolved. The number still outside 1 cent on the last callback is a separate metric.

## Direction in the original 78 and 19 cases

The groups are fixed to dev12 and overlap. Each original trial is paired with the opposite shift and a neutral branch using the same source time. The turn window measures movement after the beginning of the final segment at 100–240 ms, relative to the last reading before that segment. The settled and tail windows measure total displacement 100–600 and 450–600 ms after motion stops. Mean absolute bias compares the mean residual of both shifts with the no-turn trace. A natural oscillation sampled differently by the tracker can contribute to bias.

| Group size | Window | Build | Paired | Opposite | Weak | Correct | Response MAE (cents) | With control | Mean absolute bias (cents) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 19 | turn | dev12 | 111 | 33 | 5 | 73 | 7.14062 | 111 | 1.36020 |
| 19 | turn | dev13 | 111 | 33 | 5 | 73 | 7.14062 | 111 | 1.36020 |
| 19 | settled | dev12 | 399 | 55 | 1 | 343 | 3.52767 | 399 | 3.68075 |
| 19 | settled | dev13 | 399 | 55 | 1 | 343 | 3.52482 | 399 | 3.67480 |
| 19 | tail | dev12 | 127 | 0 | 0 | 127 | 1.86451 | 127 | 3.01389 |
| 19 | tail | dev13 | 127 | 0 | 0 | 127 | 1.86138 | 127 | 3.01076 |
| 78 | turn | dev12 | 444 | 82 | 96 | 266 | 2.43821 | 444 | 0.51173 |
| 78 | turn | dev13 | 444 | 82 | 96 | 266 | 2.43821 | 444 | 0.51173 |
| 78 | settled | dev12 | 1636 | 123 | 38 | 1475 | 1.12808 | 1636 | 1.19179 |
| 78 | settled | dev13 | 1636 | 123 | 38 | 1475 | 1.12667 | 1636 | 1.18890 |
| 78 | tail | dev12 | 501 | 12 | 16 | 473 | 0.66080 | 501 | 0.97231 |
| 78 | tail | dev13 | 501 | 12 | 16 | 473 | 0.66000 | 501 | 0.97152 |
| 1440 | turn | dev12 | 6950 | 887 | 1580 | 4483 | 5.48550 | 6910 | 0.73938 |
| 1440 | turn | dev13 | 6950 | 887 | 1575 | 4488 | 5.48538 | 6910 | 0.73952 |
| 1440 | settled | dev12 | 25768 | 1827 | 1324 | 22617 | 2.16416 | 25313 | 1.21687 |
| 1440 | settled | dev13 | 25768 | 1827 | 1323 | 22618 | 2.16389 | 25313 | 1.21650 |
| 1440 | tail | dev12 | 7733 | 404 | 338 | 6991 | 1.42117 | 7547 | 1.20821 |
| 1440 | tail | dev13 | 7733 | 404 | 338 | 6991 | 1.42108 | 7547 | 1.20819 |

The nine recovered strict holds came from the slow, quick and paused −1 cent shifts in all three modes on a single muted horn. General reversal behavior requires other evidence. In dev12, the 19 unresolved trials had 33 clear wrong-direction readings during the turn window. The alto recorder reversal accounted for 15, the harpsichord reversal for 12 and a vibrato violin pause for six. In the tail window, all 127 paired readings already had the correct polarity. Yet the mean response error was 1.865 cents, and the mean absolute bias was 3.014 cents. Polarity alone cannot certify that a note has settled.

Comparing dev13 with dev12, 26 matched post-stop readings improved by more than 0.1 cent and six worsened by more than 0.1 cent across all 1,440 original movements. Among the original 19 persistent cases the same split was two and two. In the turn window across all 1,440, weak responses fell by five and clear responses in the correct direction rose by five. During the first 100 ms, wrong responses rose by one, from 819 to 820, among 4,667 eligible readings. The original 19 retain the same counts in all three direction classes. This is a small change in response size, with no clear improvement in early direction accuracy.

## Additional controls

[Harp and accordion](boundary/common-summary.csv) · [Response at each setting](boundary/summary.csv) · [Recorded level changes](timbre/summary.csv)

All 1,296 accordion and harp captures match dev12. Their 100–240 ms response MAEs are 2.9641 and 5.7469 cents on 918 and 648 shared readings respectively across dev10 through dev13. On the 660 harp readings available to dev11–13, the MAE is 5.8338 cents in each version. These support differences are inherited from dev10.

The shelf panel changed on 11 readings in five of 864 replays. Three Hang streams, including the neutral control, all shifted by approximately −0.098 to −0.164 cent around the level transition. The shelf-only 100–240 ms mean absolute displacement increased slightly from 0.522808 to 0.523063 cent over 650 common readings. The count above 1 cent stayed at 49, with nine above 5 cents. The original and colored response difference rose from 0.737974 to 0.737975 cent. Two flat trumpet streams also shifted by about −0.37 cent around 409 ms.

The 864 additional multi-turn replays match both earlier versions across 56,970 callbacks. These data do not support a general improvement in sign accuracy. They also show no loss on the new multi-turn recordings. Changes to published pitch on other schedules leave the measured note selections and recorded harmonic fields intact.
