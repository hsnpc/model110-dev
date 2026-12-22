# Instrument Tuner 110 · 0.1.1-dev4 validation

23 December 2026 · Compared with 0.1.1-dev3 · Version code 19

[Open the offline trace viewer](index.html) · [Implementation](../../docs/v0.1.1-dev4/DEVELOPMENT.md) · [Pre-development goals](../../docs/v0.1.1-dev4/PLAN.md) · [Replay](../../tests/v0.1.1-dev4/README.md)

**The strongest result is a cleaner handoff on generated pitch motion.** The recorded improvement is smaller. All nine fewer strict departures came from the same B1 harp recording. The number of persistent errors and larger departures did not improve. This is a development build with a measurable trade-off at correction entry and an unresolved return step at expiry.

## After tuning

| Recorded long panel | Dev3 | Dev4 | Outcome |
|---|---:|---:|---|
| Strict arrivals with follow-up | 811 | 811 | Same comparison set |
| Strict departures | 119 | 110 | 14.67% → 13.56% of follow-ups, above goal of 100 |
| Three misses over 1 cent | 58 | 58 | Above goal of 45 |
| Three misses over 5 cents | 9 | 9 | No improvement |
| Departures without final recovery | 56 | 56 | No improvement |
| Strict holds over 1,440 trials | 237 | 237 | No increase |
| Holds within 1 and 5 cents | 489 and 877 | 489 and 877 | Preserved |

A recorded arrival requires three consecutive hits. To score a departure we also require at least three consecutive usable readings after confirmation. The historical window runs from 100 to 600 ms after the imposed movement. A strict hit is within one quarter of the movement, capped at one cent. A departure is a subsequent run of three misses. A historical hold requires at least 90% occupancy and the last three hits. A brief interruption can disappear while the whole-window hold score remains unchanged.

The 96 recordings cover bowed and plucked strings, piano, organ, pitched percussion, brass, woodwind and free reeds. Each has five paths and three profiles. The harp trials improved on a one-cent downward movement. Their peak error fell from 0.445 to 0.336 cent on average. Two readings still missed the quarter-cent band on each trial. An independent source-spectrum guide found the same number of departures in both versions on its smaller supported subset. The original paired guide can drift, so these counts do not define absolute physical accuracy. [All trials and alternative guides](settle/README.md)

The nine departures over five cents come from three recordings. Six are an alto recorder on two paths, two are violin with vibrato, and one is a button accordion. None of the nine ends with three good readings. The violin spectral estimate follows the recorded movement closely while the paired guide barely moves. The independent order check is inconclusive there. Select **9 over 5 cents** in the [viewer](index.html) to inspect these traces. Choose **Harp · unresolved** for the G1 case.

## At the end of vibrato

| Generated comparisons | Dev3 | Dev4 |
|---|---:|---:|
| Opposing jumps at 162 fixed release positions | 56 | 14 |
| Mean absolute error at those positions, cents | 11.382 | 6.354 |
| Opposing jumps on the whole 1,377-trial sweep | 2,350 | 2,261 |
| Uneven modulation | 625 | 569 |
| Drifting center | 753 | 738 |
| Slow modulation error, cents | 10.903 | 10.582 |
| Uninterrupted one-cent holds after vibrato, out of 729 | 687 | 692 |
| Uninterrupted five-cent holds | 724 | 726 |
| First one-cent confirmations in the first 600 ms | 724 | 727 |
| Final uninterrupted confirmations | 723 | 723 |
| Temporary one-cent departures after each build's own first confirmation | 1 | 6 |

On the 729 generated trials the continuous holds require every callback from 100 ms until just before 600 ms. First confirmation was earlier in 24 trials, newly available in three, and later in none. The final uninterrupted run confirmed sooner on 23, later on none. A check covering the first 100 ms caught a return exceeding 13 cents in a [discarded prototype](pilots/README.md). The final build stayed within 0.104 cent after confirming on that signal.

Five additional intermediate departures occurred at the eight-hop limit. Three are new arrivals on signal 15 and two are earlier arrivals on signal 139. Measuring both builds from the dev3 confirmation times yields one departure each. Measuring both from the dev4 times yields six each. The earlier arrival can mislead a player even when the later error is no worse at a shared timestamp. Mean entry error on the original sweep also increased from 4.073 to 5.080 cents. The independent 432-turn set recorded nine more individual readings beyond five cents despite identical one- and five-cent holds through two seconds. [Entry, release, stress cases and exact times](curves/README.md)

## The full recording bank

All 69,390 primary replays on 3,247 clips from 2,577 upstream sources kept the same note labels, arrival times and lock outcomes across 3,416,735 observations. The locked count stayed at 60,126. In C6–B6 it was 6,120 out of 6,966, and in C7–C8 it was 2,970 out of 3,978. Existing misses and octave errors remain. The [bank report](bank/README.md) also covers 24,693 auxiliary replays. These include level repetitions. Keep the auxiliary denominator separate.

Frequency changed on 148 callbacks from 84 primary streams over 18 recordings. The four native harmonic tracks matched in all 5,975 observations from those streams. The natural endpoints warrant caution. Among 109 observed ends of contiguous changes, steps over one cent increased from one to three. All three dev4 steps came from one B0 piano recording. None exceeded five cents. These are returns to a shared trace and do not identify a physical stop. The exploratory piano fit and the older bass guide give mixed results. A universal gain in settled accuracy has not been demonstrated.

## Other checks

- [Original movement and field checks](motion/README.md) include 6,939 streams. All 2,688 off-grid streams and all 405,906 callbacks from three user recordings retained their outputs. No fixed chromatic grid is assumed in the engine changes.
- [Expanding the recorded panel](holdout/README.md) added 768 movement streams over 64 recordings and 48 plateau streams over eight more. Neither panel demonstrated a post-stop improvement. The plateau cases still include four departures on piano and electric guitar. The older free-reed modulation set had three fewer opposing jumps and mixed pitch errors.
- [Beat, display, reversal and short-turn checks](guards/README.md) include 2,640 unchanged beat traces and 2,285,580 identical simulated beat ring updates. Separate Pro upper-ring differences on moving pitches, the changed bassoon control and the fixed-reference scores are reported there.
- The [new second-turn test](curves/next-turn-summary.csv) starts near the earlier cutoff. All 136 adjustments reached one cent. Eight did so earlier, none later. The 34 new notes and 34 mutes retained their timings. Only eight replacement notes held continuously at one cent. The [weak-bass tests](settle/bass.csv) include 54 unchanged stationary beats.
- [Build and verification](build/README.md) records the source and binary identities and the Android build limitation. The distributed app is a source project. The host results do not measure device latency.

These panels overlap. Counts refer to trials, callbacks or ring updates as labeled. Repeated profiles and alignments are useful for regression checks and do not represent independent performances. Raw private media and the original recording bank remain external.
