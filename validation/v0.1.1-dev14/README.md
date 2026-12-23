# Instrument Tuner 110 · 0.1.1-dev14

[Explore 803 traces](index.html) · [Detection and natural direction](bank/README.md) · [Reversal and response](transfer/README.md) · [Interference](safety/README.md) · [Build](build/README.md) · [Engineering decisions](../../docs/v0.1.1-dev14/DEVELOPMENT.md)

Keep this as a development build. The largest gains are on specific low-register trajectories and a moving pair with the lower component dominant. Stable late beating improved on the two original fine-step measures. A chromatic harmonica, a low upright piano, some mixtures and vibrato releases still show regressions. Treat the gains as local until broader tests confirm them.

## Two directions of tuning

The long panel has 96 sources, 12 in each of eight families, five adjustments and three settings. The original 1,440 trials use the historical sign for each source. The other 1,440 reverse each motion. Each arm includes both positive and negative adjustments. The full bank is tested separately for detection and natural movement. These are different populations.

| Recorded trials | dev12 | dev13 | dev14 |
| --- | ---: | ---: | ---: |
| Original departures | 78 | 74 | 72 |
| Original departures beyond 1 cent without confirmed return | 19 | 16 | 15 |
| Reflected departures | 178 | 178 | 174 |
| Reflected departures beyond 1 cent without confirmed return | 70 | 70 | 66 |
| Both arms, reached tolerance | 1,710 | 1,710 | 1,712 |
| Eligible for a subsequent departure | 1,629 | 1,629 | 1,630 |
| Departures | 256 | 252 | 246 |
| Runs beyond 1 cent after arrival | 122 | 114 | 108 |
| Beyond 1 cent without confirmed return | 89 | 86 | 81 |
| Runs beyond 5 cents after arrival | 22 | 22 | 22 |
| Terminal three inside the strict band | 1,438 | 1,439 | 1,444 |
| Strict holds | 450 | 459 | 459 |
| Recordings with any departure | 44 | 43 | 43 |
| Recordings with any unresolved run beyond 1 cent | 23 | 21 | 21 |

The evaluation window is 100–600 ms after motion stops. The historical reference aligns the unshifted control to the source clock and adds the commanded pitch shift. A level dip uses the corresponding unshifted dip control. The strict tolerance is the smaller of 1 cent and one quarter of the adjustment magnitude. Arrival requires three consecutive valid readings inside this tolerance. A departure requires another three consecutive valid readings outside after arrival. A run beyond 1 cent remains unresolved if the last three readings do not confirm a strict return. A strict hold requires at least 90% of the window inside the strict band and all of the final three readings there.

Of the 81 unresolved trials, 57 ended more than 1 cent out, 18 ended within 1 cent after a late re-entry, two ended with three readings within 1 cent but outside the stricter test and four lacked full final support. The corresponding dev13 counts are 58, 22, two and four. Unresolved trials cannot be read as the count of individual last samples with an error above 1 cent.

[Outcomes by direction, family and recording](real/outcomes.csv) · [Every label or arrival-time change](real/changed-trials.csv) · [Remaining cases including synthetic trials](real/remaining.csv) · [Eligibility transitions](real/transitions.csv)

| Actual direction and result | dev12 | dev13 | dev14 |
| --- | ---: | ---: | ---: |
| Upward departures | 131 | 131 | 130 |
| Downward departures | 125 | 121 | 116 |
| Upward unresolved | 42 | 40 | 39 |
| Downward unresolved | 47 | 46 | 42 |
| Either sign departs on the 718 pairs eligible in both arms on the dev13 clock | 166 | 162 | 158 |
| Both signs depart on those pairs | 24 | 24 | 24 |
| At least one unresolved side on those pairs | 53 | 50 | 46 |

All six avoided departures survived the dev13 arrival clock. No previous arrivals, eligible trials, holds or terminal successes were lost. Across the same 21,857 post-arrival readings the strict misses fell from 2,283 to 2,262. Five terminal successes were added. Standard improved four departures and Basic improved two. Pro Strong kept its previous total. Original and reversed tests share sources. None of these counts measures independent instrument prevalence.

The changes affected a D-flat 2 piano movement, a G1 tuba and four C2 tuba movements. Only the G1 case came from the historical reserved split. The piano already ended inside the band. The two extra G1 arrivals came late and did not end inside the strict band. The new transfer reserve contains 48 further recordings. The waveform-level reports for that reserve were unchanged relative to dev13.

