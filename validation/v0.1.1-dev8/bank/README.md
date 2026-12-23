# Native detection across instruments

[Reproduce the bank](../../../tests/v0.1.1-dev8/bank/README.md) · [Family table](families.csv) · [Instrument groups](instrument-pairs.csv) · [Controls](controls.csv) · [Trumpet study](muted-summary.csv)

## What the comparison covers

A common host harness used 3,247 recorded excerpts from 2,577 source hashes. The 69,390 starts comprise 32,470 ordinary starts, 12,160 additional analysis offsets and 24,760 balanced selections. Tests cover eight families, 71 instrument groups, 44.1 and 48 kHz, direct playback and simulated microphone gain. Profiles include Standard, Pro Strong and Basic. The bank harness calls the last profile strong. Replay counts include repeated settings on the same source.

Each ordinary test measures the full nominal note sequence at native callback times. A lock requires three consecutive readings within 50 cents of the recording label. A wrong run also requires three readings. The octave category includes errors of one and two octaves. An empty test has no tracked reading during scoring. A stream can lock correctly and later exhibit an octave error. An out-of-tune recording can disagree with its nominal label.

All 12,988 [input renders](inputs.csv.gz) matched regenerated source PCM. The [restored dev7 baseline](baseline.log) matched the original host capture on every stream digest, nine main result tables and sixteen control tables. The restoration also repeated four late upper-harmonic cases from the dev7 core. See [bank hashes](paired-hashes.csv), [control hashes](control-hashes.csv) and [native build](probes/run.json). The final dev8 core ran in a clean workspace with fresh host playback. We replayed each changed bank stream with both cores, checked the output fields and recorded [four harmonic channels](rings.csv). All tests are offline.

## Detection and timing

Both builds returned the same nominal labels and first-lock times at all 69,390 starts across 3,416,735 scored readings. The median time to lock was 158.73 ms and the 90th percentile was 253.97 ms among successful starts. There were 26,634 locks by 150 ms, 53,980 by 250 ms and 59,265 by 500 ms.

| Register or instrument | Starts | Locks | Empty | Wrong run | Octave run |
|---|---:|---:|---:|---:|---:|
| All | 69,390 | 60,126 | 5,880 | 4,906 | 2,116 |
| A0–B1 | 3,438 | 3,043 | 283 | 159 | 65 |
| C2–B5 | 55,008 | 47,993 | 4,170 | 4,189 | 1,853 |
| C6–B6 | 6,966 | 6,120 | 618 | 427 | 146 |
| C7–C8 | 3,978 | 2,970 | 809 | 131 | 52 |
| Harp | 702 | 582 | 120 | 18 | 0 |
| Ocarina | 288 | 288 | 0 | 1 | 1 |

The harp and ocarina rows are subsets of the registers above. Among the 60,100 locks with enough follow-up, 45,813 kept the correct nominal label continuously and 626 had at least one later octave run. The [late blank and upper-partial counts](decay.csv) and the 46 [fixed correction-end steps](fixed-returns.csv) matched dev7.

The 24,693 control runs matched across all 16 archived tables. The 10,504 range trials included 9,210 stable results and 714 with no output. Among 6,240 [treble level stresses](level-summary.csv), 4,783 locked and 1,201 were empty. The acoustic, overlap, duet and field panels also retained their previous limitations. Multiple rows in [controls.csv](controls.csv) can describe the same trial or count individual readings.

## Source estimates and timing

The ordinary [spectral guide](continuity.csv) uses independent 100 and 160 ms source windows at 100 ms intervals. The [expanded guide](all-starts.csv) reuses each source estimate and selects the closest callback at each start. The 229,790 ordinary reference ticks are included among the 493,614 expanded ticks. Of these, 72,651 lacked a tracked reading in dev7. We require six supported ticks in a row to assess timing. Three consecutive readings in tolerance qualify as arrival. Three valid readings continuously outside tolerance after dev7 arrival count as a departure on that same schedule. This procedure covers unmodified recordings. Its endpoint differs from that of the digitally imposed tuning movements.

Changes in sampled frequency may fall between the fixed ticks. The [per-edit table](local.csv) and [summary](local-summary.csv) use the local waveform at each changed callback and 1.5 hops earlier. A short guide looks for agreement between the root and at least one upper order. The long guide requires a stable root on both source windows. Estimates can be biased during vibrato, weak fundamentals or rapid motion. These conditional comparisons do not estimate overall pitch accuracy.


The [ordinary error summary](error-summary.csv) uses unrounded cent errors. The all-starts table and its timing comparisons use the archived four-decimal convention for both builds. On the ordinary subset, three errors very slightly outside the one-cent boundary round to exactly one cent. That explains the three-count difference between the two ordinary totals.

One ordinary guide tick changed. The 850 ms tick of a bass recorder trial went from −3.7789 to −3.9306 cents. Both builds were within one cent at 73,712 ordinary ticks and within five cents at 153,288. Across all starts, [three guide readings](all-starts-changes.csv) changed. Two shifted alto recorder trials moved closer. The bass recorder reading moved farther away. The count within one cent rose from 157,796 to 157,797 and the five-cent count held at 322,505.

The [fixed-clock analysis](all-starts-timing.csv) covers 44,982 supported segments. Each departure comparison starts from the dev7 arrival tick, subject to sufficient follow-up.

