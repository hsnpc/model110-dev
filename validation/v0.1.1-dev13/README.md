# Instrument Tuner 110 · 0.1.1-dev13

[Explore 613 trajectories](index.html) · [Detection](bank/README.md) · [Continuous tuning](transfer/README.md) · [Beating](safety/README.md) · [Build checks](build/README.md) · [Engineering](../../docs/v0.1.1-dev13/DEVELOPMENT.md) · [Reproduction](../../tests/v0.1.1-dev13/README.md)

**Decision.** Keep this build on the development branch. Late recovery improved on a small number of recordings. General direction discrimination changed very little. The original stationary regression is still fixed, while other stationary tails exhibit more small reversals. Retain those as explicit regression cases for the next revision.

## Adjustment and settling

The [full panel](real/summary.csv) spans 96 real sources in eight families. Each contributes five motions in Pro Standard, Pro Strong and Basic. The three settings and repeated alignments are correlated. These are controlled shifts of recorded audio with instrument drift, vibrato and decay. They do not constitute 1,440 independently measured live tuning sessions.

| Original real panel | dev11 | dev12 | dev13 |
|---|---:|---:|---:|
| Trials | 1,440 | 1,440 | 1,440 |
| Confirmed arrivals | 856 | 856 | 856 |
| Eligible after arrival | 811 | 811 | 811 |
| Median time to confirmed arrival, ms | 266.66 | 266.66 | 266.66 |
| Subsequent departures | 84 | 78 | 74 |
| Sources with a departure | 25 | 25 | 23 |
| Runs beyond 1 cent | 32 | 32 | 24 |
| Runs beyond 1 cent without a confirmed return | 19 | 19 | 16 |
| Runs beyond 5 cents | 5 | 5 | 5 |
| Three final readings inside the strict band | 753 | 753 | 754 |
| Strict holds | 247 | 247 | 247 |
| Holds within 1 cent | 499 | 499 | 499 |
| Supported readings | 25,504 | 25,504 | 25,504 |
| Strict misses after the fixed arrival out of 10,756 | 920 | 908 | 899 |

The [frozen baseline](baseline/summary.csv) was measured before the final engine changes. Playback uses the dev11 and dev12 capture arrays after verifying the input and output hashes on all 2,772 streams per build. The primary test includes the controls and 540 generated adjustments in addition to the 1,440 real ones. Generated inputs have 531 arrivals, 523 eligible trials, one departure and no unresolved run on all three arms. The [stream table](real/streams.csv) shows 52 changed frequencies across 35 streams from dev12. The other recorded fields are identical.

The measurement window is 100–600 ms from the last stop. The reference is the frozen untreated control aligned to source time plus the programmed motion. The through path uses the corresponding amplitude dip in its control. A supported reading must be within 50 cents of the expected note, including the recorded drift, on both sides. The strict tolerance is the smaller of 1 cent and a quarter of the final movement. The arrival timestamp is the third consecutive in-band reading. Eligibility requires enough observations afterward. A departure requires three consecutive supported readings outside the band after arrival. A strict hold requires at least 90 percent of the scheduled window and the final three readings inside the band.

### How to read the 19 cases

A run beyond 1 cent without a strict three-reading return is a subset of the departures. The [priority ledger](real/priority.csv) tracks the same 19 across the two builds. Nine previously ended over one cent, six crossed back inside that limit too late to remain within it for three readings, and four remained within one cent for the last three readings but missed a narrower tolerance. These counts become eight, six and two. The first count refers to the final reading of the unresolved subset only.

- The Iowa E3 piano, −20 cents through an amplitude minimum in Standard, ended at errors of +0.906, +0.905 and +0.879 cent. The previous final three were all above +1.03 cents. This is one genuine terminal recovery.
- The paused +1 cent trumpet adjustment in Pro Strong and Basic no longer spends three successive readings beyond one cent. It still misses the strict 0.25-cent terminal band. Two slow trumpet cases also lost the over-one-cent run but previously recovered anyway.
- The muted horn pause in all three modes accounts for the other three prevented strict departures. These examples already returned by the end in dev12.
- No new strict departure or unresolved case entered on the original clock. The [remaining 74 trials](real/remaining.csv) include 16 unresolved cases across six recordings. One alto recorder accounts for nine, a bass recorder for one, a violin and a harpsichord for two each, and a tuba and chromatic harmonica for one each. The five runs over 5 cents remained on the alto recorder and violin.