| Family, 360 movements each | Eligible in dev14 | Departures dev13 → dev14 | Unresolved dev13 → dev14 |
| --- | ---: | ---: | ---: |
| Bowed strings | 144 | 43 → 43 | 10 → 10 |
| Brass | 227 | 36 → 31 | 25 → 20 |
| Free reeds | 228 | 41 → 41 | 4 → 4 |
| Organ | 257 | 11 → 11 | 0 → 0 |
| Piano | 215 | 18 → 17 | 9 → 9 |
| Pitched percussion | 74 | 2 → 2 | 2 → 2 |
| Plucked strings | 210 | 27 → 27 | 13 → 13 |
| Woodwinds | 275 | 74 → 74 | 23 → 23 |

### Timing and references

On the 1,710 matched arrivals four were faster, none slower. The combined median was 262.54, 262.54 and 261.94 ms. P90 stayed at 436.73 ms. The primary matched median and P90 remained 266.66 and 453.92 ms. With the two new arrivals included they rose to 267.25 and 454.96 ms. The reflected median moved from 259.00 to 258.14 ms. The 540 synthetic trials retained 531 arrivals, one departure and zero unresolved cases. Their counts are separate.

The [reference comparison](real/control-summary.csv) uses the same audio three ways. The 50,995 commonly supported historical readings included 61 reductions and ten increases in absolute error. Replacing the old guide with untreated dev13 controls produced 250 → 244 departures and 86 → 81 unresolved cases. An independent offline spectral estimate had only 41,368 common readings and 723 complete terminal triples. Under that definition the total stayed at 334 departures and 265 unresolved. The spectral reference covered the complete final triple on just one of the five new terminal recoveries. For those five, spectral error on the 93 common readings averaged 4.561 → 4.246 cents. The reduction in control-relative losses establishes a better response to the imposed movement. Absolute acoustic settling remains uncertain.

[Shared-clock positions](real/after.csv) · [Sensitivity to minimum run length](real/sensitivity.csv) · [Cross-arm overlap](real/overlap.csv) · [Every reference comparison](real/control-check.csv) · [Changed pitch readings](real/edits.csv)

### Nine analysis origins

Each of the 252 original dev13 failures was replayed at nine offsets across one hop. Every alignment uses a matched untreated dev13 control. These controls differ from the historical reference, so the default position need not reproduce the headline count. The expanded sample is enriched for previous failures.

| Panel | Trials | Departures dev12 / dev13 / dev14 | Unresolved dev12 / dev13 / dev14 |
| --- | ---: | ---: | ---: |
| Original 74 | 666 | 254 / 255 / 253 | 76 / 74 / 73 |
| Reflected 178 | 1,602 | 535 / 535 / 513 | 268 / 268 / 244 |
| Sum | 2,268 | 789 / 790 / 766 | 344 / 342 / 317 |
| Earlier historical control set, separate | 324 | 92 / 90 / 89 | 70 / 66 / 65 |

There were no new departures or unresolved cases at these starts. All 22 avoided reflected departures came from the same C2 tuba recording. The reflected set gained 16 terminal confirmations. An unresolved case can also improve because an excursion no longer exceeds 1 cent. The nine starts represent phase and alignment sensitivity, with repeated source audio.

[Original and older starts](real/nine-summary.csv) · [Reflected starts](real/reflected-summary.csv) · [Reflected per-trial hashes](real/reflected-starts.csv) · [Muted horn, opposite one-cent changes](real/horn-summary.csv)

## Response and beats

The [extended transfer report](transfer/README.md) compares 8,856 streams per version. At 100–240 ms after reversal, opposing net readings fell from 619 to 617 of 1,399. Subtracting the matched hold reduced opposing readings from 79 to 73 of 1,395. Weak responses remained at 209 and four pairs were unsupported. The two net improvements came from a Basic chromatic harmonica and the six matched improvements from two positions on a muted horn in three settings. Confirmed matched direction by 240 ms rose from 214 to 217 of 288 pairs, with the median unchanged at 110.08 ms. Early net errors in the first 100 ms remained at 693 compared with 692 in dev12.

Across 1,152 continuous-turn events there were 513 halfway successes at 168.54 ms in all three builds. In the 100–480 ms reversal window, single backward steps above 1 and 5 cents remained at 184 and 32. Steps over 0.1 cent increased from 1,192 to 1,210 of 7,898. Consecutive retreats accumulating over 1 cent increased from 144 to 147. Those over 3 cents increased from 62 to 64, both additional traces on the chromatic harmonica.

The [9,022 interference tests](safety/README.md) restored the two late stationary counts at 0.1 cent. Wide fixed pairs measured 4,551 / 4,563 / 4,551. Fixed unisons measured 2,060 / 2,066 / 2,060. The original neighbor panel retained zero late steps over 0.1 cent. With coordinated motion and a stronger lower component, the midpoint count rose from 53 to 57 of 64, overshoots above 1 cent fell from 15 to zero, and post-stop opposing steps above 0.1 cent fell from 42 to 31. The stronger upper component still reached only two of 64.

