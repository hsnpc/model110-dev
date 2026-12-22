# Bidirectional tuning on recorded instruments

[Replay and definitions](../../../tests/v0.1.1-dev2/reversals/README.md) · [Primary and diagnostic trials](trials.csv) · [Direct transfer](transfer/trials.csv) · [Source roster](plan.csv) · [Input hashes](streams.csv)

The primary comparison puts both builds against the same time-mapped dev1 control. Each row counts paired attempts. Repeated alignments, profiles and curves share source audio. Paired columns read dev1 → dev2. Equal values may be printed once. Parentheses show cases added and removed. For error metrics an addition is a regression.

## What changed after the last turn

| Panel | Cases | Supported | Strict arrival | Strict hold | ±5 c hold | All legs and ±5 c hold |
|---|---|---|---|---|---|---|
| Primary | 2880 | 2278 | 1024 → 1028 (+4 / −0) | 219 → 222 (+3 / −0) | 1058 → 1061 (+3 / −0) | 158 → 158 (+0 / −0) |
| Extra starts | 768 | 598 | 293 → 293 (+0 / −0) | 1 → 1 (+0 / −0) | 89 → 89 (+0 / −0) | 21 → 21 (+0 / −0) |
| Direct transfer | 384 | 336 | 159 → 180 (+21 / −0) | 46 → 56 (+10 / −0) | 135 → 159 (+24 / −0) | 83 → 99 (+16 / −0) |
| Historical | 108 | 108 | 87 → 108 (+21 / −0) | 21 → 86 (+65 / −0) | 53 → 100 (+47 / −0) | 36 → 75 (+39 / −0) |

The primary panel uses 96 recordings across eight families. The extra panel rotates the analysis start on 16 of those recordings. Direct transfer applies the historical two-leg curve and direct input profile to all 96. Historical results cover three known problem clips at nine starts in two modes and two polarities. They are diagnostic examples with high repetition.

The strict tolerance is a quarter of final displacement capped at one cent. A hold requires at least 90% of scheduled observations and the last three in tolerance. Controls without enough valid samples stay in the denominator. The last column also requires three consecutive observations past half of each signed destination on the way there. A correct endpoint alone can mask a missed reversal.

## Time to the third consecutive strict match

Signed deltas in milliseconds are measured only for turns that arrived under both builds. Negative values mean faster response. Each build’s own p50 and p90 exclude its misses.

| Panel | Shared | Earlier | Later | Minimum / median / maximum Δ ms | p50 ms | p90 ms |
|---|---|---|---|---|---|---|
| Primary down-up | 481 | 3 | 0 | -95.3 / 0.0 / 0.0 | 240.833 → 238.651 | 372.021 |
| Primary up-down | 543 | 0 | 0 | 0.0 / 0.0 / 0.0 | 229.021 | 346.871 |
| Extra starts down-up | 142 | 0 | 0 | 0.0 / 0.0 / 0.0 | 330.322 | 366.729 |
| Extra starts up-down | 151 | 0 | 0 | 0.0 / 0.0 / 0.0 | 293.968 | 377.312 |
| Direct transfer down-up | 76 | 7 | 0 | -119.0 / 0.0 / 0.0 | 200.0 | 295.238 |
| Direct transfer up-down | 83 | 14 | 0 | -166.7 / 0.0 / 0.0 | 200.0 | 295.238 → 271.429 |
| Historical down-up | 45 | 36 | 0 | -166.8 / -95.2 / 0.0 | 226.463 → 136.508 | 252.902 → 172.375 |
| Historical up-down | 42 | 29 | 0 | -142.9 / -71.4 / 0.0 | 215.3115 → 141.791 | 278.464 → 200.254 |

## Continuity and departures

Early errors are paired readings beyond five cents in the first 100 ms after stopping. An interruption is a single jump of more than five cents from inside the ±5-cent band back to the side of the earlier pitch. A later loss requires three consecutive strict misses following a strict arrival, including missing controls. These tests can disagree. A late blank or a departure over 50 cents is counted per scheduled endpoint observation.

