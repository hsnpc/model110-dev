# Instrument bank results for v0.1.1-dev14

[Method and replay](../../../tests/v0.1.1-dev14/bank/README.md) · [Coverage](coverage.json) · [Verification](verification.log)

## Acquisition and continuity

The dev14 host engine processed 69,390 fresh starts from 3,247 excerpts of 2,577 source files across [71 instruments](three-versions.csv). All primary labels and acquisition times matched dev12 and dev13. The [baseline audit](baseline.log) verified both prior native captures, including 4,841,472 callbacks per version. The [input audit](input.log) checked every resampled audio buffer against its source.

| Family | Starts | Nominal lock | Empty | Wrong run | Octave run | Median lock |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bowed | 11,808 | 10,546 | 771 | 1,332 | 608 | 185.9 ms |
| Plucked | 11,466 | 8,898 | 1,753 | 722 | 344 | 167.3 ms |
| Woodwind | 15,102 | 14,568 | 252 | 877 | 415 | 140.9 ms |
| Brass | 8,352 | 7,550 | 738 | 388 | 102 | 166.7 ms |
| Piano | 11,484 | 10,314 | 891 | 202 | 22 | 164.7 ms |
| Free reed | 1,314 | 1,300 | 0 | 18 | 18 | 137.6 ms |
| Pitched percussion | 8,406 | 5,782 | 1,446 | 911 | 258 | 143.5 ms |
| Organ | 1,458 | 1,168 | 29 | 456 | 349 | 156.8 ms |
| All | 69,390 | 60,126 | 5,880 | 4,906 | 2,116 | 158.7 ms |

A lock requires three consecutive readings within 50 cents of the nominal catalog pitch. An empty start has no tracked reading in the scoring interval. Wrong and octave runs require three consecutive readings. These outcomes overlap, and performed pitches can diverge from the catalog. A lock can occur after an earlier incorrect pitch.

The [full summaries](summary.csv) include C6 through C8. All builds reached nominal lock on 9,090 of 10,944 treble starts, with 1,427 empty starts, 558 wrong runs and 198 octave runs. Across the entire bank, 45,813 of the 60,100 starts with at least three observations after the first lock stayed on the nominal note. The overall 90th-percentile lock time was 254.0 ms.

The [target boundary check](boundary-steps.csv) used dev13 endpoint positions 44–56 cents from the selected target. Of 22,008 same-target steps, 666 neighboring semitone transitions and 236 larger jumps, 0 steps changed.

## Natural movement and stability

The nearest comparison had 24 fewer opposite signs and one fewer correct sign than dev13. The main change was an increase of 25 flat readings on moving references. The later comparison had 42 fewer opposite signs and five more correct signs. It included 21 additional correct signs in woodwinds and 14 fewer on piano. These small net changes depend on timing and the flat margin. With a 0.50-cent margin, opposite signs increased by 10 at the nearest alignment and decreased by 18 at the later alignment.

Each sequence below lists **dev12 → dev13 → dev14**. The two [alignments](direction.csv) use the same recordings and are correlated. A moving interval requires a change of at least 1 cent on both spectral estimates in the same direction over 100 ms. Still intervals require a change no greater than 0.25 cent on both estimates. A measured change of at most 0.25 cent counts as flat. The later alignment samples the tuner about 36 ms after the nearest observation.

| Alignment | Reference | Valid | Correct | Opposite | Flat |
| --- | --- | ---: | --- | --- | --- |
| Nearest | up | 87,292 | 31,358 → 31,367 → 31,363 | 29,639 → 29,646 → 29,636 | 26,295 → 26,279 → 26,293 |
| Nearest | down | 86,961 | 28,369 → 28,390 → 28,393 | 32,113 → 32,136 → 32,122 | 26,479 → 26,435 → 26,446 |
| Nearest | moving | 174,253 | 59,727 → 59,757 → 59,756 | 61,752 → 61,782 → 61,758 | 52,774 → 52,714 → 52,739 |
| Nearest | still | 50,379 | — | — | 35,853 → 35,820 → 35,822 |
| Later | up | 87,872 | 36,930 → 36,938 → 36,950 | 24,462 → 24,487 → 24,470 | 26,480 → 26,447 → 26,452 |
| Later | down | 87,547 | 32,811 → 32,841 → 32,834 | 27,944 → 27,982 → 27,957 | 26,792 → 26,724 → 26,756 |
| Later | moving | 175,419 | 69,741 → 69,779 → 69,784 | 52,406 → 52,469 → 52,427 | 53,272 → 53,171 → 53,208 |
| Later | still | 50,323 | — | — | 37,782 → 37,749 → 37,749 |

