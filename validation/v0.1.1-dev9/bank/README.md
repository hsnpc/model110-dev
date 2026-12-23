# MONO detection and readout stability

[Reproduction steps](../../../tests/v0.1.1-dev9/bank/README.md) · [Family results](families.csv) · [Instrument results](instrument-pairs.csv) · [Auxiliary controls](controls.csv) · [Native playback coverage](coverage.json)

## Findings

The 69,390 paired starts gave identical nominal note labels and first-lock times in dev8 and dev9. The [frequency changes](changed.csv) affected 48 readings in 34 streams. Of these, five readings account for the disappearance of seven one-cent ocarina excursions. The other 43 changes affected low notes. Double bass readings moved closer to the upper-partial guide, while horn and harpsichord readings moved slightly farther away.

All [16 control table hashes](control-hashes.csv) matched across 24,693 controls. The [four harmonic channels](rings.csv) also matched on all 2,416 callbacks of the 34 edited streams. The 12,160 dedicated onset-offset trials retained identical MONO streams. The remaining edits were split between 21 ordinary starts and 13 balanced starts.

## Detection by register

The comparison includes 3,247 recorded excerpts from 2,577 source hashes, grouped into eight families and 71 instrument groups. The 32,470 ordinary starts, 12,160 additional offsets and 24,760 balanced starts include repeated settings. Profiles cover Standard, Pro Strong and Basic at 44.1 and 48 kHz, with direct playback and simulated microphone gain. Across 3,416,735 scored callbacks, no label changed. A lock requires three consecutive reported pitches within 50 cents of the recording label. An empty test has no tracked reading during scoring. Wrong and octave runs require three consecutive readings. These categories can overlap, and a recording can differ from its nominal label.

| Register | Starts | Locks in each build | Empty | Wrong run | Octave run |
|---|---:|---:|---:|---:|---:|
| A0–B1 | 3,438 | 3,043 | 283 | 159 | 65 |
| C2–B5 | 55,008 | 47,993 | 4,170 | 4,189 | 1,853 |
| C6–B6 | 6,966 | 6,120 | 618 | 427 | 146 |
| C7–C8 | 3,978 | 2,970 | 809 | 131 | 52 |
| Total | 69,390 | 60,126 | 5,880 | 4,906 | 2,116 |

The median first lock among successful starts was 158.73 ms, with a 90th percentile of 253.97 ms. Both builds locked 26,634 starts by 150 ms, 53,980 by 250 ms and 59,265 by 500 ms. Of 60,100 locks with enough follow-up, 45,813 retained the nominal label continuously. The 626 starts with a later octave run remain a limitation. [Late upper and blank outcomes](decay.csv) matched. Among 10,504 range trials, 9,210 were stable and 714 gave no output. Of 6,240 [upper-register level trials](level-summary.csv), 4,783 locked and 1,201 were empty.

## Stability between adjacent readings

The [full-stream totals](stability.csv) include the end of each excerpt. A step compares adjacent readings of a fixed target. An excursion measures the middle of three readings against the interval between its neighbors. The [affected neighborhood counts](neighbor-summary.csv) count each step or triple only once. Real acoustic changes can produce either event.

| Measurement | Eligible | dev8 | dev9 |
|---|---:|---:|---:|
| Steps above 1 cent | 2,421,436 | 275,318 | 275,311 |
| Steps above 3 cents | 2,421,436 | 85,845 | 85,845 |
| Steps above 5 cents | 2,421,436 | 38,876 | 38,876 |
| Excursions above 1 cent | 2,350,058 | 16,493 | 16,486 |
| Excursions above 3 cents | 2,350,058 | 3,153 | 3,153 |
| Excursions above 5 cents | 2,350,058 | 973 | 973 |
| Ocarina excursions above 1 cent | 12,852 | 40 | 33 |
| Harp excursions above 1 cent | 21,745 | 64 | 64 |

Seven step crossings and seven excursion crossings were avoided at one cent, with none added across any of these thresholds. The chromatic and diatonic harmonica streams were identical on all 936 raw starts. The directional changes under imposed tuning are measured in their own study. The [muted trumpet check](muted-summary.csv) also returned identical pitch and harmonic streams across 864 starts, with 203 excursions over one cent and nine over three cents among 32,651 eligible triples.

## Ocarina C♯5

The [new panel](ocarina-summary.csv) repeats one unmodified excerpt at 27 start positions across two sample rates, two input routes and three profiles. All 2,988 triples in the 540–760 ms window had tracked readings and a constant target. Each excursion measures the distance of the center pitch outside the range of its neighbors. The thresholds below count excursions strictly greater than one cent. All three builds registered zero above three cents.