| Panel | Early errors / valid | Interrupted turns | Later losses | Final strict triplet | Late blanks | Late departures | Three-step overshoot |
|---|---|---|---|---|---|---|---|
| Primary | 5058/8567 → 5058/8567 | 67 → 67 (+0 / −0) | 98 | 891 → 893 | 4492 | 1898 | 61 |
| Extra starts | 2451/2499 → 2451/2499 | 8 → 8 (+0 / −0) | 5 | 289 | 1300 | 192 | 8 |
| Direct transfer | 1113/1307 → 1088/1307 | 4 → 4 (+0 / −0) | 6 → 9 | 141 → 156 | 212 | 142 | 0 |
| Historical | 392/434 → 304/436 | 0 → 0 (+0 / −0) | 0 | 87 → 108 | 0 | 0 | 0 |

Frame-level changes are available for the [main replay](changed-frames.csv) and [direct transfer](transfer/changed-frames.csv). For trial-level interruptions, filter the corresponding trials table on `label=fixed` and `new_back5=1`.

## Development and reserved recordings

The development and originally reserved halves use disjoint upstream recording hashes. After the initial candidate sweep, four previously reserved clips were used to diagnose an arrival loss or interruptions. Their identifiers are listed below. The archived split labels are retained for reproducibility, and this table is exploratory. The primary and transfer panels reuse the same split. An upstream recording can contribute both a gain and a loss in different profiles or directions.

| Panel | Split | Cases | Eligible | Strict hold | ±5 c hold | Sources gaining / losing ±5 c | Interrupted turns |
|---|---|---|---|---|---|---|---|
| Primary | dev | 1440 | 1116 | 119 → 122 (+3 / −0) | 520 → 523 (+3 / −0) | 1 / 0 | 42 → 42 (+0 / −0) |
| Primary | reserved | 1440 | 1162 | 100 → 100 (+0 / −0) | 538 → 538 (+0 / −0) | 0 / 0 | 25 → 25 (+0 / −0) |
| Extra starts | dev | 384 | 288 | 0 → 0 (+0 / −0) | 78 → 78 (+0 / −0) | 0 / 0 | 8 → 8 (+0 / −0) |
| Extra starts | reserved | 384 | 310 | 1 → 1 (+0 / −0) | 11 → 11 (+0 / −0) | 0 / 0 | 0 → 0 (+0 / −0) |
| Direct transfer | dev | 192 | 170 | 28 → 35 (+7 / −0) | 65 → 73 (+8 / −0) | 5 / 0 | 1 → 1 (+0 / −0) |
| Direct transfer | reserved | 192 | 166 | 18 → 21 (+3 / −0) | 70 → 86 (+16 / −0) | 8 / 0 | 3 → 3 (+0 / −0) |

The four recordings brought into diagnostic review were `orch_contrabasssusnv_059_v1_75e911`, `orch_flutesusvib_088_v1_6eab0a`, `ext_diatonicharmonica_064_7fa252d8` and `ext_renaissanceorgan_054_869dc091`.

## Fresh confirmation

The [new roster](confirm/plan.csv) covers 24 separate source recordings, three per family. The roster was locked before its candidate replay. The [main tests](confirm/trials.csv) use the same five signed path pairs in three microphone profiles. The [direct transfer tests](confirm/transfer/trials.csv) apply the historical curve in both directions. These panels use the same 24 recordings.