| Band | Arrivals dev7 | Arrivals dev8 | Earlier | Later | New | Lost | Follow-up | Departures dev7 | Departures dev8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ±1 c | 17,311 | 17,311 | 0 | 0 | 0 | 0 | 12,622 | 1,307 | 1,307 |
| ±5 c | 34,169 | 34,169 | 0 | 0 | 0 | 0 | 31,907 | 973 | 973 |

## Individual changed readings

There were [26 modified frequency readings](changed.csv) across 23 streams from six excerpts. All four [strobe harmonic channels](rings.csv) agreed on all 1,637 native callbacks in paired replays of those streams.

| Guide and timing | Supported edits | Closer | Farther | Mean absolute error dev7, cents | Mean absolute error dev8, cents |
|---|---:|---:|---:|---:|---:|
| Long, callback | 20 | 15 | 5 | 1.673 | 1.419 |
| Short, callback | 19 | 15 | 4 | 1.482 | 1.383 |
| Long, 1.5 hops earlier | 21 | 20 | 1 | 1.719 | 0.990 |
| Short, 1.5 hops earlier | 17 | 14 | 3 | 0.851 | 0.497 |

## Adjacent stability

The [full comparison](stability.csv) includes every pair and triple of consecutive tracked callbacks with an unchanged target. A step is the absolute change between two readings. A one-reading excursion is the distance between the center and the range of its two neighbors, with zero for a center inside the range. Real pitch motion can produce either type of event. The [threshold changes](stability-deltas.csv) compare all three builds at the same sample. The original dev6 stream hashes were recovered by reversing the archived dev7 edits.

| Metric | Supported | dev6 | dev7 | dev8 |
|---|---:|---:|---:|---:|
| All, step >1 c | 2,421,436 | 275,309 | 275,325 | 275,318 |
| All, step >3 c | 2,421,436 | 85,846 | 85,846 | 85,845 |
| All, step >5 c | 2,421,436 | 38,876 | 38,876 | 38,876 |
| All, excursion >1 c | 2,350,058 | 16,487 | 16,498 | 16,493 |
| All, excursion >3 c | 2,350,058 | 3,153 | 3,153 | 3,153 |
| All, excursion >5 c | 2,350,058 | 973 | 973 | 973 |
| Harp, step >1 c | 22,409 | 1,565 | 1,565 | 1,565 |
| Harp, excursion >1 c | 21,745 | 64 | 64 | 64 |
| Ocarina, step >1 c | 13,141 | 905 | 905 | 905 |
| Ocarina, excursion >1 c | 12,852 | 33 | 40 | 40 |
| Trumpet, step >1 c | 70,594 | 13,578 | 13,587 | 13,578 |
| Trumpet, excursion >1 c | 68,509 | 678 | 682 | 677 |

The [paired neighboring callbacks](neighbor-summary.csv) showed 12 avoided and 5 new steps above one cent. The corresponding one-reading excursion counts were 5 avoided and 0 new.

In this raw bank both harp and ocarina kept every dev7 output. The seven additional one-cent ocarina excursions inherited from dev7 all occur in the same C♯5 excerpt, on five 48 kHz paths. Five events center near 620 ms, while two center near 644 ms. They reflect the effect of a change at 644 ms on neighboring triples. The two Standard paths still reach the one-cent guide band at 850 ms, one grid tick sooner than in dev6. The raw bank and the [imposed movements](../real/README.md) probe different effects. Improvements in the trajectory study do not establish recovery of these unmodified ocarina readings.

## Muted trumpet

[All settings](muted-streams.csv) · [Grouped outcomes](muted-summary.csv) · [Prior deviations](muted-flagged.csv) · [All affected triples](muted-changes.csv) · [Upper partials](muted-partials.csv)

The new check replays 16 raw straight-muted trumpet excerpts at two sample rates, three profiles and nine offsets. These 864 streams overlap the main bank. The 32,651 supported triples each contain three tracked readings with a common target and a center from 80 ms to just before 1,100 ms. We measured how far the center falls beyond the range of its two neighbors. This counts one-reading excursions and does not assume a correct nominal pitch. The four harmonic channels matched at all 61,584 callbacks.

| Outcome | dev7 | dev8 |
|---|---:|---:|
| Excursions above 1 cent | 209 | 203 |
| Excursions above 3 cents | 9 | 9 |
| Five flagged positions at 48 kHz, range in cents | 1.691–2.965 | 0–0.865 |
| One additional position at 44.1 kHz, cents | 2.519 | 0.419 |

Six streams changed on the same recording in Standard. Across all edited triples, one neighboring excursion rose from 0 to 0.409 cent and no new one exceeded a cent. Five of the six changed positions are also in the full bank. The 44.1 kHz position is additional. The change improves stability on this particular source.

There is a measurable cost. The four upper partials give consistent instantaneous source estimates on all six edited centers even where the root is weak. Compared with these estimates, dev8 is 2.1 cents farther away than dev7 at every revised center. At 44.1 kHz the absolute error increased from 3.54 to 5.64 cents. The short guide using the root supports only two of the original five positions and favors the older readings on both. The guides are offline estimates and do not provide a calibrated reference for the physical pitch. A smaller one-reading deviation by itself does not establish better pitch accuracy.
