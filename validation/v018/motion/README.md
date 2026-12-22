# MONO tuning response and settling

[Reproduction and scoring](../../../tests/release18/motion/README.md) · [Baseline](v017/summary.csv) · [Legacy controls](v017/legacy-total.csv) · [Boundary tests](v017/boundary.csv)

## Frozen v017 comparison

The expanded host suite adds 2,772 long trials and 360 boundary trials. A separate replay verified 1,080 archived AM inputs and outputs by SHA-256. All 4,212 streams use the same build of the shipping v017 engine. The eight families each supply 12 original recordings for the long panel. The development and reserved subsets each contain 48 independent upstream files. Their movement combinations are new. All files in the bank have previously been screened for note detection.

The long test uses 21 observations from 100 to 600 ms after motion ends. The strict held score requires three consecutive matches, at least 90% of all endpoint observations matched, and the last three correct. The tolerance is the smaller of 1 cent and a quarter of the imposed offset. A half-cent change thus requires agreement within 0.125 cent. The fixed ±1 and ±5 cent scores help separate ultra-fine measurement limits from substantial settling delays. Repeated modes, directions and timing conditions on one recording share the same source.

| Primary panel | Movements | Sufficient control | Three hits | Strict held | Held ±1c | Held ±5c |
|---|---:|---:|---:|---:|---:|---:|
| Development | 720 | 622 | 462 | 142 | 275 | 445 |
| Reserved | 720 | 561 | 392 | 80 | 201 | 423 |
| Recorded total | 1,440 | 1,183 | 854 | 222 | 476 | 868 |
| Generated | 540 | 540 | 531 | 320 | 414 | 503 |

Across the recorded movements, 121 attempts had three consecutive paired misses after an earlier three-hit arrival. A miss can come from lag, overshoot or source drift. The signed per-trial snapshots in [trials.csv](v017/trials.csv) give 4.669, 2.570 and 1.744 cents of mean absolute paired error at 100, 300 and 600 ms across 1,214, 1,216 and 1,186 usable pairs. There are 2,975 blanks and 944 off-guide estimates among 30,240 endpoint positions. The independently estimated spectral path contributes 20,681 paired positions. A biased or drifting reference can change relative and absolute scores in different directions.

The [instrumented development replay](v017/diagnostic.csv.gz) isolates late output after earlier stages agreed on a continued voice. For example, on the reversed piano turn meta_073_1, about 303 ms after the change stopped, the measured output was roughly 18.4 cents high relative to the frozen control and 17.5 cents high relative to the waveform estimate. The candidate, period estimate and first carrier were each within half a cent of the frozen goal. The third carrier was about 7.1 cents high. A fixed tuning offset between carrier orders can coexist with valid common motion.

At a chromatic edge, the physical signal stayed fixed while the live reference changed. All 72 such trials ended with three consecutive correct estimates within a cent. However, 41 intermediate observations exceeded five cents during the post-change window. The no-update group had no such observations. Grid assignment, absolute pitch and late accuracy are distinct outcomes.

The historical AM panel reran all 576 original moving attempts and 72 additional attempts. Original midpoint and three-hit rates were 255/576 and 106/576. The disjoint panel had 21/72 and 12/72. In the older common-control comparison, 18 of 176 eligible trials matched through all final three observations. There were 122 reverse steps above five cents across 9,524 usable adjacent pairs. The fixed-AM controls had 248 blanks at 1,224 low points and 85 errors above five cents among 902 usable pairs. The separate 24-source control panel had 109 blanks at 612 low points and two such errors among 464 usable pairs.

## Published v018 results

[Per-trial comparison](v018/changes.csv) · [Profile, instrument and source summaries](v018/outcomes.csv) · [Exact timing masks](v018/aligned.csv) · [Changed observations](v018/trace-changes.csv.gz)

Both builds processed the same 4,212 streams. The recorded comparison uses a frozen v017 reference for the strict endpoint decision. The denominator includes 257 movements where the reference itself lacks sufficient coverage. All 540 calibrated movements have full reference coverage. The first three rows below overlap. The generated panel is separate.

| Moving trials | Attempts | Three hits | Strict held | Held ±1c | Held ±5c |
|---|---:|---:|---:|---:|---:|
| Development | 720 | 462 → 464 | 142 → 147 | 275 → 280 | 445 → 451 |
| Reserved | 720 | 392 → 392 | 80 → 84 | 201 → 203 | 423 → 423 |
| Recorded total | 1,440 | 854 → 856 | 222 → 231 | 476 → 483 | 868 → 874 |
| Generated | 540 | 531 → 531 | 320 → 340 | 414 → 434 | 503 → 514 |