| Panel | Guide | Cases | Eligible | Strict arrival | Strict hold | ±5 c hold | Verified ±5 c | Interruptions |
|---|---|---|---|---|---|---|---|---|
| Primary | Fixed | 720 | 566 | 290 → 293 (+3 / −0) | 49 → 54 (+5 / −0) | 255 → 259 (+4 / −0) | 46 → 49 (+3 / −0) | 19 → 19 (+0 / −0) |
| Primary | Spectral | 720 | 510 | 164 → 167 (+3 / −0) | 25 → 28 (+3 / −0) | 195 → 198 (+3 / −0) | 56 → 58 (+2 / −0) | 10 → 10 (+0 / −0) |
| Direct transfer | Fixed | 96 | 84 | 39 → 45 (+6 / −0) | 12 → 19 (+7 / −0) | 36 → 38 (+2 / −0) | 26 → 31 (+5 / −0) | 0 → 0 (+0 / −0) |
| Direct transfer | Spectral | 96 | 68 | 22 → 24 (+2 / −0) | 6 → 9 (+3 / −0) | 35 → 36 (+1 / −0) | 26 → 29 (+3 / −0) | 2 → 2 (+0 / −0) |

| Confirmation | Shared | Earlier | Later | Minimum / median / maximum Δ ms | p50 ms | p90 ms |
|---|---|---|---|---|---|---|
| Primary down-up | 146 | 5 | 0 | -95.2 / 0.0 / 0.0 | 238.856 → 234.271 | 371.358 |
| Primary up-down | 144 | 0 | 0 | 0.0 / 0.0 / 0.0 | 238.896 → 232.0 | 373.333 |
| Direct transfer down-up | 18 | 8 | 0 | -95.2 / 0.0 / 0.0 | 235.7145 → 223.81 | 271.9 → 271.429 |
| Direct transfer up-down | 21 | 5 | 0 | -47.6 / 0.0 / 0.0 | 200.0 | 295.238 → 293.014 |

| Confirmation | Paired early errors / valid | Late blanks | Late departures | Strict losses | Final strict triplet | Offsets over destination for three frames |
|---|---|---|---|---|---|---|
| Primary | 1303/2135 → 1293/2135 | 1221 | 444 | 37 | 249 → 252 | 12 |
| Direct transfer | 287/326 → 278/326 | 88 | 32 | 2 | 35 → 41 | 2 |

## Cross-checks

The per-build comparison uses each engine’s own stationary output. The independent guide is a partial-consensus estimate from the original recording. Its coverage varies with instrument, decay and the available analysis window. It is approximate, especially during vibrato or inharmonic decay. Reference changes alone can alter a relative-motion score.

| Panel | Reference | Supported | Strict arrival | Strict hold | ±5 c hold | Interrupted turns |
|---|---|---|---|---|---|---|
| Primary | Per build | 2278 | 1024 → 1028 (+4 / −0) | 219 → 222 (+3 / −0) | 1058 → 1061 (+3 / −0) | 67 → 67 (+0 / −0) |
| Primary | Partial consensus | 2226 | 583 → 585 (+2 / −0) | 70 → 70 (+0 / −0) | 631 → 634 (+3 / −0) | 132 → 132 (+0 / −0) |
| Extra starts | Per build | 598 | 293 → 293 (+0 / −0) | 1 → 1 (+0 / −0) | 89 → 89 (+0 / −0) | 8 → 8 (+0 / −0) |
| Extra starts | Partial consensus | 528 | 196 → 196 (+0 / −0) | 0 → 0 (+0 / −0) | 59 → 59 (+0 / −0) | 4 → 4 (+0 / −0) |
| Direct transfer | Per build | 336 | 159 → 180 (+21 / −0) | 46 → 56 (+10 / −0) | 135 → 159 (+24 / −0) | 4 → 4 (+0 / −0) |
| Direct transfer | Partial consensus | 268 | 100 → 109 (+9 / −0) | 25 → 30 (+5 / −0) | 90 → 112 (+22 / −0) | 19 → 19 (+0 / −0) |
| Historical | Per build | 108 | 87 → 108 (+21 / −0) | 21 → 86 (+65 / −0) | 53 → 100 (+47 / −0) | 0 → 0 (+0 / −0) |
| Historical | Partial consensus | 106 | 85 → 108 (+23 / −0) | 20 → 65 (+45 / −0) | 51 → 98 (+47 / −0) | 0 → 0 (+0 / −0) |

## Instrument families