| Family | Eligible | Departures dev12 → dev13 | Unresolved dev12 → dev13 |
|---|---:|---:|---:|
| Bowed | 69 | 10 → 10 | 2 → 2 |
| Brass | 110 | 10 → 7 | 3 → 1 |
| Free reed | 113 | 19 → 19 | 1 → 1 |
| Organ | 128 | 3 → 3 | 0 → 0 |
| Piano | 114 | 2 → 1 | 1 → 0 |
| Pitched percussion | 33 | 0 → 0 | 0 → 0 |
| Plucked | 103 | 7 → 7 | 2 → 2 |
| Woodwind | 141 | 27 → 27 | 10 → 10 |

**Sensitivity.** Fixing each arrival to the dev12 clock reproduces 78 → 74. The [persistence sweep](real/sensitivity.csv) shows 144 → 144 at two consecutive readings, 65 → 61 at four, and 58 → 57 at five. There were 16 runs over two cents at the three-reading cutoff on both versions. Across [nine start positions](real/nine-summary.csv) on a different historical selection, 196 of 324 were eligible on both versions. Departures fell from 92 to 90, unresolved from 70 to 66 and terminal successes rose from 111 to 113. Six runs over one cent disappeared but two new ones appeared. Never count these alignments as additional recovered events on the primary panel.

## Direction and response

The [paired turn study](transfer/README.md) separates actual signed motion, weak responses and common drift. There is no broad recovery of direction errors. The primary movement and its mirror yield 6,950 supported comparisons 100–240 ms from the final change. The number of clear wrong directions stayed at 887. Five weak responses became correct in aggregate. In the first 100 ms wrong directions rose from 819 to 820. Among the original 19 priority cases, 33 of 111 meaningful readings during the last change and 55 of 399 after stopping still point the wrong way.

| Measure | dev11 | dev12 | dev13 |
|---|---:|---:|---:|
| Repeated turns, paired error at 100–240 ms (cents) | 3.375790 | 3.375400 | 3.375677 |
| Repeated turns, opposing steps above 1 cent | 410 | 412 | 410 |
| Repeated turns, halfway confirmations in 240 ms | 513 | 513 | 513 |
| Reflected strict holds out of 1,440 | 212 | 203 | 212 |
| Muted horn, reversed readings out of 2,835 | 69 | 72 | 69 |
| Muted horn, mirrored error (cents) | 0.245571 | 0.246652 | 0.243208 |
| Additional 48 recordings, paired error (cents) | 1.678237 | 1.678237 | 1.678237 |

One harmonica change splits the same two-hop movement into smaller steps in two modes. The largest jump falls below the threshold without changing net motion. All nine recovered reflected holds come from one muted horn recording. Results on 864 replays of 48 separate recordings and 1,296 accordion and harp trials match dev12. Avoid inferring a general improvement from threshold crossings alone.

## Beating and the cost of faster motion

See [all ten panels](safety/README.md) and [the signed response](safety/mirror/signed-response.csv). The 270 stationary stimuli reproduce dev12 exactly, with 0 late steps above 0.1 cent in 3,720 pairs versus 57 in dev11. Within the dip the count stays at 1,412 of 7,630. On the larger 660-case stationary set, 0.1-cent tail crossings rose from 4,551 to 4,563 out of 13,196. Two waveforms produced one-frame corrections in three modes. Their counts above 1 and 5 cents were unchanged. A separate unison sweep added six steps above 0.1 cent in late stationary tails. All 10,560 scored strobe rows of the historical panel are unchanged.

The lower-dominant pair moving together reached halfway in 50 → 53 of 64 trials, with a conditional median of 162.18 → 140.46 ms. The 100–240 ms paired error dropped from 0.8764 to 0.4313 cent and the fixed-control error fell from 0.8787 to 0.6192 cent. Upward overshoot over 1 cent rose from 0 to 15 of 192. After the ramp, opposing steps over 0.1 cent rose from 29 to 42 of 448. Swapping the dominant line left the corresponding trajectories unchanged. Additional stress tests include two more opposing steps above 1 cent after a descending turn and three more whole-window steps above 5 cents on a moving tricord. Counts at the actual cancellation minima are reported separately.

## Other controls

- On [2,688 off-grid streams](offgrid/incremental.csv) five of 152,782 frequencies changed, with no other changes to the recorded fields. Both the fixed and per-build control scores show the same [four field changes](offgrid/fixed-deltas.csv). One piano shift reached halfway and the 1-cent band one callback earlier.
- The [576 timbre tests](timbre/summary.csv) and the 216 [bass](controls/bass.csv), 144 [companion swell](controls/swells.csv) and 360 [weak fundamental](controls/weak-summary.csv) controls all matched dev12. Some controls remain difficult on all versions.
- The [12 earlier private recordings](controls/older.csv) had 30 changed frequencies in 86,171 callbacks. The maximum difference was 0.4363 cent. Only published frequency changed. A second [private panel](controls/field-compare.csv) runs three recordings through nine offsets and three modes. These recordings provide continuity and regression checks without a calibrated independent pitch trace.