The [paired changes](movement.csv) relative to dev13 include 43 removed opposite signs and 19 added at the nearest callback. Opposite signs fell on 11 clips and rose on 3. At the later callback, 46 were removed and 4 were added. On still references at the nearest callback, 2 intervals lost an apparent motion and 0 gained one.

The [interval audit](restoration.csv) checks how many dev13 regressions were restored on the same intervals and how many dev13 gains were retained. A new gain or loss means that dev12 and dev13 agreed and dev14 changed the result. A flat reading avoids an opposite sign but does not indicate the correct direction. These criteria overlap.

| Alignment | Criterion | Restored / lost in dev13 | Retained / gained in dev13 | New gains | New losses | Net vs dev13 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Nearest | Correct direction | 2 / 4 | 30 / 34 | 7 | 6 | -1 |
| Nearest | No opposite sign | 36 / 52 | 22 / 22 | 7 | 19 | 24 |
| Nearest | Flat on still reference | 2 / 33 | — | 0 | 0 | 2 |
| Later | Correct direction | — | 22 / 38 | 23 | 2 | 5 |
| Later | No opposite sign | 24 / 64 | 0 / 1 | 22 | 3 | 42 |
| Later | Flat on still reference | 0 / 34 | 1 / 1 | 0 | 0 | 0 |

### Change by family

Figures below are **dev14 minus dev13**. Positive correct signs and positive counts of flat readings on still intervals favor dev14. Negative opposite signs favor dev14. Flat counts on moving references help distinguish fewer wrong directions from more correct ones.

| Nearest | Moving intervals | Correct | Opposite | Flat on moving | Flat on still |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bowed | 25,355 | -5 | 0 | +5 | 0 |
| Brass | 22,958 | +2 | -2 | 0 | 0 |
| Free reed | 4,639 | 0 | -1 | +1 | 0 |
| Organ | 4,010 | 0 | 0 | 0 | 0 |
| Piano | 24,862 | 0 | -20 | +20 | +2 |
| Pitched percussion | 9,033 | 0 | 0 | 0 | 0 |
| Plucked | 24,106 | 0 | -1 | +1 | 0 |
| Woodwind | 59,290 | +2 | 0 | -2 | 0 |

| Later | Moving intervals | Correct | Opposite | Flat on moving | Flat on still |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bowed | 25,859 | -1 | -7 | +8 | 0 |
| Brass | 23,103 | -1 | +1 | 0 | 0 |
| Free reed | 4,689 | 0 | -1 | +1 | 0 |
| Organ | 4,080 | 0 | 0 | 0 | 0 |
| Piano | 24,773 | -14 | -15 | +29 | 0 |
| Pitched percussion | 8,954 | 0 | -1 | +1 | 0 |
| Plucked | 24,365 | 0 | 0 | 0 | 0 |
| Woodwind | 59,596 | +21 | -19 | -2 | 0 |

### Alternative flat margins

The [sensitivity analysis](sensitivity.csv) repeats the comparison with different flat margins. The two columns report opposite direction counts. The full table separates movements of 1–5 cents from larger changes.

| Flat margin in cents | Nearest | Later |
| ---: | --- | --- |
| 0.1 | 70,801 → 70,854 → 70,827 | 61,110 → 61,200 → 61,150 |
| 0.25 | 61,752 → 61,782 → 61,758 | 52,406 → 52,469 → 52,427 |
| 0.5 | 52,062 → 52,034 → 52,044 | 42,828 → 42,828 → 42,810 |
| 1.0 | 38,729 → 38,721 → 38,728 | 31,086 → 31,091 → 31,068 |

These natural movements include vibrato, beating, drift and changes in relative harmonic amplitudes. The fixed references cannot establish a player's intention. Controlled pitch shifts and beating stimuli have separate results.

## Independent reference ticks

The [tick table](tick-summary.csv) covers 493,614 eligible reference ticks, including 72,651 with no tracked reading. Across all starts, 131 tick errors changed from dev13. Of these, 66 moved closer and 65 moved farther from the source estimate. The comparisons use 44,982 runs of six or more eligible consecutive ticks. Arrivals require three in-band readings. Departures require three consecutive tracked readings outside tolerance after the shared reference arrival. The counts below describe natural tones, separate from deliberate tuning.

