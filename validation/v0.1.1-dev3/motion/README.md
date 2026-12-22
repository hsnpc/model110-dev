# MONO movement and field measurements

The two additional strict long holds came from one recording, the Iowa E3 piano. Both Strong profiles held after a 20-cent descent. The first arrival now confirms the final uninterrupted run. The independent acoustic guide also shows lower absolute error, although its strict band is not reached. These are two repeated observations of a single performance.

## Historical endpoint rules

| Panel | Trials | Strict arrivals | Strict holds | Holds at ±1 c | Holds at ±5 c |
|---|---:|---:|---:|---:|---:|
| Recorded long | 1,440 | 856 | 235 → 237 | 487 → 489 | 877 |
| Generated long | 540 | 531 | 341 | 435 | 514 |
| Off-grid regular | 1,536 | 799 | 198 | 298 | 609 |
| Off-grid late | 384 | 92 | 38 | 70 | 103 |

Numbers run from dev2 to dev3. The original observation masks, unturned guides and eligibility rules are unchanged. Every attempt remains in the denominator, including incomplete references and missed output. A strict hold requires at least 90% of scheduled readings and the final three inside one quarter of the imposed movement, capped at one cent. Long arrival is confirmed on the third valid hit between 100 and 600 ms after stopping. The legacy off-grid panel begins arrival counting at the stop and measures occupancy on a shorter interval. Keep its late turns separate.

### What changed after the stop

The two Iowa streams were the only changed outputs among 2,772 long tests, including generated tones and unturned controls. All 11,088 native phase rows matched. Recorded long trials had 1,183 adequate reference windows. Among 856 arrivals, 811 allowed a three-reading follow-up, with strict departures falling from 121 to 119. At the endpoint, 739 finished with three hits. The number classified as late or interrupted fell from 498 to 496 and 115 still arrived then finished outside. The median first arrival remained 268.42 ms and the median confirmation of an uninterrupted terminal run remained 309.60 ms. The alternative frozen dev1 and own-control strict counts both rose from 230 to 232.

The two gains fall in the original reserved split and the recording had already been examined in development. Only eight of 1,440 recorded movements had dev2 correction activity, across three recordings. Their departures fell from two to zero. The remaining 1,432 movements account for 119 departures in both builds. The current correction cannot explain most of the unresolved settling failures.

| Iowa E3 quick descent, per Strong mode | Dev2 | Dev3 |
|---|---:|---:|
| First three hits confirmed | 171.604 ms | 171.604 ms |
| Uninterrupted final run confirmed | 386.104 ms | 171.604 ms |
| Dry reference within ±1 c | 15 / 21 | 20 / 21 |
| Paired misses after arrival | 5 | 0 |
| Approximate duration of those misses | 119.17 ms | 0 ms |
| Independent reference within ±1 c | 0 / 21 | 0 / 21 |
| Independent reference within ±5 c | 19 / 21 | 20 / 21 |
| Sum of independent absolute errors | 92.79 c | 84.52 c |

On these 21 observations the two guides differed by an average of 3.67 cents. The paired guide follows the unturned detector after source-time alignment. The independent estimate uses harmonic agreement in the recording. Neither establishes absolute physical accuracy to one cent. Across the whole recorded long panel the count within five cents on the independent guide rose from 15,195 to 15,197 of 20,716 supported readings.

[Recorded trial metrics](piano-e3.csv) · [Exact viewer points](stop-view.csv) · [All attempts and paired arrivals](stops.csv) · [Every changed score](changes.csv) · [Per-source groups](stop-groups.csv.gz)

### Off-grid releases

All 2,688 off-grid output digests matched across the direct captures. Both reference choices reproduced each of the 1,920 individual movement scores. The original off-grid definition counts three misses even when the guide or output disappears. This gives 174 regular and four late losses among arrivals. Requiring three consecutive paired misses gives 152 and two. A missing reference limits what can be inferred about the direction of a departure.

