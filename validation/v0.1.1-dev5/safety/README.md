# MONO guard comparisons

The [replay guide](../../../tests/v0.1.1-dev5/safety/README.md) covers the inputs, metrics and commands. The [reference check](baseline.csv) verifies the original dev4 captures used for the comparison. The new paired tests use a deliberately difficult sample of six generated signals corresponding to 16 observed dev4 release points. Their carriers range from 245 to 1,635 Hz. Repeated profiles and variants are correlated.

## Overview

The [seven historical motion panels](motion/identity.csv) contain 6,939 streams. In total, 23 outputs differed. These were 18 long recordings under imposed adjustment, four fixed-pair sweeps and one unequal-source stationary case. All 360 shape trials and 546 synthetic controls matched. The 245 [metric differences](motion/changes.csv) include the same observations repeated under several scoring conventions.

The long recorded group uses 1,440 movements, with a dry reference available in 1,183. Under the historical rule later departures fell from 110 to 107 and five-cent holds rose from 877 to 879. Strict arrivals stayed at 856, strict holds at 237 and one-cent holds at 489. The legacy reference is the basis for the 110 departures. The later fixed and own reference variants instead show 109 to 106. Endpoint error under the historical reference fell on 13 movements but rose on five. Error relative to the independent spectral estimate fell on all 18. See the [recorded settling analysis](../real/README.md) for the individual instruments.

[Native build and capture checks](host.csv) · [Changed streams](motion/changed-streams.csv) · [Motion summaries](motion/overview.csv) · [Every subgroup](motion/paired.csv) · [Host builds](motion/cores.csv)

## A second adjustment after a one-second pause

After a one-second rest the new ramp takes one second. The movement is zero in 16 trials and ±0.25 or ±1 cent in the other 64. The 80 trials contain 30 distinct audio inputs. Every scheduled reading was present. Only the published MONO frequency and cents changed.

| Outcome | Dev4 | Dev5 |
|---|---:|---:|
| Continuous one-cent holds in the last 500 ms of the evaluation | 71 | 80 |
| Continuous quarter-cent holds in the same interval | 47 | 56 |
| Half the imposed movement confirmed against the stationary replay | 34/64 | 43/64 |
| Half confirmed while the ramp was still in progress or at its end | 0/64 | 12/64 |
| Half confirmed for a 0.25-cent movement | 5/32 | 11/32 |
| Half confirmed for a one-cent movement | 29/32 | 32/32 |
| Mean absolute error during the ramp interval, in cents | 0.376 | 0.192 |
| Mean absolute error in the endpoint window, in cents | 0.333 | 0.171 |

The nine new holds at each tolerance and all improvements in midpoint timing came from signal 15. Three common midpoint confirmations arrived sooner and none later. An absolute tolerance can count a perfectly stationary output as a successful hold on a smaller movement. Of the 32 quarter-cent ramps, 21 still failed to confirm half of the separately imposed change. The endpoint comparison with paired unturned controls became slightly worse in two trials, both signal 15 in the negative quarter-cent direction under Strong and Basic. Their absolute errors fell. The paired-control score is affected by changes in the unturned output itself.

[Summary by movement and mode](drift-summary.csv) · [Dev4](drift-dev4.csv) · [Dev5](drift-dev5.csv)

## An interfering tone after vibrato

The new 192 beat trials use 72 distinct inputs. A second component reaches full strength at +110 ms. Its fundamental opposes the primary at +170 or +310 ms. There are 64 no-turn controls and 128 adjustments of ±4 cents. A reading anywhere between the two components has zero range error.

Across 4,188 scheduled positions in the scored interval there were no missing observations. In both builds 34 readings were over five cents outside the component range. Within 48 ms of opposition two of 780 readings were outside by more than five cents. Both occurred on a rising turn. There were no such readings in the 260 trough positions of the zero-turn controls.

The interval contained 143 step errors exceeding five cents in each build, with the same peak of 22.83 cents. The sum of absolute step errors fell from 2,992.20 to 2,974.20 cents. Nine individual sums improved and none rose. Ninety-six full stream digests differed, but the cumulative error against the primary line during the scored interval did not change in any trial. A step also uses the reading immediately before its timestamp.

Every trial retained its hold classification. Continuous holds after the second movement totaled 171 at one cent and 192 at five cents. Against the original primary component alone, only seven trials held continuously at one cent. This illustrates how strongly a mixture can alter the meaning of a valid tuning target.

[Scores](valley-summary.csv) · [Dev4](valley-dev4.csv) · [Dev5](valley-dev5.csv)

## Historical beat tests

The [first candidate](pilot/README.md) introduced extra small movements despite passing every legacy beat score. The revised engine was replayed on all 2,640 inputs with the additional one-cent checks. Compared with dev4, 20 of the 207,120 native pitches changed across 20 streams, including seven readings on fixed mixtures. Detection state, target and harmonic outputs matched on every callback.

All original trial scores matched, including 20 missing observations and 12,419 readings over five cents outside the possible range across the 99,900 scored positions. There were 2,637 over 50 cents outside the range. Each build recorded 30 sustained excursions on 655 eligible stationary mixtures. These residual errors remain significant. Near the scheduled phase minima, all 9,054 pitches and adjacent steps matched, including 1,513 readings over five cents outside the component range.

