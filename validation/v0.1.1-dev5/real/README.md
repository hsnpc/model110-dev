# Recorded settling and partial weighting

Each of 96 instrument recordings was rendered with five pitch movements and three sensitivity profiles. Each instrument family provides 12 sources. The 36 generated signals supply 540 movements with known pitch and share the same procedure. Across both sets, 792 matched no-turn controls bring the total to 2,772 streams. [Replay instructions](../../../tests/v0.1.1-dev5/real/README.md)

Before engine development, the audit reproduced the reference manifest and dev4 movement results. These recordings are diagnostic sources used during development. Before the partial balancing changes, a temporary observer replayed all 2,772 streams and verified the original public output digests while collecting per-order phase, amplitude, confidence, velocity and continuity evidence for the pilot. A separate filter observer checks the 110 recorded departures and their 73 distinct controls.

## Historical comparison

A strict confirmation requires three consecutive usable readings within one quarter of the imposed turn, capped at one cent. The follow-up denominator includes arrivals with at least three more consecutive usable readings. A departure requires three consecutive usable misses. A hold requires occupancy of at least 90% and all final three readings in range. Measurements are taken 100–600 ms after each stop.

| Recorded measure | Dev4 | Dev5 |
|---|---:|---:|
| First confirmations | 856 | 856 |
| Evaluable follow-ups | 811 | 811 |
| Strict departures | 110 | 107 |
| Three misses beyond 1 cent | 58 | 55 |
| Three misses beyond 5 cents | 9 | 8 |
| Departures without terminal recovery | 56 | 54 |
| Last three readings in strict range | 739 | 739 |
| Historical strict holds | 237 | 237 |
| Historical one-cent holds | 489 | 489 |
| Historical five-cent holds | 877 | 879 |

All three strict improvements came from one E1 felt upright on the −10 cent trajectory through an amplitude valley. Standard reached its final uninterrupted confirmation at 359 ms instead of 573 ms. Basic and Pro Strong still missed the final three. Both stopped counting as departures because they avoided three consecutive misses after arrival. This explains why fewer departures lack recovery while the overall terminal count stays flat.

In Standard, E4 button accordion gained a five-cent hold on a −5 cent turn. Two readings moved 0.9 cent each toward the paired guide. The maximum paired error fell from 5.59 to 5.13 cents. The original run beyond five cents disappeared but the strict departure remains. A second new five-cent hold was on G1 harp under Pro Strong.

[Family summary](summary.csv) · [All movement scores](cases.csv) · [Changes](deltas.csv) · [Dev4 follow-up clock](fixed-time.csv)

## Relative motion and competing guides

The 110 original departures cover 31 recordings and 55 recording/trajectory pairs. At all 110 third consecutive misses the public reading matched the ordinary filter. In 105 cases all three misses matched. At first confirmation and peak, 79 movements had both an ordinary-filter reading and an independent same-order estimate. Of these, 56 differed from that estimate by over one cent in relative movement and 53 of those already differed by over one cent at the fused measurement. These are two-position comparisons. They do not prove which stage caused an error.

On 23 of the 110 original trials the public pitch moved within one cent of the independent estimate. Another 41 differed by more than one cent through five cents, and 18 by more than five cents. The remaining 28 trials lacked a supported estimate. This relative change between two times differs from the consecutive misses against the frozen paired guide.

Using two centered offline widths, 68 trials had partial support both at the dev4 timestamps and one hop earlier. In 15 the estimated movement shifted by over two cents. In eight it reversed sign with both estimates larger than one cent in magnitude. Six of these were the same alto recorder across two paths and three profiles. Its slow turn gave +7.20 cents at zero lag and −4.85 one callback earlier. The other two were an oboe. At two and three callbacks earlier, respectively, 29 of 74 and 35 of 67 shifted by over two cents. Fourteen reversed direction at each of these lags. We retained the original clock for all historical decisions. Some cases remain sensitive to analysis delay or movement in the reference itself.

[Independent orders](orders.csv) · [Peaks and lagged guides](peaks.csv) · [Temporary filter observer](observer.csv)

## Local changes

The movement panel changed 52 pitch readings over 18 streams from four recordings. Four readings were in the first 100 ms and 48 in the historical interval. Every changed reading moved closer to the source-spectrum estimate. Absolute error against the frozen guide improved on 37 and worsened on 15. Thirteen of the latter came from E1 piano and two from pizzicato double bass. No individual increase exceeded 0.340 cent. Over the changed early intervals the paired absolute-error sum fell by 2.24 cents. The changes within the historical interval lowered the sum by 13.22 cents.