**Ten gains and one loss on the recorded panel.** The largest gains came on piano and on returning from a reversal. Strict holds rose from 19 to 24 of the 288 reversal attempts. Held counts in the three modes rose from 74 to 75 in Pro Standard and from 74 to 78 in each Strong setting, out of 480 per setting. No prior ±1c or ±5c hold was lost. First hits and strict holds measure different properties. Most of the improvement is earlier sustained agreement on turns which already reached the target briefly.

| Family, 180 attempts each | Strict held | Held ±1c | Held ±5c |
|---|---:|---:|---:|
| Bowed | 22 → 22 | 56 → 56 | 76 → 76 |
| Brass | 7 → 6 | 28 → 28 | 78 → 78 |
| Free reed | 51 → 53 | 93 → 95 | 139 → 139 |
| Organ | 39 → 39 | 63 → 63 | 126 → 126 |
| Piano | 20 → 23 | 60 → 60 | 129 → 129 |
| Pitched percussion | 17 → 19 | 47 → 49 | 76 → 76 |
| Plucked | 21 → 22 | 60 → 61 | 111 → 111 |
| Woodwind | 45 → 47 | 69 → 71 | 133 → 139 |

Only five of 96 source files gained a strict hold and one lost a hold. The [source bootstrap](v018/cluster.csv) gave a descriptive 95% interval of +1 to +19 across all recordings and −2 to +12 on the 48 reserved files. Removing the best source left a net gain of six overall and one on the reserved panel. Two reserved files account for all five reserved gains, a piano at −3 cents and a diatonic harmonica at +20 cents. A larger independent sample is needed before extrapolating. On calibrated tones, six of 36 cases gained strict holds. Removing the largest contributor left 14 more successes. Fifteen of the 20 new calibrated holds were at 20 cents, three at 10 cents and two at 5 cents. Counts at 0.5, 1 and 3 cents did not change.

### Where the comparison is sensitive

The one lost recorded hold was a +1-cent movement through the AM minimum on a vibrato trumpet, Pro Standard. Under the frozen fixed-AM comparator, 21 of 21 readings within 0.25 cent became 17. The final triplet failed. Under the moving build's own matched fixed-AM comparator all 21 still pass. The independent guide gave 1.64 to 1.57 cents of mean error on 19 usable positions. Its precision cannot adjudicate quarter-cent differences. The same unturned trumpet acquired a new fixed-AM hold against dry.