Three original off-grid streams ended during correction. Their later recoil remains unknown. A separate test brought the imposed movements forward on the same excerpts. In this first set only the bass recorder had active corrections followed by at least 500 ms of usable paired observations. To investigate the other two cases, the follow-up rendered the organ at lower pitches and varied when the clarinet started to move. No synthetic audio was appended. All 270 movements and their dry controls produced identical output digests across dev2 and dev3.

| New experiment | Attempts | No correction | Insufficient follow-up | Scorable releases | Recoil >1 c | Recoil >5 c |
|---|---:|---:|---:|---:|---:|---:|
| Earlier organ | 54 | 24 | 30 | 0 | — | — |
| Earlier bass recorder | 54 | 48 | 0 | 6 | 4 | 2 |
| Earlier clarinet | 54 | 54 | 0 | 0 | — | — |
| Slower transposed organ | 72 | 36 | 28 | 8 | 2 | 0 |
| Additional clarinet timings | 36 | 16 | 8 | 12 | 6 | 0 |

The two larger returns occurred on the same bass recorder reversal with a 30 ms start and alignment index 4 in Pro Strong and Basic Strong. Within 500 ms after release the maximum movement toward the previous trajectory was 5.93 cents. Both builds also showed increased paired error over five cents at that setting. These two profiles share the same waveform. The change did not resolve this case. At the original mode and alignment, the two new recorder timings never activated the correction. The altered timings and pitches give diagnostic evidence only.

[Earlier trials](earlier.csv) · [Supplemental trials](extensions.csv) · [Observer actions](actions.csv) · [Original handoffs against dev1](dev1-handoffs.csv)

### Three original field performances

The final build replayed all 81 full streams from the three performances with a fresh native engine. Their 405,906 callbacks matched dev2 byte for byte. All 51 protections passed. The 27 starts per performance are three profiles at nine input offsets on the same recording. The digital piano scale scores, kalimba attack scores, reported note targets and four native harmonic lines were unchanged. Chromaharp midpoint timing met its original criterion in 485 of 675 trials. The historical endpoint score held at 190 of 351 repeats of 13 supported turns.

The raw traces separate a note transition from the pitch adjustment within a note. Turn 20 advanced exactly one target note without a voiced gap on all 27 repetitions, a median 237.67 ms after the annotated crossing. At the central anchor placement the median target moved 100 cents, while the median published frequency moved 100.305 cents. Six common orders (2, 3, 4, 5, 6 and 8) put the acoustic movement at 106.916 cents. The median shortfall was 6.611 cents. Across the five supported anchor placements the deficit was 6.22–6.97 cents, with no historical endpoint holds. The transition occurred, yet some of the smaller adjustment was missing. The first harmonic did not pass the two-window consistency check.

Turn 19 stayed on one target with no gap in every repeat. Its median movement of 18.864 cents was 3.084 cents above the 15.780-cent common-order estimate at the central placement. The alternate movement test passed 24 of 27 times there, while the original absolute label yielded only three holds. Comparing different partials to one absolute label can obscure real movement. Neither diagnostic changes the historical score.

[Field streams](field-streams.csv) · [Protections](guards.csv) · [Chromaharp anchors](chromaharp.csv) · [Matched partials](chromaharp-partials.csv) · [Frame traces](chromaharp-frames.csv.gz)

## Scope and reproducibility

Each build ran all 6,939 historical streams directly. Only 18 readings changed, nine in each affected Iowa profile. The 546 synthetic controls, 60 beat holdouts, 432 sweep streams and 360 shaped movements all reproduced the dev2 outputs. The frozen dev2 comparison against dev1 reproduced 372 recorded changes and 5,950 group rows. Running the comparator on the same dev2 capture twice yielded zero differences. A separate temporary observer checked 147 active callbacks against direct public output in the 29 long and off-grid streams that differed from dev1. It used the same replay inputs as the primary measurements.

[Run the tests](../../../tests/v0.1.1-dev3/motion/README.md) · [Panel results](overview.csv) · [Full comparison](paired.csv) · [Stream identities](identity.csv) · [Changed streams](changed-streams.csv) · [Historical comparison against dev1](dev1-overview.csv)

The host tests cover native output. They do not measure the physical microphone, display latency or on-device strobe rendering. Repeated starts, profiles and movements from one recording are correlated.