The ordinary bass tracker can still drift when a strong root disagrees with the upper series. On Standard G1 harp the slow trajectory showed an 8.71 cent fall between the old confirmation and its worst paired error, versus a 0.11 cent rise in the matched orders. That movement remains unchanged after tightening the partial criteria. The first candidate reduced the fall by 0.90 cent at the expense of a larger reverse step. All ten retained harp adjustments moved closer to both guides.

At the ends of 19 runs of changed readings we inspected up to four subsequent callbacks. The largest reverse movement was 0.86 cent. The first candidate also changed four G1 harp readings preceding much larger changes. The final revision leaves those positions alone. The 0.90 cent cap applies to the added adjustment. It cannot bound the motion of the underlying tracker.

The [71 adjacent steps](intervals-steps.csv) with a changed endpoint included 19 entries, 33 within-run steps and 19 returns. The largest entry rose from 1.54 to 2.44 cents and the largest immediate return rose from 0.49 to 0.86 cent. The sum of absolute step sizes increased from 16.38 to 24.77 cents. Both builds had one step over one cent at the same position and none above five. The increased small steps remain a tradeoff in the reported pitch, even though the separate harmonic phase fields stayed identical.

[Changed frames](frames.csv) · [Timing by interval](intervals.csv) · [Return checks](handoffs.csv) · [Public stream digests](streams.csv) · [Isolated changes](ablation.csv)

## Why the adjustments are bounded

The ordinary note selector, pitch history, phase bank and detection gates keep their observations. The partial adjustment changes a currently tracked output only when a registered partial conflict is independently supported. It is capped at 0.90 cent per callback, has no persistent offset and works for either tuning direction.

- Below three cycles per analysis hop, a weak 1f plus strong 2f can pull against four coherent upper tracks. The weak-root check requires all four 5f–8f tracks at their crests, with stretch removed. It also requires ongoing velocity against them, a close candidate and sustained support. The other bass check concerns an unstable but confident 1f separated by over eight cents. It requires all four upper tracks to agree on direction, with at least three crests, and rejects hard attacks. It also requires a 1f crest, weak 2f and less than three cents between candidate and filtered output.
- Above five cycles per hop, the correction can favor the root when it is clearly resolved at two PCM times. A candidate and root phase must agree against a coherent opposing 4f–6f group. The root must remain on crest and the filter must be moving away from the candidate. The estimates need to agree within half a cent across the two windows. The latest estimate must agree with the candidate within two cents. Level checks reject an abrupt collapse or surge. A broader pilot rule based on upper-group agreement delayed some confirmations and was discarded.
- All three checks act only on the automatic chromatic microphone route. Missing agreement leaves the rest of the production tracker in charge. A threshold in this correction path cannot by itself reject a note.

## Cross-checks on the original panel

The 811 dev4 confirmation times yield 10,742 valid paired follow-up readings in both versions. The number of strict misses fell from 1,058 to 1,046. At one cent they fell from 559 to 547 and at five cents from 77 to 71. No historical first confirmation time changed. The number of strict terminal hits among those 811 trajectories remained 700.

Each build's own dry controls gave 109 to 106 departures and 879 to 881 five-cent holds. The source spectrum provided fewer eligible movements, 315, of which 153 departed in both builds. The number of readings beyond five cents in this comparison fell from 5,519 to 5,515. These measures have different denominators. Spectral motion can include natural fluctuations and beating, and the dry reference can carry its own tracking errors.

The generated movements remained identical, with one departure in 523 eligible follow-ups. All 792 no-turn controls retained their dev4 output. For all 2,772 streams all public columns except pitch retained their dev4 values in the historical driver. The expiry-only intermediate build reproduced the complete dev4 manifest. The partial-only intermediate build reproduced the final dev5 manifest. This isolates the observed historical change to the partial weighting as tested here. It says nothing about the incidence of expiry on panels designed to provoke it.

Of the four affected source recordings, all were assigned a negative net turn in the historical roster. Thirty-six changed readings moved up relative to dev4 and 16 moved down. The negative assignments on the first candidate motivated a separate reversal of every imposed turn. The final criteria were fixed before the mirrored dev5 run.

## Reflected movement

The mirrored schedule kept the source files, note offsets, reference settings, amplitude contours, onset positions and render rates. It negated every commanded pitch excursion. The 576 repeated dry controls had matching waveforms and outputs. Treat these as a separate comparison on known recordings. The same profile and amplitude assignments can have different interactions with a recording after the sign changes.