The score tables do not pool repeated modes or alignments as independent recordings. A reference computed from a spectral estimate or another tuner output can disagree with the physical fundamental. Fixed synthetic trajectories, mirrored shifts and unaltered audio address different questions. The visualizations show native output without extra display smoothing.

### Private recordings and MONO versus harmonic agreement

In [81 uninterrupted playbacks](controls/field-compare.csv) of three additional recordings, 165 of 405,906 callbacks changed in pitch only, with a maximum difference of 0.7553 cent. All [51 historical criteria](controls/field-protections.csv) passed. The 675 annotated tuning turns retained 623 crossings, 485 timely crossings and 19 reversals. The median midpoint time remained 226.167 ms. The 351 endpoint windows and 4,212 terminal samples matched their previous scores. See [score changes](controls/field-score-edits.csv) and [summary](controls/field-summary.csv).

The four independent harmonic outputs were unchanged. Relative to those same harmonics, the MONO estimate sometimes crossed a comparison threshold. Among 971,914 supported comparisons, opposite sides by more than 3 cents each rose from 40,692 to 40,705. Gaps above 10 cents rose from 156,925 to 156,926. This small disagreement increase is separate from detecting a different note.

## Acquisition and instrument coverage

The [full acquisition report](bank/README.md) includes 69,390 starts on 3,247 excerpts from 2,577 upstream files and 71 instrument groups. Each of the 4,841,472 callbacks was compared. The established note-label scoring interval covers 3,416,735 of these. Results for dev11, dev12 and dev13 agree on the original classifications and acquisition times.

| Metric | dev11 | dev12 | dev13 |
|---|---:|---:|---:|
| Correct locks | 60,126 | 60,126 | 60,126 |
| Empty trials | 5,880 | 5,880 | 5,880 |
| Trials with a wrong run | 4,906 | 4,906 | 4,906 |
| Trials with an octave run | 2,116 | 2,116 | 2,116 |
| Median lock time (ms) | 158.73 | 158.73 | 158.73 |
| 90th percentile (ms) | 253.97 | 253.97 | 253.97 |

A source can lock correctly and later have an error. The error categories overlap. The acquisition counts say nothing about whether the strobe or final pitch is perfectly stable. Of the 69,390 starts, 898 changed versus dev12, affecting 1,895 MONO readings. No target or detection change was observed. The native, onset-offset and balanced panels were supplemented by 24,693 controls. The auxiliary counts include repeated playback of the same sources.

Across [493,614 fixed observations](bank/all-starts.csv) on the complete roster, readings within 1 cent totaled 157,800 → 157,798 → 157,808 and readings within 5 cents totaled 322,505 → 322,505 → 322,506. Missing observations remained at 72,651. Among 418 changed observations versus dev12, 321 were closer and 97 were farther away. These small net changes do not imply a broad improvement.

For the 32,470 native starts, supported accuracy within 1 cent at fixed ticks increased from 73,715 to 73,719 out of 229,790 scheduled readings. Results within 5 cents held at 153,288. Missing ticks held at 29,370. Differences on the changed subset can be much larger than the bank-wide effect. In particular, the changed estimates were often closer to a short spectral reference but produced more isolated reversals on natural input. For these recordings the correct instantaneous direction is sometimes ambiguous. See the instrument-level tables before extending these corrections to additional notes.

In the [natural direction diagnostic](bank/direction.csv), both versions had 174,253 supported moving intervals at zero lag. Dev12 → dev13 gave 59,727 → 59,757 correct, 61,752 → 61,782 opposing and 52,774 → 52,714 flat responses. The reduction in flat responses was split evenly between directions. Natural vibrato and display lag can affect these counts. On [2,350,058 same-target triples](bank/microsteps.csv), isolated reversals above 1 cent increased from 16,481 to 16,499. These results are a reason to monitor handoff smoothness separately from per-frame tuning error.

On the union of 902 streams with changes against either baseline, the [three-build replay](bank/three-rings.csv) matched all four harmonic channels across 64,068 callbacks per build. The dev12-to-dev13 changes affected 240 source clips. The largest change to a published frequency on that roster was 1 cent.
