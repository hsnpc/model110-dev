# Recorded transfer checks for dev8

[Methods and replay](../../../tests/v0.1.1-dev8/transfer/README.md) · [Paired stream totals](coverage.csv)

Of 10,584 paired native streams, 10,561 matched byte for byte. The 23 differences involve 48 ocarina vibrato readings and three recorder readings. The separate post-hoc level checks also matched across all 144 pairs.

These checks use recorded timbres with imposed pitch changes, envelope changes and beating. The primary departure count uses a separate set of paths and eligibility rules. Counts here include repeats at different settings. Replaying a source in Basic, Pro Strong and Standard creates three trials with correlated outcomes.

## Ocarina vibrato and chromatic harmonica

The nine original callback alignments reproduce the archived dev6 and dev7 measurements exactly. Another 18 alignments per rate cover the gaps between those starts. The [alignment checks](crest-summary.csv) compare against the same time-mapped dev6 dry control with a 17-cent vibrato added. Each count below represents callbacks during vibrato alone.

| Ocarina metric | Alignments | dev6 | dev7 | dev8 |
| --- | --- | ---: | ---: | ---: |
| Instantaneous error above 5 cents | Original 9 | 1,503 / 1,755 | 1,511 / 1,755 | 1,503 / 1,755 |
| Instantaneous error above 5 cents | Additional 18 | 3,030 / 3,513 | 3,052 / 3,513 | 3,030 / 3,513 |
| Absolute pitch step above 5 cents | Original 9 | 108 | 117 | 108 |
| Absolute pitch step above 5 cents | Additional 18 | 211 | 229 | 211 |
| Step error above 5 cents | Original 9 | 466 | 463 | 466 |
| Step error above 5 cents | Additional 18 | 914 | 905 | 914 |
| Mean distance from the vibrato center in cents | Original 9 | 6.171 | 6.196 | 6.171 |
| Mean distance from the vibrato center in cents | Additional 18 | 5.990 | 6.024 | 5.990 |

[All 48 pitch readings](crest-changes.csv) that changed from dev7 to dev8 return to their dev6 values. All affected streams use 44.1 kHz. They cover seven original and 13 additional combinations of settings and start offsets. The [stream hashes](crest-hashes.csv.gz) match dev7 throughout 48 kHz, the ocarina turn and vibrato with turn, and the chromatic harmonica across all paths. This retains three dev7 ocarina turn readings that differ from dev6.

The harmonica test here uses an A4 reference of 415 Hz, detuning of −23.1 cents, a −10-cent reversal and the microphone gain model. The [separate safety test](../safety/README.md) uses the same original recording at A4 = 440 Hz, a different reversal and direct input. Results on one trajectory do not predict the other.

The dev8 output is closer to the vibrato center on average and makes fewer large jumps. A tuner that smooths vibrato will generally lag its instantaneous trajectory. Subtracting the reference movement increases the count of step errors by 3 and 9. In the [timing sweep](crest-delay-summary.csv) the small advantage in mean absolute error reverses when the reference is sampled one hop earlier, about 24 ms. These findings establish recovery of the original ocarina metric. They leave an accuracy tradeoff between smoothing and following rapid modulation.

## More harp and ocarina sources

The [22 additional recordings](sources/plan.csv) use 44 schedules, each with two controls for modulation, a dry path and three turning paths. The [whole panel](sources/summary.csv) includes six paths across all three settings for each schedule. The reversal travels first to −72% of its signed amplitude and then to 100%. The imposed shift in successive legs of a 40-cent case can therefore span 68.8 cents.

[Per-stream coverage](sources/turn-coverage.csv) keeps failures even where the matched control is silent. Dev7 and dev8 matched byte for byte on all 792 streams. The following figures use the plain turn in both schedules across all three settings. The offline guide requires evidence from multiple harmonics of the source recording. It is a diagnostic estimate with gaps, especially on nearly sinusoidal tails.

| Source group | Turns | Callbacks | Blank | Blank with spectral support | Over 50 cents from grid plus turn | Strict arrivals | 5-cent holds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Harp | 84 | 2,730 | 1,183 | 673 | 33 | 16 | 24 |
| Ocarina | 48 | 1,560 | 0 | 0 | 57 | 44 | 45 |

Three existing limits deserve follow-up.

- The F2 harp excerpt produced no pitch at any of the 195 measured positions across six plain turns. The offline estimate was available throughout. This source is quiet. Its catalog peak is −36.51 dBFS even before the replay gain.
- The five high harp excerpts from D6 through D7 had 707 blank positions among 975. Offline support was present on 201 of those blanks. In the final 295 ms all 375 positions were blank, including 60 with support. Late silence alone cannot establish a missed note.
- Large reversals can leave the estimate near the first leg. After a positive 40-cent G3 harp turn the last Standard reading was −24.76 cents against an estimated +32.28 cents. After a negative 40-cent E6 ocarina turn the last Standard reading was +22.86 cents against −40.14 cents. All three settings showed a similar stall on that ocarina turn. The observed errors are consistent with lag across the reversal.

## Post-hoc input level diagnostic

The [gain sweep](levels/summary.csv) repeats eight problem excerpts after the main assessment. It is intentionally selective. The [144 trials per engine](levels/streams.csv) include 48 repeated controls and 96 level changes. The input peak times the maximum microphone gain stayed below 0.681 full scale. The higher gain for E6 was capped at about +15.76 dB. Every public stream matched between engines. The instrumented dev8 build also matched each original dev8 stream byte for byte.

