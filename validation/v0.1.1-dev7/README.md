# Instrument Tuner 110 · 0.1.1-dev7 validation

[Engine changes](../../docs/v0.1.1-dev7/DEVELOPMENT.md) · [Build and checks](build/README.md) · [Offline explorer](index.html) · [Reproduce](../../tests/v0.1.1-dev7/README.md)

This report compares the final portable MONO core with dev6. It also compares dev5 for the response measures that motivated this revision. The core SHA-256 starts with **08d69ba8**. The unguarded candidate identified by **aec1569c** is retained only for diagnosis. Tests use recorded instruments, digitally imposed movements, deterministic generated controls and private capture playback. Host measurements describe the native estimates before Android rendering.

## Did the response return to dev5?

Yes on the original early-reversal measure. The additional over-five-cent reading introduced in dev6 disappeared. The recovered reading belongs to a soprano saxophone. The improvement is small on the full panel. Both versions of the long-turn timing test retained the four earlier arrivals relative to dev5. See the [early intervals and shifted clocks](response/README.md) and [three-version comparison](safety/reversals/dev5-dev6-dev7.csv).

| Measurement | Dev5 | Dev6 | Dev7 |
|---|---:|---:|---:|
| Over five cents within 100 ms after a reversal stops, 15,270 paired readings | 10,472 | 10,473 | 10,472 |
| Reversal trajectories with strict arrival, of 4,956 | 1,947 | 1,948 | 1,948 |
| Median arrival for the same 1,947 reversals, ms | 232.896 | 232.896 | 232.896 |
| Five-cent holds on that panel | 1,706 | 1,706 | 1,706 |
| Shifted saxophone readings over five cents, of 228 | 184 | 205 | 184 |
| Recorded long-turn arrivals, of 1,440 | 856 | 856 | 856 |
| Median long-turn arrival on these 856, ms | 268.42 | 266.66 | 266.66 |
| Strict departures among 811 eligible long turns | 107 | 102 | 94 |
| Departures over one cent for three readings | 55 | 50 | 42 |
| Departures over five cents for three readings | 8 | 5 | 5 |
| Strict holds, of 1,440 | 237 | 242 | 242 |
| Final three readings inside the band, of 1,440 | 739 | 742 | 742 |

Reversals and long turns have separate clocks, inputs and eligibility rules. On the fixed set of 1,947 common reversal arrivals, 151 later lose agreement in every build. Among all arrivals there is one more loss in both dev6 and dev7 than in dev5, corresponding to the additional arrival.

## How much did settling improve?

The [primary recorded panel](real/README.md) had eight fewer departures, from 12.58% to 11.59% of eligible trials. This is 0.99 percentage point or 7.84% relative to dev6. There were no new departures in this panel. The eight gains came from two recordings across multiple settings. In every case one closer reading interrupted a three-reading excursion without changing terminal agreement. At four consecutive misses both builds have 77 departures. See the [sensitivity analysis](real/sensitivity.csv).

Changing the direction of the primary adjustments yielded 178 departures in 818 eligible turns in both builds. The [independent schedules](transfer/README.md) returned identical streams in 3,072 comparisons over 252 distinct source files. Their plain-turn departures remained 44 of 277 on the established schedules and nine of 97 on the additional pair. The primary gain has limited evidence of transfer to other instruments or timing offsets.

## What stayed stable and what did not?

- [Beating and response](safety/README.md) covers 2,640 historical streams and 1,152 extended streams. Dev6 and dev7 match in both. In the stationary panel, 835 of 11,074 steps within 48 ms of measured minima exceeded one cent and 162 exceeded five cents. The historical panel includes all 207,120 callbacks and all strobe channels.
- The [off-grid comparison](offgrid/README.md) found identical output for 2,688 streams on 192 sources. The [private field check](controls/field.csv) matched all 81 streams and 405,906 callbacks. [Bass and mixture controls](controls/README.md) include independent fading bass, amplitude changes and unequal components.
- In 68 [additional harp and handchime paths](safety/reversals/nearby-summary.csv), one Standard harp timing changed two readings during the move. One extra reading exceeded five cents. Arrival and post-stop scores were unchanged. The original harp errors seen in the rejected candidate are absent from the delivered build.
- A separate [vibrato sensitivity test](transfer/crest-summary.csv) found eight more five-cent excursions out of 1,755 assessed ocarina readings, from 1,503 to 1,511. This occurred at three shifted 44.1 kHz positions. The 108 vibrato-with-turn variants on harmonica and ocarina match dev6. Stationary vibrato and cancellation remain difficult. No claim of universal non-regression is supported.

## Detection across instruments

[Full instrument bank](bank/README.md) · [Family table](bank/families.csv) · [Each instrument group](bank/instrument-pairs.csv) · [Acoustic controls](bank/controls.csv)

The bank covers 3,247 clips from 2,577 source recordings grouped into 71 instruments across eight families. Each of the 69,390 paired starts retained its note label sequence and lock timing across 3,416,735 scored callbacks. Both versions produced 60,126 locks, 5,880 trials with no reading and 2,116 trials with a sustained octave error. In the C6–C8 subset there were 9,090 locks, 1,427 empty trials and 198 sustained octave errors among 10,944 starts. These outcomes overlap and do not sum to the total. The 24,693 auxiliary trials retained the same results.

Twenty streams had 27 updated frequency readings, with identical strobe tracks on all 1,421 callbacks in the changed streams. At the extended reference times all seven changed guide readings were closer. Shifting the local acoustic guide earlier by 1.5 callbacks reverses some of the apparent gains. Five muted trumpet starts had a new isolated correction of three cents, producing a local excursion of 1.69–2.96 cents. See [local evidence](bank/README.md) for coverage and timing limitations.

[Short turns](safety/short/error-summary.csv) had 7,001 → 6,995 errors above five cents on 19,115 matched callbacks. The 738 short trials retained their original 400 arrivals, 91 strict holds and 42 losses. Post-correction behavior remained unchanged on [992 limit and timing tests](safety/README.md).

## Reading this kit

Start with the [offline explorer](index.html) to inspect all 102 prior departures and two selected directions at different callback alignments. The [dev6 investigation](prestudy/README.md) records why a general clamp relaxation was rejected. The [consistency check](build/crosscheck.log) validates key counts against the trial tables and the AppOnly bytes. The archive carries numeric comparisons and scripts. Audio inputs are kept separately. Several panels share recordings, controls and settings. Summing their trial counts would overstate the independent evidence.