| Family | Primary strict arrival | Primary strict hold | Primary ±5 c | Transfer strict arrival | Transfer strict hold | Transfer ±5 c |
|---|---|---|---|---|---|---|
| Bowed | 100 | 7 | 101 | 15 | 0 | 13 |
| Brass | 115 → 117 | 20 | 127 | 22 → 26 | 4 → 8 | 16 → 24 |
| Free reed | 207 | 53 | 173 | 25 → 30 | 11 → 14 | 17 → 20 |
| Organ | 101 | 15 | 99 | 19 → 22 | 6 | 17 → 20 |
| Piano | 69 | 19 | 114 | 12 | 0 | 16 |
| Pitched percussion | 76 | 15 | 115 | 13 → 17 | 3 → 5 | 7 → 9 |
| Plucked | 124 → 126 | 19 | 141 | 22 | 4 | 22 |
| Woodwind | 232 | 71 → 74 | 188 → 191 | 31 → 36 | 18 → 19 | 27 → 35 |

## Profile and path

| Panel | Cases | Strict arrival | Strict hold | ±5 c hold | Interrupted turns |
|---|---|---|---|---|---|
| Pro Standard | 960 | 345 → 345 (+0 / −0) | 72 → 73 (+1 / −0) | 348 → 349 (+1 / −0) | 27 → 27 (+0 / −0) |
| Pro Strong | 960 | 332 → 334 (+2 / −0) | 72 → 73 (+1 / −0) | 354 → 355 (+1 / −0) | 20 → 20 (+0 / −0) |
| Basic Strong | 960 | 347 → 349 (+2 / −0) | 75 → 76 (+1 / −0) | 356 → 357 (+1 / −0) | 20 → 20 (+0 / −0) |
| fast | 576 | 220 → 220 (+0 / −0) | 12 → 12 (+0 / −0) | 75 → 75 (+0 / −0) | 10 → 10 (+0 / −0) |
| slow | 576 | 226 → 228 (+2 / −0) | 68 → 71 (+3 / −0) | 255 → 258 (+3 / −0) | 12 → 12 (+0 / −0) |
| repeat | 576 | 166 → 168 (+2 / −0) | 32 → 32 (+0 / −0) | 269 → 269 (+0 / −0) | 8 → 8 (+0 / −0) |
| dip | 576 | 279 → 279 (+0 / −0) | 32 → 32 (+0 / −0) | 207 → 207 (+0 / −0) | 17 → 17 (+0 / −0) |
| late | 576 | 133 → 133 (+0 / −0) | 75 → 75 (+0 / −0) | 252 → 252 (+0 / −0) | 20 → 20 (+0 / −0) |
| Hand chime B♭4 | 36 | 21 → 36 (+15 / −0) | 7 → 29 (+22 / −0) | 13 → 32 (+19 / −0) | 0 → 0 (+0 / −0) |
| Bagpipe G4 | 36 | 33 → 36 (+3 / −0) | 6 → 33 (+27 / −0) | 23 → 36 (+13 / −0) | 0 → 0 (+0 / −0) |
| Soprano recorder C7 | 36 | 33 → 36 (+3 / −0) | 8 → 24 (+16 / −0) | 17 → 32 (+15 / −0) | 0 → 0 (+0 / −0) |

Compare motion paths within their own scoring windows. The historical and direct-transfer curves keep the original direct signal level. The other two panels simulate microphone pre-gain, use different detuning and have different stop times. A low hold count on one path should not be interpreted as an instrument-wide detection rate.

## Agreement and timing tradeoffs

For every ±5-cent hold gained against the fixed control, the next table checks the same trial against the independent spectral guide. Some already passed that check in dev1. A missing guide stays unscored. An unsupported spectral guide can still have useful samples within the scoring window.