| Selection | Triples | dev6 | dev8 | dev9 |
|---|---:|---:|---:|---:|
| Full panel | 2,988 | 24 | 54 | 26 |
| 48 kHz | 1,494 | 10 | 30 | 10 |
| 44.1 kHz | 1,494 | 14 | 24 | 16 |
| Standard | 996 | 20 | 26 | 22 |
| Pro Strong | 996 | 2 | 14 | 2 |
| Basic | 996 | 2 | 14 | 2 |
| Five original 48 kHz paths | 45 | 0 | 7 | 0 |

All [seven original crossings](ocarina-flagged.csv) fell below one cent. Across the expanded panel, 28 crossings disappeared and none were introduced versus dev8. Two additional crossings remain relative to dev6 on the 44.1 kHz direct Standard path at offset 26, or 1,011 samples. Both reached 1.116 cents on adjacent triples near 620 and 644 ms. The maximum excursion fell from 2.282 to 1.394 cents. The [callback table](ocarina-frames.csv.gz) contains the 18 changed readings. All 18 moved closer to both waveform guides at both measurement times. The [stream records](ocarina-streams.csv) show identical strobe hashes across all builds at 23,112 callbacks.

At the nearest reading to 650 ms, the mean absolute error relative to the waveform guide fell from 1.106 to 0.269 cents on the original five paths. Across all 324 settings that mean fell from 2.012 to 1.961 cents, with 250 versus 236 errors over one cent. At each callback, the 100/160 ms guide gave a mean absolute error of 3.255 versus 3.247 cents and the 36/60 ms guide gave 3.262 versus 3.253 cents. The improvement is concentrated around the interruption. The repeated starts measure sensitivity to timing on one recording and do not establish performance on all ocarinas.

## Low-register edits

The 100/160 ms root guide lacked support on all 43 changed low readings. A [separate estimate](low-summary.csv) used three or more agreeing upper partials. Their mean absolute difference from the reported pitch fell from 1.737 to 1.653 cents across these readings. All 28 double bass edits were closer. All 15 horn and harpsichord edits were farther away. Each low-note correction was at most 0.25 cent, with no changes in the measured step or excursion thresholds.

| Source | Revised readings | Mean absolute difference dev8, cents | Mean absolute difference dev9, cents |
|---|---:|---:|---:|
| Bowed double bass F1 | 26 | 1.092 | 0.888 |
| Bowed double bass C1 | 2 | 0.299 | 0.049 |
| Horn D♯2 | 2 | 7.444 | 7.651 |
| Horn G2 | 5 | 2.804 | 3.043 |
| Harpsichord C2 | 8 | 2.096 | 2.174 |

The 360/500 ms upper-partial guide had support on 36 readings and a mean absolute difference of 0.887 versus 0.738 cents. All comparisons rely on local estimates from the original waveform. They can be biased by inharmonicity, transitions or vibrato. Affected readings come from just five low-register recordings. The [detailed table](low-partials.csv) includes every supported harmonic order.

## Timing against recorded pitch

The [ordinary source reference](error-summary.csv) supported 229,790 ticks. The within-one-cent count improved from 73,712 to 73,715. The five-cent count stayed at 153,288. Across [all starts](all-starts.csv), five of 493,614 reference ticks changed, all toward the source guide. The one-cent count rose from 157,797 to 157,800 and the five-cent count stayed at 322,505. The ordinary summary uses unrounded cent errors. The all-start table follows the historical four-decimal convention.

The [fixed-tick comparison](all-starts-timing.csv) uses 100 ms spacing. A three-tick arrival within one cent was observed in 17,311 versus 17,314 of 44,982 supported segments. The three new arrivals occurred at 850 ms on 48 kHz Strong paths of the C♯5 excerpt. Both Standard arrivals stayed at 850 ms. No previously qualifying segment arrived later or lost qualification. Follow-up starts at the earlier build’s arrival. Three consecutive valid departures from the one-cent band still occurred in 1,307 of 12,622 eligible segments. All 46 [fixed return steps](fixed-returns.csv) matched. The endpoint here uses unmodified recordings and differs from the controlled tuning trajectory study.

## Verification

All [12,988 rendered input buffers](inputs.csv.gz) matched regenerated source PCM. The [restored baseline](baseline.log) reproduced all 69,390 dev8 stream hashes, nine primary tables and sixteen auxiliary tables. The dev9 execution used two passes to provide early scores. The [scheduling table](coverage.csv) labels the deferred inputs as outside. Each deferred start was then replayed against the final native engine and checked byte for byte. See [the completion receipt](coverage.json). A separate clean scorer reproduced all nine decoded [result tables](paired-hashes.csv). All tests use offline native output before the Android display.