The extra step counts below use the absolute change after subtracting movement of the component midpoint. Each pair requires two voiced callbacks. The scheduled window is 610–1,510 ms and applies to the second timestamp.

| Group and window | Pairs | Steps over one cent in dev4 | In dev5 | Steps over five cents in both |
|---|---:|---:|---:|---:|
| Fixed, scheduled | 29,966 | 2,209 | 2,209 | 425 |
| Moving, scheduled | 69,911 | 16,702 | 16,702 | 5,605 |
| Fixed, entire trace | 48,015 | 4,899 | 4,902 | 1,056 |
| Moving, entire trace | 112,057 | 24,899 | 24,902 | 8,037 |

All seven changes on fixed signals were on seed 32 with a 280.14 Hz center and unequal decay rates. On two lines the Standard shift at 420 ms grew from 0.94 to 1.74 cents. On three lines the Pro Strong and Basic steps at 491 ms grew from 0.16 to 1.06 cents. These account for all three newly counted steps. Another Standard change raised a step at 801 ms from 1.57 to 2.47 cents. The seven affected readings stayed within the physical range. All 20 changed readings on both fixed and moving mixtures moved toward the center. Multiple simultaneous components can have more than one musically reasonable target.

The full moving traces added five one-cent steps and lost two. No five-cent steps were added or removed. On the scheduled portion the fixed sum of absolute steps rose from 12,936.51 to 12,938.95 cents. The [offline limit experiment](beats/sensitivity.csv) shows why a cap alone would leave at least one added stationary step for every tested positive limit. The 0.65-cent prediction on the first candidate used a different set of adjacent steps.

[Full scores](beats/summary.csv) · [Per-stream digests](beats/streams.csv) · [Stationary mixtures](beats/stationary.csv) · [Affected steps](beats/steps.csv) · [Affected pitches](beats/deviations.csv) · [All step counts](beats/adjacent.csv)

### Repeated minima and nearby pitches

A single scheduled anchor can miss earlier or later troughs. An [additional count](beats/minima.csv) uses all local minima of the known fundamental amplitude for the 660 two- and three-line stationary mixtures. It starts 100 ms after onset. Each observation enters a given window width at most once. The count uses the second member of each adjacent pair.

| Distance to any minimum | Voiced pairs | Steps over one cent in dev4 | In dev5 | Steps over five cents in both |
|---|---:|---:|---:|---:|
| Within 24 ms | 5,764 | 438 | 438 | 89 |
| Within 48 ms | 11,074 | 835 | 837 | 162 |
| Within 72 ms | 15,503 | 1,250 | 1,252 | 234 |

Both new steps near a minimum came from the same three-line waveform under two sensitivity profiles. At 491 ms the fundamental magnitude was 49.1% of the sum of the individual magnitudes. It fell to 3.1% at 531.1 ms. The 1.06-cent step came 40.1 ms before that dip. The estimated frequency returned to the dev4 value at the next callback. The extra two-line step was near a crest. See [positions relative to every affected minimum](beats/nearest.csv).

A [follow-up test](neighbor.csv) shifted the four carriers implicated in the first candidate and varied phase, balance and spacing. The 192 trials used 64 new stationary mixtures. All 9,792 scheduled readings were present. Six estimates changed across two signals. The one- and five-cent step counts remained 2,173 and 641 respectively. Among 768 readings around phase opposition, three moved, one in each profile on a single 421.62 Hz signal. Their window still had 155 steps over one cent and 38 over five cents. The sum of absolute movement in these windows increased from 850.47 to 852.80 cents. All counts of out-of-range readings at one and five cents matched.

## Changes of direction

Each of the 6,354 movement and control streams matched dev4. Among 4,956 imposed movements, 1,947 reached three consecutive readings within the strict tolerance. The median arrival time on these successes was 232.896 ms. There were 151 subsequent departures and 438 strict holds. At one and five cents, 654 and 1,706 trials held respectively. Reversals and fast tuning remain difficult even though no output changed.

[Scores by family and mode](reversals/summary.csv) · [Paired trials](reversals/paired.csv) · [Stream digests](reversals/streams.csv)

## Field recordings

The [81 original traces](field-raw.csv) span three private microphone recordings of digital piano, kalimba and Chromaharp. The same 48 kHz audio ran through three profiles and nine offsets per recording. All 405,906 callback rows matched byte for byte. The 51 historical checks passed. All 13 supported Chromaharp endpoints retained the same decisions across profiles and alignments. The endpoint hold count stayed at 190 of 351. Midpoint confirmations stayed at 485 of 675 original turn trials. Earlier limitations including the incomplete adjustment on turn 20 remain documented in the [original field report](../../v0.1.1-dev3/motion/README.md). Real user recordings cannot isolate a controlled pitch command as reliably as programmed tests.

[Field results](motion/field-streams.csv) · [Field safeguards](motion/guards.csv) · [Terminal comparisons](motion/plateau-trials.csv) · [Guide timing sensitivity](motion/shifts.csv)

