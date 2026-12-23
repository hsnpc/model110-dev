# Additional recorded turns

[Overall results](../README.md) · [Replay](../../../tests/v0.1.1-dev5/README.md) · [Long recorded comparison](../real/README.md)

## Two rosters of 64 recordings

Each roster includes eight recordings from each of the eight instrument families. Each recording contributes a dry control, a turn, a modified control and a modified turn in each of three settings. The modified input either stops a vibrato or adds a deep amplitude dip. A4 includes 390, 440, 442 and 490 Hz and intermediate continuous draws. Turn sizes include both signs of 0.25, 0.5, 1, 2, 3, 5, 10 and 20 cents. The fresh roster has 64 distinct source digests. Of these, 48 were outside the historical usage list for this draw. Free reed and organ had limited pools. The other 16 come from earlier sources with new trajectories. The broad bank already contains these recordings.

Each pair of plan halves produces 384 movements and 384 controls. The additional one- and two-second follow-ups select subsets with enough audio left. Their rows overlap. Counts below refer to imposed motion with a fixed unturned control. A strict arrival needs three consecutive in-range observations. The tolerance is the smaller of one cent and 25% of the commanded movement. Missing readings, unsupported references and deviations beyond 50 cents are tabulated separately. Missing readings also count against holds. A hold needs 90% occupancy and the last three hits.

| Roster | Follow-up end | Movements | Strict arrivals | Evaluable | Strict exits | Over 1 cent | Over 5 cents | One-cent holds | Five-cent holds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| New | 0.5 s | 384 | 199 | 192 | 20 | 13 | 1 | 163 | 255 |
| New | 1 s | 192 | 122 | 121 | 35 | 26 | 5 | 74 | 129 |
| New | 2 s | 96 | 63 | 63 | 18 | 13 | 0 | 35 | 52 |
| Previous | 0.5 s | 384 | 164 | 147 | 19 | 11 | 0 | 114 | 217 |
| Previous | 1 s | 192 | 95 | 95 | 30 | 19 | 7 | 53 | 88 |
| Previous | 2 s | 96 | 52 | 52 | 16 | 15 | 4 | 40 | 47 |

Dev4 and dev5 have the same counts and identical fixed-control arrival times at each horizon. Midpoint confirmation times are unchanged too. The [earlier candidate](pilot/arrival.csv) delayed a +2-cent accordion turn from 814.3 to 862.0 ms on the previous roster. The final version matches all 768 of the previous roster's output streams exactly. It also matches all 384 streams of the fresh confirmation half.

In the other half of the new roster 21 readings changed on flute and diatonic harmonica, across 12 modified streams. Over both halves, opposing steps over five cents fell from 36 to 34 and the count of step errors over five cents stayed at 130. Mean absolute error around the stop went from 3.7031 to 3.7022 cents over 3,392 shared readings. No held-out arrival or departure improvement is established here.

[Aggregates](pools.csv) · [Changed stream counts](edited.csv) · [From −120 to +125 ms](release.csv) · [New first half](new-baseline/summary.csv) · [New second half](new-confirm/summary.csv) · [Previous first half](prior-baseline/summary.csv) · [Previous second half](prior-confirm/summary.csv)

## Eight sustained releases

The [plateau trial](plateau/summary.csv) compares the same 48 inputs from the previous version. There are 24 shaped releases and 24 paired dry controls. All dev4 digests agree with the archive. The expiry-only stage leaves the dev4 outputs unchanged. In the combined engine, nine readings on three profiles of one harmonica changed. The measured mean absolute error in the first 125 ms fell from 8.970 to 8.913 cents. All 18 arrivals, 17 eligible follow-ups, four departures, ten one-cent holds and 16 five-cent holds remained. [Changes](plateau/changes.csv) · [Hold scores](plateau/holds.csv)

## Historical vibrato and beating roster

The old [2,646 streams](historical/streams.csv.gz) use 147 recordings, six trajectories and three profiles. The 86-source frozen half has no changes. On the 61-source reed extension one harmonica waveform has [one changed reading per mode](historical/changes.csv). The new readings each move two cents closer to the instantaneous guide. [Confirmation times, holds and re-exits](historical/comparison.csv) were unchanged. [Vibrato center](historical/center-summary.csv) and [amplitude minima](historical/minimum-summary.csv) endpoints also show no change. The earlier minima still include eight trials with an excursion across the two groups.
