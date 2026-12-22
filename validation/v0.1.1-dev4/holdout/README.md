# Recorded motion and holdout tests

[Method and replay](../../../tests/v0.1.1-dev4/holdout/README.md) · [Dev3 protocol](../../v0.1.1-dev3/holdout/README.md)

**Dev3 and final dev4 emitted identical traces on the 768 movement-panel streams.** This includes 70,524 callbacks on 64 recordings across eight instrument families. These two movement panels show neither a gain in post-turn stability nor a regression. In the earlier panel, dev4 changed 25 pitch readings and reduced opposing steps during free-reed vibrato by three. The counts of retained and lost turns were unchanged.

Single numbers indicate identical totals. Arrows read dev3 to dev4. The baseline and confirmation panels use distinct, preselected recordings. Each has 32 source files, with four recordings each from eight instrument families. Six recordings per panel were previously used in other movement experiments. All scheduled movements are new. The historical panel is a separate regression check and includes the 18 streams used for pilot feedback. The first candidate was evaluated on the original confirmation panel before extending support for sustained tones. The final candidate received an additional, previously unseen [plateau test](#additional-plateau-test).

The baseline and confirmation tables use a fixed dev3 control. Turn scores a single movement. Cycle scores a movement as vibrato stops. Dip scores a movement across a level minimum. Evaluable trials have at least three consecutive supported readings after arrival. Longer follow-up comes from slower playback and includes a subset of the half-second sources. The windows overlap. The strict tolerance is one quarter of imposed travel capped at one cent. A missing output can coincide with missing reference. Results describe native host callbacks. They do not measure Android display latency or the behavior of a physical tuning peg.

## Baseline panel

Each build ran 384 streams and returned 35,262 callbacks. Nominal playback pitches spanned 54.4 to 2061.2 Hz. All callback hashes matched on every stream.

| Treatment | Follow-up | Trials | Strict arrivals | Evaluable | Departures | Strict holds | ±1 c | ±5 c |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Cycle | 0.5 s | 48 | 27 | 27 | 3 | 13 | 16 | 28 |
| Dip | 0.5 s | 48 | 20 | 12 | 2 | 0 | 13 | 25 |
| Turn | 0.5 s | 96 | 45 | 44 | 2 | 20 | 37 | 62 |
| Cycle | 1.0 s | 24 | 15 | 15 | 6 | 4 | 6 | 14 |
| Dip | 1.0 s | 24 | 14 | 14 | 2 | 2 | 7 | 12 |
| Turn | 1.0 s | 48 | 26 | 26 | 4 | 16 | 23 | 27 |
| Cycle | 2.0 s | 24 | 15 | 15 | 7 | 12 | 14 | 14 |
| Turn | 2.0 s | 24 | 12 | 12 | 0 | 12 | 12 | 12 |

At 500 ms the dev3 matched control gives 2459 paired observations out of 3210, with 748 unsupported reference readings, 622 missing outputs and 0 large differences. Altogether 115 of 192 attempts held within five cents.

At 500 ms the independent spectral estimate gives 2233 paired observations out of 3210, with 732 unsupported reference readings, 622 missing outputs and 14 large differences. Altogether 79 of 192 attempts held within five cents.

| Treatment | Signed midpoint reached | Earlier | Later | Early MAE in cents | Opposing steps | Step errors over five cents |
|---|---:|---:|---:|---:|---:|---:|
| Turn | 60 | 0 | 0 | 2.8391 | 9 | 33 |
| Cycle | 30 | 0 | 0 | 3.6386 | 6 | 28 |
| Dip | 30 | 0 | 0 | 3.5224 | 3 | 18 |

[Source schedule](baseline/plan.csv) · [Stream checks](baseline/streams.csv) · [Per-trial outcomes](baseline/paired.csv.gz) · [Grouped scores](baseline/summary.csv) · [Response](baseline/release-summary.csv)

## Confirmation panel

Each build ran 384 streams and returned 35,262 callbacks. Nominal playback pitches spanned 48.9 to 1295.6 Hz. All callback hashes matched on every stream.

| Treatment | Follow-up | Trials | Strict arrivals | Evaluable | Departures | Strict holds | ±1 c | ±5 c |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Cycle | 0.5 s | 48 | 17 | 17 | 1 | 10 | 16 | 27 |
| Dip | 0.5 s | 48 | 19 | 14 | 0 | 0 | 4 | 17 |
| Turn | 0.5 s | 96 | 36 | 33 | 11 | 11 | 28 | 58 |
| Cycle | 1.0 s | 24 | 12 | 12 | 5 | 3 | 4 | 11 |
| Dip | 1.0 s | 24 | 7 | 7 | 5 | 0 | 1 | 4 |
| Turn | 1.0 s | 48 | 21 | 21 | 8 | 9 | 12 | 20 |
| Cycle | 2.0 s | 24 | 13 | 13 | 6 | 5 | 5 | 11 |
| Turn | 2.0 s | 24 | 12 | 12 | 3 | 8 | 9 | 10 |

At 500 ms the dev3 matched control gives 2328 paired observations out of 3222, with 894 unsupported reference readings, 704 missing outputs and 0 large differences. Altogether 102 of 192 attempts held within five cents.

At 500 ms the independent spectral estimate gives 2220 paired observations out of 3222, with 384 unsupported reference readings, 704 missing outputs and 161 large differences. Altogether 63 of 192 attempts held within five cents.

| Treatment | Signed midpoint reached | Earlier | Later | Early MAE in cents | Opposing steps | Step errors over five cents |
|---|---:|---:|---:|---:|---:|---:|
| Turn | 51 | 0 | 0 | 3.4713 | 11 | 46 |
| Cycle | 27 | 0 | 0 | 3.5022 | 2 | 13 |
| Dip | 28 | 0 | 0 | 5.0298 | 12 | 28 |

[Source schedule](confirm/plan.csv) · [Stream checks](confirm/streams.csv) · [Per-trial outcomes](confirm/paired.csv.gz) · [Grouped scores](confirm/summary.csv) · [Response](confirm/release-summary.csv)

## Half-second outcomes by family and movement size

These totals pool both new panels. Each source contributes six movement trials, with two treatments in three microphone profiles. Family and size are different views of the same 384 attempts. The size bins combine both signs. The source distribution differs across bins.

| Family or travel | Trials | Strict arrivals | Evaluable | Departures | Strict holds | ±1 c | ±5 c |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bowed | 48 | 24 | 18 | 10 | 3 | 10 | 32 |
| Brass | 48 | 22 | 22 | 3 | 3 | 12 | 23 |
| Free reed | 48 | 22 | 22 | 2 | 14 | 29 | 41 |
| Organ | 48 | 29 | 27 | 1 | 8 | 17 | 32 |
| Piano | 48 | 12 | 10 | 3 | 1 | 6 | 23 |
| Pitched percussion | 48 | 0 | 0 | 0 | 0 | 2 | 6 |
| Plucked | 48 | 16 | 12 | 0 | 4 | 12 | 24 |
| Woodwind | 48 | 39 | 36 | 0 | 21 | 26 | 36 |
| ±0.25 cents | 48 | 24 | 22 | 4 | 0 | 23 | 29 |
| ±0.5 cents | 48 | 30 | 27 | 4 | 11 | 36 | 38 |
| ±1 cent | 48 | 20 | 12 | 0 | 10 | 19 | 33 |
| ±2 cents | 48 | 12 | 9 | 0 | 6 | 8 | 24 |
| ±3 cents | 48 | 11 | 11 | 1 | 0 | 1 | 29 |
| ±5 cents | 48 | 15 | 15 | 6 | 0 | 0 | 20 |
| ±10 cents | 48 | 24 | 24 | 0 | 13 | 13 | 21 |
| ±20 cents | 48 | 28 | 27 | 4 | 14 | 14 | 23 |
| All trials | 384 | 164 | 147 | 19 | 54 | 114 | 217 |

Across the new moving trials, 19 of the 147 evaluable arrivals departed by the strict criterion. Ten came from bowed recordings. A further 17 arrivals occurred too late or lacked sufficient uninterrupted follow-up. The signed midpoint criterion was met on 226 of the 384 attempts. Of the 96 trials with an imposed level dip, none met the strict hold requirement. Forty-two held within five cents.

The very low pitched-percussion scores need context. Only 136 of 798 callbacks had usable fixed-control pairs. Of the full 798, 485 had no tracked pitch and 662 lacked an accepted control reference. These counts overlap. For example, all 96 glockenspiel callbacks returned a pitch but none had a supported control, which requires proximity to the catalog pitch. The zero recorded departures in this family reflect zero qualifying arrivals.

## Original dev3 comparison

The stored observations for all 2,646 historical dev3 traces matched the direct dev3 capture. The dev4 build replayed every stream on the original inputs. Of 151,026 callbacks, pitch changed on 25 over 15 streams. Target selection and the presence of tracked pitch were unchanged.

| Panel | Motion | Trials | Shared MAE in cents | ±5 c holds | Excursions | Opposing steps | Step errors over five cents |
|---|---|---:|---:|---:|---:|---:|---:|
| 43-source | Turn | 258 | 8.292264 → 8.292439 | 102 | 140 | 189 | 811 |
| 43-source | Vibrato | 258 | 14.046942 | 0 | 205 | 358 | 2649 |
| 43-source | Vibrato with turn | 258 | 17.159745 → 17.157926 | 0 | 200 | 489 | 2480 |
| 43-source | Mixture | 258 | 0.708695 | 158 | 34 | — | — |
| 43-source | Mixture with turn | 258 | 5.738048 | 111 | 107 | — | — |
| 61 free reeds | Turn | 183 | 7.714172 | 109 | 140 | 237 | 885 |
| 61 free reeds | Vibrato | 183 | 13.798221 → 13.796189 | 0 | 183 | 487 → 484 | 2656 → 2655 |
| 61 free reeds | Vibrato with turn | 183 | 16.550471 | 0 | 183 | 632 | 2644 |
| 61 free reeds | Mixture | 183 | 0.514694 | 166 | 21 | — | — |
| 61 free reeds | Mixture with turn | 183 | 5.715934 | 117 | 127 | — | — |

Both panels preserved strict holds and arrival times on the fixed control. Near-minimum excursions affected the same stationary mixtures in each build, one of 115 evaluable streams in the 43-source panel and seven of 90 in the free-reed panel.

| Changed recording | Number of callbacks | Closer to dry | Farther from dry | Closer to partial | Farther from partial |
|---|---:|---:|---:|---:|---:|
| ext_chromaticharmonica_096_cb23d534 | 3 | 2 | 1 | 2 | 1 |
| ext_diatonicharmonica_096_be593dbd | 11 | 7 | 4 | 7 | 4 |
| iowa_bass_arco_ff_sulc_c1 | 6 | 0 | 6 | 6 | 0 |
| iowa_violin_arco_ff_sule_b6 | 3 | 3 | 0 | 3 | 0 |
| kw_030_L | 2 | 0 | 0 | 2 | 0 |

The two piano callbacks stayed within the dry component span during the moving mixture. Each moved about 0.425 cents closer to the independent spectral span. All six C1 bass readings moved farther from the dev3 dry guide and closer to the partial estimate. Three are unadjusted controls, so dev3 has zero error against itself. The other three account for the small increase in turn MAE. See the [changed callbacks](historical/changes.csv).

The historical mixture tests use a component span. Under continuing modulation, the five-cent holds above score instantaneous pitch. The separate matched-center table removes vibrato using a simultaneous control or a control aligned in source time. Repeated profiles of one source are correlated. The two historical panels share one button accordion recording.

[Grouped comparison](historical/comparison.csv) · [Matched center](historical/center-summary.csv) · [Mixture minima](historical/minimum-summary.csv) · [Per-stream hashes](historical/streams.csv.gz)

## Additional plateau test

The first and final candidates returned identical output on all 3,414 prior streams covering 221,550 callbacks. The [ordered stream digests](freeze.csv) identify both builds. This confirms that the extra handoff time had no visible effect on those panels.

The additional panel used eight new waveform pairs and three microphone profiles. Each of the three engines received 48 streams and returned 4,860 callbacks. Selection was based on sustained energy in the first two partials across 520 eligible excerpts. Seven source recordings were absent from the previous three panels. The free reed had previously appeared in the historical set. The comparisons below use a variable-speed rendering of each note with a known imposed vibrato. At the stop, the imposed pitch remains at a fixed displacement. The recorded instruments can still drift.

Arrows in this section read dev3 to the initial candidate to final dev4. A single value means all three agreed. The table uses the fixed dev3 control. Times are relative to the end of modulation. Step errors compare consecutive changes in output with changes in reference.

| Window in ms | Shared callbacks | MAE in cents | Jumps over 5 c | Largest jump in cents | Step errors over 5 c |
|---|---:|---:|---:|---:|---:|
| −400 to 0 | 357 / 405 | 12.5004 → 12.4827 → 12.4827 | 13 → 12 → 12 | 15.124 | 77 → 75 → 75 |
| 0 to 125 | 105 / 123 | 8.9701 | 19 | 15.124 | 19 |
| 125 to 300 | 153 / 174 | 3.3766 | 8 | 10.615 | 7 |
| 300 to 600 | 267 / 306 | 1.1347 | 0 | 2.548 | 0 |

| Guide | Attempts | Arrived | Evaluable | Departed | Held ±1 c | Held ±5 c |
|---|---:|---:|---:|---:|---:|---:|
| Fixed dry control | 24 | 18 | 17 | 4 | 10 | 16 |
| Own dry control | 24 | 18 | 17 | 4 | 10 | 16 |
| Independent partial estimate | 24 | 15 | 15 | 5 | 9 | 15 |

One pitch reading changed from dev3. In Pro Standard on the diatonic harmonica, it moved 6.35 cents closer to both guides 222 ms before the stop. Every post-stop callback was unchanged. The two dev4 candidates agreed throughout. Tracking status and target were identical on all builds.

The four fixed-guide departures occurred on piano and electric guitar in Pro Strong and Basic. The 10.615-cent step in the 125–300 ms interval occurred on tremolo violin. The largest step immediately after the stop was 15.124 cents on piano. These issues were already present in dev3. This small test did not reproduce the candidate-specific change at handoff.

[Additional source schedule](plateau/plan.csv) · [Three builds](plateau/builds.csv) · [Stream digests](plateau/streams.csv) · [Time windows](plateau/summary.csv) · [Endpoint scores](plateau/holds.csv) · [Callback archive](plateau/callbacks.npz)

[Changed observations](plateau/changes.csv)