| Mirrored recorded measure | Dev4 | Dev5 |
|---|---:|---:|
| Movements | 1,440 | 1,440 |
| First motion confirmed | 949 | 949 |
| Midpoint confirmed | 885 | 885 |
| First strict confirmations | 854 | 854 |
| Evaluable follow-ups | 818 | 818 |
| Strict departures | 178 | 178 |
| Three misses beyond 1 cent | 90 | 90 |
| Three misses beyond 5 cents | 17 | 17 |
| Departures without terminal recovery | 124 | 124 |
| Terminal hits | 685 | 685 |
| Strict holds | 212 | 212 |
| One-cent holds | 507 | 507 |
| Five-cent holds | 861 | 861 |

Each of the three arrival measures retained its dev4 trial identities and exact times. The 178 departures span 38 recordings and 88 recording/trajectory pairs. Of 409 eligible upward turns, 100 departed. Of 409 eligible downward turns, 78 departed. The recordings differ between groups. This comparison alone cannot establish a direction bias. Of the 17 large departures, ten came from tuba or muted trumpet and seven from tremolo string ensembles or double bass. This set exposes more instability than the historical roster and no reduction in departure counts.

Only five individual readings changed, each on a +10 cent trajectory. The G1 harp moved by 0.51 and 0.60 cent. A soprano saxophone on a reversal moved by two cents in each of three profiles. Replaying the [intermediate builds](reflection-stages.csv) showed that partial weighting alone reproduced the two harp changes. The expiry-plus-entry build reproduced the three saxophone changes while the expiry-only build matched dev4. All five moved closer to both guides, reducing summed absolute error by 2.82 cents against the frozen control and 2.17 cents against the source spectrum. Among ten steps with a changed endpoint, six exceeded one cent under dev4 and none under dev5. Their total absolute size rose from 6.86 to 7.65 cents. All other published columns were identical.

[All mirrored trials](reflection.csv) · [Family and direction](reflection-summary.csv) · [Changed readings](reflection-frames.csv) · [Adjacent steps](reflection-steps.csv) · [Release checks](reflection-handoffs.csv)

## Direction on identical sources

Matching the historical and mirrored schedules by recording, path and profile gives 1,440 pairs. Both directions qualified for departure assessment in 718 pairs. The release changed no pair's eligibility.

| Measure | Dev4 rising | Dev5 rising | Dev4 falling | Dev5 falling |
|---|---:|---:|---:|---:|
| Strict confirmation in all 1,440 | 836 | 836 | 874 | 874 |
| Strict hold in all 1,440 | 186 | 186 | 263 | 263 |
| Five-cent hold in all 1,440 | 848 | 848 | 890 | 892 |
| Strict departure in 718 paired follow-ups | 108 | 108 | 110 | 107 |
| Three misses beyond 1 cent in 718 | 49 | 49 | 53 | 50 |
| Three misses beyond 5 cents in 718 | 3 | 3 | 8 | 8 |

The closely matched strict departure totals on this subset coexist with different failure cases. Dev5 departed on both signs in 26 pairs, on the rise only in 82, on the fall only in 81 and on neither in 529. Upward strict holds are less frequent than downward holds overall. The largest gaps occur in piano (6 vs 30) and plucked instruments (7 vs 31). Woodwind shows the opposite pattern (54 vs 36). Each family has 180 pairs. This discrepancy predates the current changes, remains unresolved and suggests comparing failures before as well as after arrival. Three profiles of a single recording are repeated observations.

[Paired directions by family](directions.csv) · [Individual pairs](direction-pairs.csv)

## Companion swells and fading bass

The [216 weak-bass trials](bass.csv) retained the exact dev4 stream hashes. All 12,756 scheduled readings were voiced. During stationary tests none of the 3,189 readings exceeded five cents. Turns with and without overlapping 2f components and a dip still had 320 readings beyond five cents in total. The longer one- and five-cent holds remained at 170 and 201 of 216. These synthetic holds require every reading in a full second to be in range.

The [144 steady-pitch companion trials](split.csv) retained the exact dev4 stream hashes after narrowing the partial criteria. The original 300–1,660 ms interval had 8,138 voiced readings from 8,214 scheduled. In the [extended interval](split-extended.csv) through the last callback, both builds had 8,699 voiced readings of 8,802, with 1,707 over one cent and 1,104 over five cents from the main tone. Counts of adjacent steps over one and five cents remained 448 and 105. The [first candidate](pilot/README.md) added six readings over one cent at the end of one constructed signal across three profiles and was rejected.

Large residual errors concentrate on a nearly absent fundamental with a strong second partial and a second component near it. The 48 trials of this type accounted for all 103 unvoiced readings in the extended window and all 135 voiced readings beyond 50 cents. The upper series is stable in these tests. The 1f amplitude is 0.4% of the main 2f, which makes fundamental recovery difficult. Of the 135 errors larger than 50 cents, 114 readings fell within 50 cents of twice the main frequency and 21 near three times that frequency. Both versions still require work here.

[Paired totals](totals.csv)