| Blank readings | Original | +12 dB | +24 dB |
| --- | ---: | ---: | ---: |
| F2 harp, 195 positions | 195 | 96 | 0 |
| D6 through D7 harp, 975 positions | 707 | 319 | 162 |
| Same high harp with offline support, 387 positions | 201 | 99 | 59 |

The [dev8 decision trace](levels/gates.csv.gz) recorded where each missing estimate stopped.

- At F2, 75 callbacks fell below the adaptive microphone RMS threshold, 60 returned during initial noise estimation and 60 reached the pitch tracker without a valid candidate. At +12 dB the first schedule recovered all 99 callbacks. On the other schedule 33 remained in noise estimation and 63 lacked candidates. The schedules also differ in reference pitch, direction, detuning and starting position.
- On D6 through D7, 649 of the 707 missing estimates fell below the RMS threshold. These include all 375 late blanks. Another 51 returned during noise estimation, four returned with weak sustain, one had no candidate and two received no voiced decision despite candidates. Among the 201 missing readings with offline support, 146 fell below the RMS threshold. A louder input recovered many quiet estimates. Four newly tracked B6 readings at +24 dB differ from the offline trajectory by more than 50 cents near the end of the excerpt. The offline estimate is uncertain on such tails.
- The number of nominal errors above 50 cents stayed at 33 for G3 harp and 57 for E6 ocarina. The G3 errors shifted between settings. Standard recovered to +30.00 cents by the last sample at +12 dB. The E6 estimate stayed near +22.86 cents across all levels and settings against the estimated −40.14 cents.

These findings suggest testing separate changes to weak attacks, decay and direction reversals. Overtone rejection would need independent verification after any threshold change.

## Additional recorder sources

The [recorder comparison](recorders/summary.csv) uses 20 bass and 14 alto recorder clips. The main endpoint criterion follows the dev7 dry pitch mapped to the moving source. It uses the corresponding envelope-dip control when that shape is present. This comparison has 510 moving trials, 204 controls and 714 paired streams. The independent harmonic guide supports the final three readings in only 162 trials. Conclusions about sustained pitch use the matched controls and should be read with that limitation.

[Three readings changed](recorders/changes.csv) on two alto recorder reversals. On the C5 clip in Standard mode at 276.7 ms after the turn, absolute error against the fixed control increased from 0.294 to 1.006 cents. Against the harmonic guide it fell from 1.935 to 1.223 cents. On the E5 clip both Basic and Pro Strong reduce error by 0.615 cent against both guides at 190.4 ms. None of the changes affected arrival time, follow-up, departure or terminal classification. Both builds have 360 strict arrivals, 85 departures in 340 eligible trials, 248 terminal matches and 58 strict holds under the fixed guide. Every bass recorder stream was identical.

## Mirrored motion and scheduled turns

[Mirroring the direction](mirrored-summary.csv) of all five long turns on the 96 original recordings gives 1,440 movements and 576 controls. All 2,016 paired stream digests match, including harmonic phase data. Both versions show 854 arrivals and 178 repeated departures out of 818 cases with enough follow-up. Of these 178, 90 leave by more than one cent and 17 leave by more than five cents. There are 685 trials with the final three in tolerance and 212 with a strict hold.

All 3,072 native stream pairs gave identical outputs on 282,096 callbacks. The [eight schedules](groups.csv) cover 252 unique original recordings across all eight families. Each includes two controls, one plain turn and one turn during a dip or vibrato release. The [half-second results](schedules.csv) use the same dev7 controls in each build. The strict band is one cent or a quarter of the movement, whichever is smaller.

| Schedule subset | Path | Trials | Departures / eligible | Above 5 cents | Strict holds | Final three |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| First six | Plain | 576 | 44 / 277 | 4 | 115 | 237 |
| First six | Vibrato release | 288 | 14 / 143 | 0 | 73 | 118 |
| First six | Dip | 288 | 19 / 123 | 0 | 17 | 121 |
| Last two | Plain | 192 | 9 / 97 | 0 | 50 | 90 |
| Last two | Vibrato release | 96 | 13 / 46 | 5 | 22 | 35 |
| Last two | Dip | 96 | 8 / 47 | 0 | 1 | 41 |

The [five largest returns on the last two schedules](large-returns.csv) involve two recordings. The muted trumpet measurements fall behind the control and spectral pitch. On muted horn the guides disagree. Both cases remain in the results. [Early response](response-summary.csv) includes half-movement times, while the [timing checks](clock.csv) use the same dev7 arrival callback in both versions. The three early windows share a single follow-up score.

## Historical controls

All 2,646 historical streams and 48 plateau streams match dev7 byte for byte. The [historical panel](historical/comparison.csv) spans dry input, vibrato and beating, each played with and without a turn. Its 147 schedules cover 103 recordings. One accordion clip belongs to both subsets. Near [474 local amplitude minima](historical/minimum-summary.csv) the frozen and extra reed subsets together have 1,889 paired observations, 78 of them over five cents outside the component range. Eight trials have at least three such errors in succession. The five-callback windows include 255 missing estimates and 54 coarse observations. The [plateau control](plateau/streams.csv) uses a repeat dev7 execution to check determinism.