## Continuity and interruptions

The continuity panel includes 612 streams with 46,512 callbacks. The 63 changed readings were all on 23 slow oscillation streams. Mean absolute error in the 1,980 slow modulation readings decreased from 10.5823 to 10.5273 cents at callback time and from 9.2298 to 9.1798 cents measured against a 36 ms earlier reference. Readings over five cents fell from 1,417 to 1,398 and from 1,320 to 1,291 respectively. The 171 jumps over five cents were unchanged.

Across all scenes the post-event window had 1,097 readings over five cents in dev4 and 1,091 in dev5. All 544 missing positions and three wrong pitches were retained. The 144 interruption trials and 36 reset comparisons matched, including known differences between resetting and starting a new instance. Fast vibrato, beating, re-plucks, sustained notes, silence, note changes, pickup, fixed targets and presets retained their stream digests.

[Streams](continuity/streams.csv) · [Scores](continuity/summary.csv) · [Affected pitches](continuity/changed.csv) · [Modulation timing](continuity/modulation.csv) · [Interruption and reset controls](continuity/controls.csv)

## Short adjustments and widely detuned notes

The 738 short movements from 82 recordings kept the same values at every moving and dry reference position. Both builds reached 400 strict arrivals with median settlement time 218.1 ms. They retained 91 strict holds, 110 one-cent holds, 220 five-cent holds and 42 subsequent departures. The original Strong label in this older test uses the Basic input gate. A separate 270 early off-grid movements and their 117 dry controls also retained all stream digests.

All 2,688 off-grid travel streams including controls matched. Among 1,536 regular movements, 799 reached three strict hits, 198 held strictly and 174 departed after arrival. The median arrival time was 232.69 ms. The 384 late turns had 92 arrivals, 38 strict holds and four departures, with median arrival time 111.89 ms. The regular and late groups have different lengths and denominators.

[Short summaries](short/summary.csv) · [Every short pair](short/paired.csv) · [Earlier trials](earlier.csv) · [Fixed reference](motion/fixed-summary.csv) · [Own reference](motion/own-summary.csv)

## Additional stationary test

The [60 earlier unequal-source mixtures](mixtures.csv) include 8,100 callback positions. The 6,420 positions at or after the historical 650 ms start matched. One earlier estimate changed in the Standard A4 case with two fixed components separated by 3.85 Hz. At 524.8 ms the fundamental strength was 83.7% of the maximum combined strength at that time. The reading moved from +7.38 to +6.48 cents inside the component range. The previous callback remained at +7.87 cents and the following one at +7.12 cents. This [single adjustment](mixture-changes.csv) increased the number of steps exceeding one cent from 627 to 628 of 7,775 adjacent pairs. Steps over five cents remained at 113. No measurement changed its missing or out-of-range classification.

Another 432 sweeps cover 108 stationary pairs, amplitude changes on a single line, and motion with and without amplitude modulation. All score columns and harmonic tables matched. Four callback changes came from two stationary pairs. The 297.30 Hz signal with 4.1 Hz spacing in three profiles shifted by 0.9 cent at 1,270.7 ms, 70.8 ms before a minimum. The step was 1.15 to 1.18 cents. In the Standard 551.73 Hz pair, one step grew to 0.91 cent, 28.6 ms before a minimum. Across 6,382 adjacent pairs, the number over one cent rose from 458 to 461. All three added steps fell within the late scoring window. Steps over five cents remained at 111. Within 48 ms of a minimum, the 120 over one cent and 18 over five cents were unchanged. These are additional diagnostics outside the original set of score columns.

[Stationary sweep results](sweep-pairs.csv) · [Every changed sweep reading](sweep-changes.csv)

## Simulated strobe response

The harness runs the actual display integration at 60 and 120 Hz under direct callback delivery. Each visible band produces one update. The threshold for a speed difference is 0.000001 bars per second.

| Panel | Trials | Band updates | Changed while tracked | Changed in fallback | Largest speed delta in bars/s |
|---|---:|---:|---:|---:|---:|
| [Original beats](beat-rings.csv) | 2,640 | 2,285,580 | 0 | 0 | 0 |
| [Additional movements and mixtures](additional-rings.csv) | 464 | 651,668 | 0 | 0 | 0 |
| [Changed post-vibrato trials](transition-rings.csv) | 449 | 642,328 | 95 | 115 | 1.4533 |
| [Earlier oscillator and recording sample](affected-rings.csv) | 42 | 31,986 | 10 | 58 | 1.6602 |

All speed differences were on upper Pro rings. Basic and first-ring speeds matched. The native harmonic values did not change. The reported MONO frequency still influences untracked bands and the blend into tracked values. The 42 selected streams include 24 generated signals and 18 recordings. Their 2,850 observations contained 63 changed readings in the modulation test and three on a harmonica. The latter produced no speed changes. The additional 464 streams use 80 delayed ramps, 192 interfering tones and 192 nearby stationary cases. These are overlapping tests under controlled delivery. Device scheduling and perceived stability may differ.

[New callback changes](additional-changes.csv) · [Transition inputs](transition-inputs.csv) · [Earlier selected inputs](affected.csv)