A fixed unison introduced one extra late step over 1 cent. The later trough window added six steps over 1 cent on a single reed mixture. On the wider stress set, residual steps above 1 cent rose from 21,415 to 21,434 of 107,258 pairs and steps above 5 cents rose from 10,445 to 10,449. The recorded stationary count above 0.1 cent at minima stayed at 146 of 378, one above dev12. Small late-step recovery does not imply uniform stability at larger thresholds.

## Additional controls

All [576 motion and timbre comparisons](timbre/summary.csv) retained the same wave-by-wave output across all three builds. [216 low-register trials](controls/bass.csv) changed three readings. [144 stationary companion trials](controls/swells.csv) reduced errors above 1 cent by three but added three steps above 1 cent on the same 59.52 Hz case in three modes. The [360 weak-root and dip trials](controls/weak-summary.csv) changed nine readings across three settings in one mixture.

The [2,688 off-grid streams](offgrid/incremental.csv) had four frequency edits in 152,782 callbacks. There were no target or voicing changes. The Kawai upright at A1, A4 set to 415 Hz and a +50.3 cent initial offset, took 23.81 ms longer to reach the halfway and 1-cent landmarks during a −2 cent move with an amplitude dip. The change occurred at only one of nine starts. The [alignment comparison](offgrid/alignment-deltas.csv) repeats the three affected recordings at nine starts and two routes, using fresh same-position controls. The other changed score was a small improvement in median error on a bowed tremolo.

The [three private captures](controls/field-summary.csv) retained 623 crossings out of 675, 485 timely responses, 19 reversals and 184 terminal confirmations out of 351. Among 405,906 callbacks, 112 pitch values changed by at most 0.413 cent. The count of harmonic differences above 10 cents rose from 156,926 to 156,927. The recorded samples do not establish exact physical string or peg positions.


Across [12 older field excerpts](controls/older.csv), exactly [20 readings](controls/older-edits.csv) out of 86,171 changed in Standard mode. The greatest shift was 0.4363 cent on concert harp. The digital piano, amplified guitar and one kalimba excerpt were unchanged. Every field other than reported pitch matched. The comparisons describe changes in output without an external pitch reference.

## Full instrument bank

The [instrument bank](bank/README.md) covers 3,247 excerpts from 2,577 upstream files, 71 instrument labels and eight families. The 69,390 primary starts yielded 4,841,472 callbacks in dev14. All three builds had the same acquisition classifications and first-lock times. There were 60,126 nominal locks, 5,880 empty starts, 4,906 incorrect runs and 2,116 octave runs. The categories overlap. C6 through C8 accounted for 9,090 locks on 10,944 starts. Classifications also held on 24,693 auxiliary replays. The optical strobe channels matched on all 989 primary recaptures with a pitch difference against a baseline or the common earlier reference.

| Natural pitch movement | dev12 | dev13 | dev14 |
| --- | ---: | ---: | ---: |
| Correct, nearest, 174,253 intervals | 59,727 | 59,757 | 59,756 |
| Opposite, nearest | 61,752 | 61,782 | 61,758 |
| Flat, nearest | 52,774 | 52,714 | 52,739 |
| Correct, about 36 ms later, 175,419 intervals | 69,741 | 69,779 | 69,784 |
| Opposite, later | 52,406 | 52,469 | 52,427 |
| Flat, later | 53,272 | 53,171 | 53,208 |
| Within 1 cent on 493,614 scheduled ticks | 157,798 | 157,808 | 157,806 |
| Within 5 cents on those ticks | 322,505 | 322,506 | 322,511 |

The nearest measurement missed the two proposed natural-direction targets by six opposite readings and one correct reading. The reduction in opposite readings was accompanied by more flat readings. The direction test uses a spectral estimate of performed motion. Margins and sample alignment matter. At a 0.5-cent flat margin, the nearest opposite count increased by ten relative to dev13.

One-reading reversals above 0.1 cent fell from 142,753 to 142,589. Those above 1 cent rose from 16,499 to 16,522. Seventeen of the 23 new reversals came from one trombone D4 recording. At two offsets the new reversal response delayed the start of the older plateau tracker by two hops, about 47.6 ms. [The instrumented trace](bank/plateau.csv) shows a 10.74-cent difference from dev13 and a subsequent jump of 10.91 cents at one offset. On the additional alignment tests, ocarina and muted trumpet each had two more reversals above 1 cent. The full-bank measures include vibrato and natural decay. Use the controlled fixed-pitch tests for claims about beating.

## Verification scope

[Build and replay record](build/README.md) · [Reproduction guide](../../tests/v0.1.1-dev14/README.md)

The native host checks passed. Nineteen optional legacy fixture checks were skipped. The Android Gradle wrapper could not fetch its distribution, and this environment lacks an Android SDK. Android builds and real-device performance remain unverified.
