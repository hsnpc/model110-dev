# Recorded tuning and settling

[Report](../README.md) · [Interactive traces](../index.html) · [Every case](cases.csv) · [All 107 previous departures](departure-ledger.csv) · [Gains and losses](gains-losses.csv)

## Protocol

The main panel includes 96 recordings, 12 in each of eight families. Each has slow, quick, paused, reversed and through-beat changes. Every change is rendered in Standard, Pro Strong and Basic. This produces 1,440 tuning trials. Two further control paths on these recordings and the seven paths of 36 generated carriers bring the complete capture to 2,772 streams. The turns are imposed by signal processing. A recording can supply many correlated observations. This panel cannot give an incidence rate per real-world tuning session.

The historic reference combines the frozen control of an unmodified recording with its known imposed movement. This reduces the effect of natural pitch drift. Real recordings retain vibrato, decay and other changes, so the reference is an approximation. Nominal equal temperament is never used as a required endpoint for a tuning move.

- Compare native callback times from 100 through 600 ms after the imposed turn ends. The strict tolerance is the smaller of one cent and one quarter of the absolute change. A half-cent adjustment therefore has a 0.125-cent tolerance.
- Arrival requires three consecutive supported readings inside the tolerance. A departure requires three consecutive valid readings outside it after arrival. The denominator for the departure rate requires enough valid samples for this check. Missing output is measured separately. A departure is a loss of close agreement and may still be the correct note.
- A strict hold requires at least 90% of the scheduled readings inside the tolerance and all final three inside. The 1-cent and 5-cent columns use the same rule with a fixed band. These counts use all 1,440 trials. Terminal agreement checks only the final three readings.
- [Fixed timing](fixed-time.csv) uses the dev5 arrival callback for both arms. [Handoffs](handoffs.csv) follow returns at the end of a correction. A step can follow a real pitch change. Read raw step size with the contemporaneous movement of the reference.

## Paired results

| Recorded measure | Dev5 | Dev6 | Newly lost successes |
| --- | ---: | ---: | ---: |
| Strict arrivals | 856 | 856 | 0 |
| Enough follow-up | 811 | 811 | 0 |
| Strict departures | 107 | 102 | 0 new departures |
| Runs beyond 1 cent after arrival | 55 | 50 | 0 new runs |
| Runs beyond 5 cents after arrival | 8 | 5 | 0 new runs |
| Final three inside | 739 | 742 | 0 |
| Strict holds | 237 | 242 | 0 |
| Holds within 1 cent | 489 | 494 | 0 |
| Holds within 5 cents | 879 | 879 | 0 |

The departure rate fell from 13.19% to 12.58% of the 811 eligible trials. Five fewer departures represent a 4.67% reduction in the count. Four arrivals were earlier and none were later. Departures without final agreement fell from 54 to 51. Applying the original arrival clock gives the same five avoided departures. Among the 144 changed pitch samples, 138 moved closer to the paired reference and six moved farther away. Tracked state, targets and the measured phase fields did not change.

| Family | Trials | Eligible | Dev5 departures | Dev6 departures |
| --- | ---: | ---: | ---: | ---: |
| Bowed strings | 180 | 69 | 13 | 13 |
| Brass | 180 | 110 | 22 | 19 |
| Free reeds | 180 | 113 | 23 | 22 |
| Organ | 180 | 128 | 3 | 3 |
| Piano | 180 | 114 | 2 | 2 |
| Pitched percussion | 180 | 33 | 0 | 0 |
| Plucked strings | 180 | 103 | 8 | 8 |
| Woodwinds | 180 | 141 | 36 | 35 |

Three of the five avoided departures use one muted trumpet recording with a downward five-cent turn through beating. The other two are a quick upward ten-cent chromatic harmonica turn and a slow downward ten-cent soprano saxophone turn, both in Standard. The three avoided runs beyond five cents are a different finding on the slow alto recorder adjustment. Those runs still crossed the strict threshold. The remaining five large departures consist of three reversed movements on the alto recorder and two paused movements on high violin. The 102 remaining strict departures come from 28 original recordings and 51 distinct recording and trajectory pairs. See the [per-recording ledger](by-recording.csv) to avoid counting the three modes as independent performances.

## Evidence limitations

A guide computed from each engine's own unmodified control gives 106 to 101 departures. Using the local spectral estimate instead, the raw counts rise from 153 of 315 to 156 of 318. All three extra departures occur on one chromatic harmonica recording where the new result first became eligible. On the 315 common trials the count is 153 in both arms, with no paired changes. This second measurement does not independently establish the five-case gain.

At the dev5 peak departure positions the local partial comparison was within one cent in 23 trials, between one and five cents in 40, above five cents in 18, and inconclusive in 26. The three avoided trumpet cases lacked sufficient independent partial evidence at that instant. Use [peaks.csv](peaks.csv) and [orders.csv](orders.csv) to review each of the 107 cases. A benchmark departure can reflect natural drift or uncertainty in the guide.

## Opposite direction and release

[Mirrored turns](reflection-summary.csv) reverse the imposed movement while preserving the input conditions. Both versions had 854 arrivals, 818 eligible trials and 178 departures. The result limits how far the improvement can be generalized across directions. The separate 540 generated turns kept 531 arrivals and one departure among 523 eligible trials.

Of 57 changed runs, 15 had no later callback on the original clock. Six returns relative to the moving reference exceeded a cent on the alto recorder. None exceeded five cents. The comparison separates [the remaining original audio](tail-checks.csv) from [modeled continuation](continuations.csv). That distinction matters because the muted trumpet excerpt ends while the correction is active.

The continuation uses a harmonic fit to the last 36 ms of the recorded waveform. It repeats five tuning paths in three modes with five possible continuations. On the 75 joins, dev5 took a first step between +1.39 and +2.34 cents. The corresponding dev6 range was −0.11 to +0.51 cent. Steps above one cent across the measurement region fell from 255 to 90. The model reuses one source. It cannot show how a live instrument actually finishes the note.

## Additional isolation checks

The [bass controls](bass.csv) cover 216 settings including a split in partial motion and a deep level dip. A separate [harmonic swell test](swells.csv) covers 144 settings. Neither set changed any reading. Six conditional builds were also compared on 68 altered original streams. The [rule-by-rule results](branches.csv) show that removing the second and third partial support check restores the 20 original dev5 beat discrepancies. The 48 changed long-panel streams are split across the remaining rules, with overlapping effects. Disabling a follow-up rule can alter a run without returning it to the earlier version.