| Panel | Gains | Recordings | Spectral gain | Already held | No guide | Outside band |
|---|---|---|---|---|---|---|
| Historical | 47 | 3 | 47 | 0 | 0 | 0 |
| Primary | 3 | 1 | 3 | 0 | 0 | 0 |
| Extra starts | 0 | 0 | 0 | 0 | 0 | 0 |
| Direct transfer | 24 | 13 | 22 | 1 | 1 | 0 |
| Confirmation primary | 4 | 2 | 3 | 0 | 0 | 1 |
| Confirmation direct transfer | 2 | 2 | 1 | 1 | 0 | 0 |

### Individual fixed-control cautions

Rows include a newly lost strict arrival or hold, later arrival, new departure, or new interruption. A dash means there was no arrival or no evaluable error. Peak error uses paired readings in the endpoint window. A strict departure can follow a newly successful or much earlier arrival.

| Panel | Recording | Profile | Motion | Event | Arrival ms | Peak error c | ±5 c hold |
|---|---|---|---|---|---|---|---|
| Direct transfer | iowa_horn_ff_c5 | Pro Standard | historical up-down | Strict departure | – → 152.38 | 11.59 → 1.87 | 0 → 1 |
| Direct transfer | iowa_flute_nonvib_ff_a5 | Pro Standard | historical up-down | Strict departure | 295.24 → 128.57 | 16.52 → 2.53 | 0 → 1 |
| Direct transfer | iowa_flute_nonvib_ff_a5 | Basic Strong | historical up-down | Strict departure | 295.24 → 128.57 | 16.52 → 2.53 | 0 → 1 |

### Independent spectral cautions

These cases were later or lost an arrival or a hold under the independent spectral reference, or showed a newly interrupted landing. Its timing can disagree with a time-mapped stationary reference. The final two columns use the spectral guide.

| Panel | Recording | Profile | Motion | Spectral arrival ms | Fixed arrival ms | Peak error c | ±5 c hold |
|---|---|---|---|---|---|---|---|
| Direct transfer | orch_trumpetsus_070_v3_c93162 | Pro Standard | historical up-down | 247.62 → 271.43 | 271.43 → 152.38 | 6.89 → 1.64 | 0 → 1 |

## Candidate history

The first diagnostic correction produced short-lived improvements followed by large backward steps. Rechecking the current waveform on later updates reduced these jumps. The [pilot ledger](pilots.csv) identifies native builds and test coverage. P2 covers only the three known clips. P7 is the first full comparison on the initial roster. P9 and P10 each replayed the 270 streams changed by P7, retaining previous observations elsewhere. A complete replay then covered P10, including both confirmation panels. The final P13 revision reran all 234 affected streams outside confirmation and all 1,008 confirmation streams. See the [post-freeze audit](amendment/README.md) for source checks, reused observations and pre-stop frame differences. Candidate numbers are internal experiments.

| Pass | Panel | Strict arrival | Strict hold | ±5 c hold | Interrupted turns | Later loss |
|---|---|---|---|---|---|---|
| P2 | Historical | 108 | 47 | 82 | 23 | 9 |
| P7 | Historical | 108 | 81 | 100 | 0 | 0 |
| P7 | Primary | 1027 | 223 | 1061 | 73 | 98 |
| P7 | Direct transfer | 183 | 59 | 166 | 12 | 8 |
| P9 | Historical | 108 | 86 | 100 | 0 | 0 |
| P9 | Primary | 1027 | 223 | 1061 | 73 | 98 |
| P9 | Direct transfer | 186 | 60 | 167 | 7 | 10 |
| P10 | Historical | 108 | 86 | 100 | 0 | 0 |
| P10 | Primary | 1028 | 222 | 1061 | 67 | 98 |
| P10 | Direct transfer | 180 | 56 | 159 | 4 | 9 |
| Final | Primary | 1028 | 222 | 1061 | 67 | 98 |
| Final | Direct transfer | 180 | 56 | 159 | 4 | 9 |
| Final | Historical | 108 | 86 | 100 | 0 | 0 |

The candidate table deliberately excludes the extra start rotations, whose full results are listed above. An interruption refers to a short backward step. A strict loss can also occur when a case reaches the narrow band earlier but briefly drifts by one to five cents before settling.