| Tolerance in cents | Within | Gained vs dev13 | Lost vs dev13 | Arrived | Departed |
| ---: | --- | ---: | ---: | --- | --- |
| 1 | 157,798 → 157,808 → 157,806 | 5 | 7 | 17,314 → 17,319 → 17,319 | 1,307 → 1,307 → 1,307 |
| 5 | 322,505 → 322,506 → 322,511 | 6 | 1 | 34,169 → 34,169 → 34,170 | 973 → 973 → 973 |

The [native-only tick table](error-summary.csv) is a subset with 229,790 eligible ticks before introducing extra alignments or family balancing. Within 1 cent it recorded 73,715 → 73,719 → 73,717 hits. Within 5 cents it recorded 153,288 → 153,288 → 153,291. The [late-event table](decay.csv) retained 4,728 blank runs and 1,054 incorrect runs including 330 upper-partial runs. These catalog-based runs are not independent recordings.

The [low register](low-notes.csv) contains 11,520 starts from 572 excerpts of 28 instruments. This subset uses the fundamental and agreeing upper orders independently, with a second, longer pair of windows to accommodate deep pitches.

| Windows in ms | Reference | Tracked ticks | Within 1 cent | Within 5 cents |
| --- | --- | ---: | --- | --- |
| 100/160 | root | 17,869 | 4,223 → 4,223 → 4,223 | 12,116 → 12,116 → 12,116 |
| 100/160 | upper | 26,857 | 5,648 → 5,648 → 5,648 | 19,141 → 19,141 → 19,141 |
| 360/500 | root | 28,901 | 7,563 → 7,567 → 7,563 | 19,632 → 19,632 → 19,632 |
| 360/500 | upper | 27,407 | 6,242 → 6,242 → 6,242 | 19,889 → 19,889 → 19,889 |

## Pitch publication and strobe

Only the published MONO frequency changed in the [primary observations](three-edits.csv). The [recapture](three-rings.csv) includes every changed start relative to either baseline and a shared archive reference. All four optical strobe channels matched on 989 starts covering 70,252 callbacks per build. The ordinary full-bank digests cover MONO.

| Baseline | Changed starts | Excerpts | Revised readings | Largest absolute change in cents |
| --- | ---: | ---: | ---: | ---: |
| dev12 | 703 | 170 | 1,664 | 10.7352 |
| dev13 | 466 | 157 | 659 | 10.7352 |

The [diagnostic replay](limits-summary.csv) examined every start differing from dev13. All 466 paired recordings reproduced the production MONO hashes with instrumentation enabled. The input gain counters and all observed values through the shared Kalman output matched on 21,051 filter updates.

The [waveform estimates](local-summary.csv) below apply only to readings differing from dev13. The longer pair uses windows of 100 and 160 ms. The shorter pair uses 36 and 60 ms with supporting partials. The center variants place the guide 1.5 hops earlier. The clip mean gives every supported excerpt equal weight. Each estimate has its own subset of supported readings.

| Estimate | Readings | Closer | Farther | Clips closer | Clips farther | Clip mean absolute error in cents |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| long | 544 | 264 | 280 | 48 | 68 | 24.7441 → 24.6899 → 24.5990 |
| short | 456 | 233 | 223 | 41 | 46 | 4.9328 → 4.8839 → 4.7522 |
| center_long | 544 | 305 | 239 | 49 | 67 | 24.1894 → 24.1316 → 23.9819 |
| center_short | 440 | 238 | 202 | 32 | 51 | 4.0201 → 3.9407 → 3.7342 |

### Delayed plateau on trombone D4

The largest differences on the [trombone vibrato excerpt](plateau.csv) occurred in the balanced panel at 44.1 kHz with direct input and Basic Strong. Two offsets of the same recording showed a delayed plateau. The diagnostic rerun reproduced both production MONO hashes at both offsets. Source line numbers refer to `mono/settling.cpp` in each revision.

At sample 43,050, dev13 started `followPlateau` on line 1045. Dev14 was still applying the second reversal adjustment. At sample 44,100, dev13 was following the plateau and dev14 had fallen back to the shared carrier. Dev14 started the plateau at sample 45,150 on line 1174, two hops or about 47.6 ms later. Both builds returned to identical readings by sample 47,250.

| Offset in samples | Time in ms | Spectral estimate | dev13 | dev14 | Next dev14 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 233 | 494.72 | +1.567 | +2.757 | −7.461 | +2.782 |
| 350 | 492.06 | +1.690 | +2.644 | −8.091 | +2.822 |