[Using each build's own controls](v018/sensitivity-summary.csv) yields 222 to 226 strict holds overall and 80 to 85 on the reserved panel. Six attempts on one development violin lose a strict hold because of a shift in the dry reference. The moving streams on those two −0.5-cent turns under three settings are unchanged. Their tolerance is 0.125 cent. This test gives 476 to 483 at ±1 cent and 868 to 876 at ±5 cents. The difficult development piano reversal on meta_073_1 described above still shows the same delayed pitch. In the strict frozen comparison, the recorded AM-turn subset alone went from 41 to 40 holds out of 288 while its ±5-cent score rose from 165 to 168. The generated AM-turn count improved from 52 to 60 out of 108 at the strict threshold.

### Arrival, later departures and strobe

| Paired timing | Common attempts | Earlier | Later | Median ms |
|---|---:|---:|---:|---:|
| Recorded midpoint | 915 | 21 | 0 | 337.66 → 337.66 |
| Recorded third arrival match | 854 | 27 | 5 | 271.08 → 269.90 |
| Generated midpoint | 463 | 42 | 0 | 303.65 → 298.92 |
| Generated third arrival match | 531 | 50 | 5 | 193.08 → 185.15 |

The five later recorded arrivals comprise three settings of one bassoon reversal, one bass recorder slow ramp and one fast chromatic harmonica movement. The largest delay was about 167 ms on the +1-cent bassoon reversal in Standard, measured at ±0.25 cent. The movement still held within ±1 cent. Recorded attempts with a later run of three misses fell from 121 to 118, with two additions and five removals. Opposite steps above five cents fell from 195 to 192, although jumps of either sign in the error rose from 952 to 956. Generated opposite steps stayed at 12 and jumps of either sign rose from 270 to 295.

On the same recorded positions, mean absolute error was 4.669 → 4.573 cents at +100 ms, 2.570 → 2.539 at +300 ms and 1.744 → 1.741 at +600 ms. The calibrated equivalents were 3.131 → 2.843, 0.145 → 0.138 and 0.048 → 0.049 cents. At one second calibrated mean error was 0.0300 → 0.0304 cents. Most improvement occurs early.

Among 30,240 recorded endpoint positions, 2,975 stayed blank. The count outside 50 cents of the catalog guide plus travel fell from 944 to 909. All 35 recovered positions came from two electric guitar sources and were within five cents of the independent waveform estimate. On the 25,497 positions paired in both builds, errors above five cents fell from 3,709 to 3,670 with none added. Mean error fell from 2.678 to 2.645 cents. Seven additional usable pairs include five beyond five cents. On the independent guide's common 20,681 observations, 5,599 to 5,528 errors exceeded five cents, with no new ones. Generated errors over five cents fell from 211 to 157 out of 11,340.

The 108 generated dry and 108 fixed-AM controls were bit-identical. In the new recorded fixed-AM panel, low-point blanks stayed at 107 of 1,302 and deviations over five cents at 37 of 1,142 usable pairs. Later in the fixed-AM endpoint window the count over five cents rose from 409 to 412 because three positions previously outside 50 cents became usable. None of the 5,057 common positions acquired a new error over five cents.

The [four-order strobe diagnostic](v018/phase-summary.csv) gives 4,987 of 92,452 to 4,787 of 92,428 recorded moving phase residuals above 90 degrees. The analogous calibrated count fell from 171 to 153 out of 45,300. An increase in the third order of one diatonic harmonica and the fundamental of generated tone29 occurred during reversals. This host statistic includes rapid pitch changes inside one hop. Only an on-device test can confirm the visible motion.

## Historical AM and moving chromatic edges

The [original AM panel](v018/legacy-total.csv) retained all prior midpoint and arrival successes. None of the 648 individual midpoint or three-hit times changed. Results remained 255 midpoints and 106 arrivals out of 576, and 21 and 12 out of 72 on the extra panel. Both builds still had 18 matching final triplets in 176 eligible attempts on the [common mask](v018/legacy-summary.csv). All 216 fixed-AM streams kept the same digest. The 85 to 81 change in large errors among 902 paired low points comes from a different dry comparison on a chromatic harmonica. It gives no evidence of a better estimate at the minimum itself.

Opposite steps above five cents fell from 122 to 116 across 9,524 adjacent pairs. The six removed steps came from two chromatic harmonica recordings, each under three settings. Errors over five cents stayed at 1,378 out of 3,826 paired positions after the stop. Mean absolute error rose from 6.264 to 6.283 cents in this window. One fast harmonica turn and one clarinet turn through a low point account for the increase. Natural pitch changes in the original sound can oppose the imposed turn. The comparison measures agreement with a time-mapped control.

| Path | Held within 1c out of 72 | Held within 5c | >5c readings out of 1,512 | >5c opposite steps |
|---|---:|---:|---:|---:|
| Fixed AM | 72 → 72 | 72 → 72 | 0 → 0 | — |
| Fixed AM with reference change | 52 → 52 | 66 → 66 | 41 → 41 | — |
| Dry 15c movement | 58 → 65 | 72 → 72 | 14 → 14 | 48 → 48 |
| AM movement | 31 → 31 | 48 → 48 | 145 → 148 | 15 → 12 |
| AM movement with reference change | 10 → 10 | 26 → 26 | 267 → 270 | 11 → 11 |

All [360 boundary trials](v018/boundary-trials.csv) ended with three readings inside one cent. All 7,560 endpoint readings remained voiced and within 50 cents of physical truth. The seven new dry holds came from three pitches, with no lost holds. The two AM paths each added one reading outside five cents on one pitch repeated across three settings. The affected endpoints were +56.5 cents at A4 490 and −50.5 cents relative to the original A4 440 grid during a live switch to 442. Fixed-input outputs were bit-identical, including the existing transient errors after a reference change.

A discarded [4.5-cent cap](variants/e080/boundary.csv) on disputed jumps cut AM held counts to 19 and 7. [Removing only that cap](variants/taper/boundary.csv) restored 31 and 10. The published algorithm uses the measured pre-dip offset when pre-existing lag is evident. Its 360 boundary outputs matched the no-cap experiment exactly. The test panel was used to reject the cap. It is a development check, independent of the reserved movement combinations.

## Final decay check

The final build raises the root requirement from 6.5% to 10% for a proposed third-order alternative in the decay veto. The [paired replay](variants/decay-replay.csv) compares it with the preceding build that used the same motion code. All 1,080 historical, 360 boundary and 2,772 long streams produced identical output hashes. This isolates the effect of that final change on these motion tests. The [published replay](v018/identity.json) uses the final build throughout.