Values are cents relative to D4 at 293.665 Hz. Both versions kept the same target. At offset 350 the next reading jumped by 10.91 cents. The source estimates and adjacent readings support a local tracking regression despite unchanged acquisition and note labels. Both observations are from a single excerpt.

## Adjacent motion

The [threshold counts](thresholds.csv) cover 2,421,436 adjacent same-target steps and 2,350,058 triples. A reversal is the distance of the center reading outside the interval between its two neighbors. Added and removed count [paired threshold crossings](crossings.csv) relative to dev13.

| Event | Above in cents | dev12 | dev13 | dev14 | Added | Removed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| step | 0.05 | 1,428,736 | 1,430,227 | 1,429,773 | 88 | 542 |
| step | 0.1 | 1,174,669 | 1,175,907 | 1,175,455 | 94 | 546 |
| step | 0.25 | 796,962 | 797,547 | 797,415 | 184 | 316 |
| step | 1.0 | 275,309 | 275,327 | 275,414 | 116 | 29 |
| step | 3.0 | 85,844 | 85,845 | 85,852 | 11 | 4 |
| step | 5.0 | 38,876 | 38,876 | 38,877 | 3 | 2 |
| excursion | 0.05 | 189,558 | 190,179 | 190,006 | 202 | 375 |
| excursion | 0.1 | 142,239 | 142,753 | 142,589 | 135 | 299 |
| excursion | 0.25 | 81,521 | 81,751 | 81,740 | 117 | 128 |
| excursion | 1.0 | 16,481 | 16,499 | 16,522 | 23 | 0 |
| excursion | 3.0 | 3,153 | 3,153 | 3,156 | 3 | 0 |
| excursion | 5.0 | 973 | 973 | 973 | 0 | 0 |

The 23 additional one-reading reversals above 1 cent came from four excerpts. Seventeen were on the same trombone D4 excerpt, five on two alto saxophone vibrato excerpts and one on trumpet A5. All three additional reversals above 3 cents occurred on trombone D4 with direct 44.1 kHz Basic Strong input and offsets of 233, 350 and 817 samples. Multiple starting offsets of a single excerpt are correlated. The observations include genuine vibrato. They cannot serve as a standalone beating test.

## Auxiliary checks

All [24,693 auxiliary trials](control-versions.csv) retained their detection sequences. Of 16 auxiliary tables, 13 matched dev12 and 13 matched dev13 by content. See [cell-level changes](control-edits.csv). The 10,504 reference and detuning probes used 99 A4 references, including 390 and 490 Hz. All trial summaries matched. Nine frequency-only edits in dev13 returned to their dev12 values.

The [treble level panel](level-summary.csv) covered 6,240 starts across 520 excerpts. The revised MONO digests were recaptured for 43 treble-level and 7 extra-offset streams with the three host builds. All four strobe tracks matched.

The [ocarina](ocarina-streams.csv) and [muted trumpet](muted-streams.csv) panels tested another 324 and 864 starts with shifted input alignments. The four strobe channels matched on every callback. The ocarina focus region recorded 28 one-reading reversals over 1 cent. The muted trumpet panel recorded 206 such reversals across 32,651 triples, including 9 over 3 cents.

The [alignment trace](alignment-crossings.csv) shows two extra reversals above 1 cent on each panel. On the ocarina C♯5, counts changed from 26 to 26 to 28. Both additional events occurred at 583.08 ms with the same 636-sample offset at 48 kHz, under Basic Strong and Pro Strong. The new reversal was 1.0361 cents in both modes. The maximum remained 1.3944 cents. The mean absolute error against the long waveform estimate fell from 3.2474 to 3.2358 cents.

The full muted trumpet panel recorded 203 → 204 → 206 reversals above 1 cent. The two new reversals occurred on A5 at 423.29 ms with the same 233-sample offset at 44.1 kHz under Standard and Pro Strong. These measured 1.6333 and 1.6334 cents. The number above 3 cents remained 9.

Each pair came from one underlying recording and one starting offset. All four events appeared when a 2.25-cent downward adjustment was followed by a partial return to the filtered reading. The new measurements moved closer to local waveform estimates at the center of each event, even as they produced a larger adjacent reversal. The [ocarina frames](ocarina-frames.csv.gz) and [muted harmonics](muted-partials.csv) show the supporting measurements. This remains a transient stability tradeoff.

This study uses host-engine callbacks. It does not measure latency or acoustic performance on a physical phone.

