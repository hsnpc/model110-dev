# Instrument bank results for v0.1.1-dev15

[Method and replay](../../../tests/v0.1.1-dev15/bank/README.md) · [Coverage](coverage.json) · [Verification](verification.log)

## Main findings

Acquisition was unchanged across all eight instrument families. The revised engine removed the 23 additional one-reading excursions above one cent seen in dev14 and added one on electric guitar. Natural pitch direction improved by one correct comparison at the nearest timestamp, then lost 15 correct comparisons when evaluated about 36 ms later. A small drop in reference-tick accuracy remained. Controlled tuning and beat stimuli are separate measurements.

## Acquisition and continuity

The dev15 host engine processed 69,390 fresh starts from 3,247 excerpts of 2,577 source files across [71 instruments](three-versions.csv). All primary labels and acquisition times matched dev13 and dev14. The [baseline audit](baseline.log) verified both prior native captures, including 4,841,472 callbacks per version. The [input audit](input.log) checked every resampled audio buffer against its source.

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

The [target boundary check](boundary-steps.csv) used dev14 endpoint positions 44–56 cents from the selected target. Of 22,008 same-target steps, 666 neighboring semitone transitions and 236 larger jumps, 0 steps changed.

## Natural movement and stability

Each sequence below lists **dev13 → dev14 → dev15**. The two [alignments](direction.csv) use the same recordings and are correlated. A moving interval requires a change of at least 1 cent on both spectral estimates in the same direction over 100 ms. Still intervals require a change no greater than 0.25 cent on both estimates. A measured change of at most 0.25 cent counts as flat. The later alignment samples the tuner about 36 ms after the nearest observation.

| Alignment | Reference | Valid | Correct | Opposite | Flat |
| --- | --- | ---: | --- | --- | --- |
| Nearest | up | 87,292 | 31,367 → 31,363 → 31,365 | 29,646 → 29,636 → 29,635 | 26,279 → 26,293 → 26,292 |
| Nearest | down | 86,961 | 28,390 → 28,393 → 28,392 | 32,136 → 32,122 → 32,123 | 26,435 → 26,446 → 26,446 |
| Nearest | moving | 174,253 | 59,757 → 59,756 → 59,757 | 61,782 → 61,758 → 61,758 | 52,714 → 52,739 → 52,738 |
| Nearest | still | 50,379 | — | — | 35,820 → 35,822 → 35,822 |
| Later | up | 87,872 | 36,938 → 36,950 → 36,942 | 24,487 → 24,470 → 24,483 | 26,447 → 26,452 → 26,447 |
| Later | down | 87,547 | 32,841 → 32,834 → 32,827 | 27,982 → 27,957 → 27,964 | 26,724 → 26,756 → 26,756 |
| Later | moving | 175,419 | 69,779 → 69,784 → 69,769 | 52,469 → 52,427 → 52,447 | 53,171 → 53,208 → 53,203 |
| Later | still | 50,323 | — | — | 37,749 → 37,749 → 37,749 |

The [paired changes](movement.csv) relative to dev14 include 7 removed opposite signs and 7 added at the nearest callback. Opposite signs fell on 3 clips and rose on 4. At the later callback, 3 were removed and 23 were added. On still references at the nearest callback, 0 intervals lost an apparent motion and 0 gained one.

Three Iowa alto saxophone vibrato recordings account for 18 of the 20 net additional opposite directions at the later alignment. The [interval changes](direction-changes.csv) show seven each from `iop_altosax_vib_ff_c4b4_060` and `iop_altosax_vib_ff_c4b4_065`, and four from `iop_altosax_vib_ff_c4b4_063`. The score is sensitive to the time alignment of vibrato. Repeated starts on one recording are correlated.

The [interval audit](restoration.csv) checks how many dev14 regressions were restored on the same intervals and how many dev14 gains were retained. A new gain or loss means that dev13 and dev14 agreed and dev15 changed the result. A flat reading avoids an opposite sign but does not indicate the correct direction. These criteria overlap.

| Alignment | Criterion | Restored / lost in dev14 | Retained / gained in dev14 | New gains | New losses | Net vs dev14 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Nearest | Correct direction | 6 / 10 | 2 / 9 | 2 | 0 | 1 |
| Nearest | No opposite sign | 7 / 19 | 36 / 43 | 0 | 0 | 0 |
| Nearest | Flat on still reference | — | 2 / 2 | 0 | 0 | 0 |
| Later | Correct direction | 2 / 18 | 1 / 23 | 5 | 0 | -15 |
| Later | No opposite sign | 3 / 4 | 24 / 46 | 0 | 1 | -20 |
| Later | Flat on still reference | — | — | 0 | 0 | 0 |

### Change by family

Figures below are **dev15 minus dev14**. Positive correct signs and positive counts of flat readings on still intervals favor dev15. Negative opposite signs favor dev15. Flat counts on moving references help distinguish fewer wrong directions from more correct ones.

| Nearest | Moving intervals | Correct | Opposite | Flat on moving | Flat on still |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bowed | 25,355 | +1 | -2 | +1 | 0 |
| Brass | 22,958 | -2 | +2 | 0 | 0 |
| Free reed | 4,639 | 0 | 0 | 0 | 0 |
| Organ | 4,010 | 0 | 0 | 0 | 0 |
| Piano | 24,862 | 0 | 0 | 0 | 0 |
| Pitched percussion | 9,033 | 0 | 0 | 0 | 0 |
| Plucked | 24,106 | +2 | 0 | -2 | 0 |
| Woodwind | 59,290 | 0 | 0 | 0 | 0 |

| Later | Moving intervals | Correct | Opposite | Flat on moving | Flat on still |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bowed | 25,859 | 0 | 0 | 0 | 0 |
| Brass | 23,103 | +1 | -1 | 0 | 0 |
| Free reed | 4,689 | 0 | 0 | 0 | 0 |
| Organ | 4,080 | 0 | 0 | 0 | 0 |
| Piano | 24,773 | 0 | 0 | 0 | 0 |
| Pitched percussion | 8,954 | 0 | 0 | 0 | 0 |
| Plucked | 24,365 | +5 | +1 | -6 | 0 |
| Woodwind | 59,596 | -21 | +20 | +1 | 0 |

### Alternative flat margins

The [sensitivity analysis](sensitivity.csv) repeats the comparison with different flat margins. The two columns report opposite direction counts. The full table separates movements of 1–5 cents from larger changes.

| Flat margin in cents | Nearest | Later |
| ---: | --- | --- |
| 0.1 | 70,854 → 70,827 → 70,827 | 61,200 → 61,150 → 61,170 |
| 0.25 | 61,782 → 61,758 → 61,758 | 52,469 → 52,427 → 52,447 |
| 0.5 | 52,034 → 52,044 → 52,045 | 42,828 → 42,810 → 42,831 |
| 1.0 | 38,721 → 38,728 → 38,723 | 31,091 → 31,068 → 31,086 |

These natural movements include vibrato, beating, drift and changes in relative harmonic amplitudes. The fixed references cannot establish a player's intention. Controlled pitch shifts and beating stimuli have separate results.

## Independent reference ticks

The [tick table](tick-summary.csv) covers 493,614 eligible reference ticks, including 72,651 with no tracked reading. Across all starts, 69 tick errors changed from dev14. Of these, 27 moved closer and 42 moved farther from the source estimate. The comparisons use 44,982 runs of six or more eligible consecutive ticks. Arrivals require three in-band readings. Departures require three consecutive tracked readings outside tolerance after the shared reference arrival. The counts below describe natural tones, separate from deliberate tuning.

| Tolerance in cents | Within | Gained vs dev14 | Lost vs dev14 | Arrived | Departed |
| ---: | --- | ---: | ---: | --- | --- |
| 1 | 157,808 → 157,806 → 157,802 | 3 | 7 | 17,319 → 17,319 → 17,319 | 1,307 → 1,307 → 1,307 |
| 5 | 322,506 → 322,511 → 322,506 | 1 | 6 | 34,169 → 34,170 → 34,169 | 973 → 973 → 973 |

The [paired ticks](ticks.csv) show five fewer electric guitar readings and one more trombone reading within one cent than dev14. At five cents the net changes were four fewer for horn, one fewer each for trombone and trumpet and one more for bowed violin. These changes concern pitch accuracy within the selected note.

The [native-only tick table](error-summary.csv) is a subset with 229,790 eligible ticks before introducing extra alignments or family balancing. Within 1 cent it recorded 73,719 → 73,717 → 73,714 hits. Within 5 cents it recorded 153,288 → 153,291 → 153,288. The [late-event table](decay.csv) retained 4,728 blank runs and 1,054 incorrect runs including 330 upper-partial runs. These catalog-based runs are not independent recordings.

The [low register](low-notes.csv) contains 11,520 starts from 572 excerpts of 28 instruments. This subset uses the fundamental and agreeing upper orders independently, with a second, longer pair of windows to accommodate deep pitches.

| Windows in ms | Reference | Tracked ticks | Within 1 cent | Within 5 cents |
| --- | --- | ---: | --- | --- |
| 100/160 | root | 17,869 | 4,223 → 4,223 → 4,223 | 12,116 → 12,116 → 12,116 |
| 100/160 | upper | 26,857 | 5,648 → 5,648 → 5,648 | 19,141 → 19,141 → 19,141 |
| 360/500 | root | 28,901 | 7,567 → 7,563 → 7,563 | 19,632 → 19,632 → 19,632 |
| 360/500 | upper | 27,407 | 6,242 → 6,242 → 6,242 | 19,889 → 19,889 → 19,889 |

## Pitch publication and strobe

Only the published MONO frequency changed in the [primary observations](three-edits.csv). The [recapture](three-rings.csv) includes every changed start relative to either baseline and a shared archive reference. All four optical strobe channels matched on 1,002 starts covering 71,175 callbacks per build. A separate [dev13](strobe-reference-dev13.csv) and [dev14 sample](strobe-reference.csv) replayed one start per input route on every excerpt, including starts whose MONO digest did not change. All 6,494 pairs matched dev15. After removing 99 duplicated starts, direct comparisons of all four harmonic channels cover 7,397 distinct starts and 515,374 callbacks per version. The new [full dev15 strobe capture](strobes.csv.gz) stores per-start digests of 4,841,472 callbacks for future comparison. Historical strobe data are limited to the recapture, sample and dedicated panels.

| Baseline | Changed starts | Excerpts | Revised readings | Largest absolute change in cents |
| --- | ---: | ---: | ---: | ---: |
| dev13 | 416 | 145 | 519 | 1.4911 |
| dev14 | 102 | 20 | 264 | 10.7352 |

The [diagnostic replay](limits-summary.csv) examined every start differing from dev14. All 102 paired starts reproduced the production MONO hashes with instrumentation enabled. The input gain counters and all observed values through the shared Kalman output matched on 4,705 filter updates.

The [waveform estimates](local-summary.csv) below apply only to readings differing from dev14. The longer pair uses windows of 100 and 160 ms. The shorter pair uses 36 and 60 ms with supporting partials. The center variants place the guide 1.5 hops earlier. The clip mean gives every supported excerpt equal weight. Each estimate has its own subset of supported readings.

| Estimate | Readings | Closer | Farther | Clips closer | Clips farther | Clip mean absolute error in cents |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| long | 264 | 101 | 163 | 6 | 14 | 5.0173 → 4.1926 → 4.9453 |
| short | 202 | 65 | 137 | 3 | 13 | 6.1032 → 5.1212 → 6.1032 |
| center_long | 264 | 62 | 202 | 3 | 17 | 6.6847 → 5.4980 → 6.5799 |
| center_short | 202 | 15 | 187 | 0 | 16 | 8.2787 → 6.7956 → 8.2787 |

### Plateaus on trombone D4

The [instrumented replay](plateau.csv) covers the three timing offsets that showed new one-reading reversals above 3 cents in dev14. All come from one D4 trombone vibrato recording with direct 44.1 kHz input in Basic Strong. The table lists the onset of a plateau in samples, then the local spectral guide and published errors relative to D4 at sample 44,100. The final column reports the largest absolute adjacent step in each eight-reading interval. A larger step may be the first accurate reading of a new plateau. The local guide can also change during true vibrato.

| Offset | dev14 start | dev15 start | Guide in cents | dev14 in cents | dev15 in cents | Maximum step in cents |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 233 | 45,150 | 43,050 | +1.567 | -7.461 | +2.757 | 10.244 → 9.313 |
| 350 | 45,150 | 43,050 | +1.690 | -8.091 | +2.644 | 10.913 → 9.956 |
| 817 | 45,150 | 45,150 | +2.182 | -7.881 | -7.881 | 10.806 → 10.806 |

At offsets 233 and 350 the tracker reached the plateau two callbacks earlier, about 47.6 ms. At offset 817 the same 10.806-cent step remains. Removing a back-and-forth movement does not eliminate every large step.

### Root support for alternate phase estimates

An exploratory screen of a discarded candidate stopped after 8,364 priority starts. Its 80 edited starts removed 19 excursions above one cent and added ten. Of these additions five came from Kawai D♯2, four from felt upright A1 and one from felt upright A♯1. The last also exceeded three cents. This early sample favored previously edited streams and cannot estimate prevalence on the full bank. The tables in this report use the final engine replay from the beginning.

A [diagnostic replay](upper-streams.csv) revisited those three recordings at both sample rates with ten native input and gain combinations per recording. It also replayed the mirrored reversal on Iowa D♭2 with the three long-panel modes. Each [support reading](upper-support.csv) met the initial harmonic conditions. The table shows root slope spread and stretch-compensated residuals for harmonics three to five, all in cents. Multiple readings can come from the same input.

| Recording | Readings | Root spread | Third | Fourth | Fifth | Published |
| --- | ---: | --- | --- | --- | --- | ---: |
| Kawai D♯2 | 5 | 11.86 to 11.86 | 2.42 to 2.43 | 1.33 to 1.34 | 0.55 to 0.56 | 0 |
| Felt upright A1 | 4 | 2.92 to 174.08 | -2.97 to -2.07 | 2.68 to 2.79 | 1.07 to 1.47 | 0 |
| Felt upright A♯1 | 12 | 7.02 to 75.05 | -0.83 to -0.54 | 1.44 to 1.81 | -1.75 to -0.99 | 0 |
| Iowa D♭2 mirror | 28 | 0.11 to 4.76 | 1.72 to 2.13 | -0.03 to 0.47 | -0.09 to 0.22 | 28 |

The revised condition requires a measurable root with spread at most five cents, an absolute slope conflict of four to twenty cents and at least two upper estimates within one cent after stretch compensation. It excluded the isolated corrections on all 30 natural starts above. Their full MONO outputs matched dev14. In the Iowa example harmonics four and five agreed throughout the 28 proposals. This is a controlled pitch transformation, so the three settings reuse one source. Direct input bypasses the emulated microphone gain. Both input routes use the MIC engine profile.

Across all 69,390 primary starts, replay of changed publications found 0 readings from this estimate on 0 starts and 0 excerpts. An existing lock that emitted the exact same frequency may leave no change in the archived output. These observations test the selection rule on the observed cases. They cannot establish whether every correctable weak or beating root will reach the gate.

## Adjacent motion

The [threshold counts](thresholds.csv) cover 2,421,436 adjacent same-target steps and 2,350,058 triples. A reversal is the distance of the center reading outside the interval between its two neighbors. Added and removed count [paired threshold crossings](crossings.csv) relative to dev14.

| Event | Above in cents | dev13 | dev14 | dev15 | Added | Removed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| step | 0.05 | 1,430,227 | 1,429,773 | 1,429,805 | 38 | 6 |
| step | 0.1 | 1,175,907 | 1,175,455 | 1,175,494 | 50 | 11 |
| step | 0.25 | 797,547 | 797,415 | 797,348 | 42 | 109 |
| step | 1.0 | 275,327 | 275,414 | 275,361 | 58 | 111 |
| step | 3.0 | 85,845 | 85,852 | 85,845 | 4 | 11 |
| step | 5.0 | 38,876 | 38,877 | 38,876 | 2 | 3 |
| excursion | 0.05 | 190,179 | 190,006 | 189,915 | 35 | 126 |
| excursion | 0.1 | 142,753 | 142,589 | 142,511 | 37 | 115 |
| excursion | 0.25 | 81,751 | 81,740 | 81,672 | 29 | 97 |
| excursion | 1.0 | 16,499 | 16,522 | 16,500 | 1 | 23 |
| excursion | 3.0 | 3,153 | 3,156 | 3,153 | 0 | 3 |
| excursion | 5.0 | 973 | 973 | 973 | 0 | 0 |

### Same-event recovery

The [paired events](excursion-outcomes.csv) use exact sample positions. Restored and unresolved split the additional reversals in dev14. New reversals and removals compare dev15 with intervals where both baselines agreed. Lost and retained gains split dev14 improvements. The same event may exceed several thresholds.

| Limit in cents | Restored | Unresolved | New | Removed | Lost gain | Retained gain |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.0 | 23 | 0 | 1 | 0 | 0 | 0 |
| 3.0 | 3 | 0 | 0 | 0 | 0 | 0 |

| Instrument above 1 cent | Restored | Unresolved | New | Removed | Lost gain | Retained gain |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| AltoSaxVibrato | 5 | 0 | 0 | 0 | 0 | 0 |
| ElectricGuitar | 0 | 0 | 1 | 0 | 0 | 0 |
| Trombone | 17 | 0 | 0 | 0 | 0 | 0 |
| Trumpet | 1 | 0 | 0 | 0 | 0 | 0 |

#### Electric guitar D3

The new reversal occurred on `plk_eg_050_040` in the balanced panel, 48 kHz, emulated microphone input, Pro Strong, pad 127. The [diagnostic trace](limits-frames.csv) places it at sample 54,912, 641.35 ms after the nominal onset. The corrected reading changed from −1.065 to −2.556 cents relative to the selected pitch. The neighboring readings were −1.004 and −1.122 cents in both builds. This created a one-reading reversal of 1.434 cents. The [long-window estimate](local.csv) favored dev14 at the callback, with absolute errors of 0.234 and 1.257 cents respectively. At 1.5 hops earlier it favored dev15, with errors of 1.139 and 0.352 cents. Neither short-window estimate had sufficient support. The isolated movement is clear. Its exact pitch accuracy remains uncertain.

### Short cumulative movement

These [overlapping windows](span.csv) distinguish a smaller one-reading excursion from a retreat spread over multiple readings. Retreat compares one initial step with the net movement over the indicated number of following hops. Opposing travel is the lesser of summed upward and downward movement across the indicated number of hops. Both definitions reproduce the original three-reading score at the shortest duration. Each column follows dev13 → dev14 → dev15.

| Measure | Hops | Windows | Above 1 cent | Above 3 cents | Above 5 cents |
| --- | ---: | ---: | --- | --- | --- |
| retreat | 1 | 2,350,058 | 16,499 → 16,522 → 16,500 | 3,153 → 3,156 → 3,153 | 973 → 973 → 973 |
| retreat | 2 | 2,281,963 | 29,763 → 29,833 → 29,766 | 4,885 → 4,894 → 4,885 | 1,508 → 1,508 → 1,508 |
| retreat | 3 | 2,215,870 | 38,324 → 38,389 → 38,327 | 6,627 → 6,636 → 6,627 | 2,117 → 2,117 → 2,117 |
| retreat | 4 | 2,150,952 | 45,689 → 45,757 → 45,693 | 8,547 → 8,557 → 8,547 | 2,699 → 2,699 → 2,699 |
| opposing | 2 | 2,350,058 | 16,499 → 16,522 → 16,500 | 3,153 → 3,156 → 3,153 | 973 → 973 → 973 |
| opposing | 3 | 2,281,963 | 46,747 → 46,832 → 46,752 | 8,719 → 8,740 → 8,719 | 2,863 → 2,866 → 2,863 |
| opposing | 4 | 2,215,870 | 83,022 → 83,183 → 83,030 | 17,247 → 17,283 → 17,247 | 6,147 → 6,153 → 6,147 |

The four-hop opposing travel count above one cent fell by 153 relative to dev14. It remained eight above dev13. Four-hop retreats fell by 64 and remained four above dev13. These are overlapping windows and cannot be added to the one-reading counts.

## Auxiliary checks

All [24,693 auxiliary trials](control-versions.csv) retained their detection sequences. Of 16 auxiliary tables, 13 matched dev13 and 15 matched dev14 by content. See [cell-level changes](control-edits.csv). The 10,504 reference and detuning probes used 99 A4 references, including 390 and 490 Hz. All trial summaries matched. 

The [treble level panel](level-summary.csv) covered 6,240 starts across 520 excerpts. The revised MONO digests were recaptured for 39 treble-level and 2 extra-offset streams with the three host builds. All four strobe tracks matched.

The [ocarina](ocarina-streams.csv) and [muted trumpet](muted-streams.csv) panels tested another 324 and 864 starts with shifted input alignments. The four strobe channels matched on every callback. Ocarina reversals above 1 cent numbered 26 → 28 → 26 across 2,988 triples. Muted trumpet reversals above 1 cent numbered 204 → 206 → 204 across 32,651 triples. Above 3 cents, counts were 0 → 0 → 0 and 9 → 9 → 9, respectively. The [alignment trace](alignment-crossings.csv) identifies the thresholds crossed and the active pitch adjustments on neighboring readings.

[Longer windows](alignments.csv) require all readings to be valid centers in the original alignment panel. This narrower support excludes windows whose neighbors extend beyond the focus region. Compare counts within rows. The original single-reading alignment counts above retain the larger support.

| Panel | Hops | Windows | Above 1 cent | Above 3 cents | Above 5 cents |
| --- | ---: | ---: | --- | --- | --- |
| ocarina | 2 | 2,340 | 26 → 28 → 26 | 0 → 0 → 0 | 0 → 0 → 0 |
| ocarina | 3 | 2,016 | 86 → 90 → 86 | 0 → 0 → 0 | 0 → 0 → 0 |
| ocarina | 4 | 1,692 | 141 → 145 → 141 | 0 → 0 → 0 | 0 → 0 → 0 |
| muted | 2 | 30,776 | 185 → 187 → 185 | 5 → 5 → 5 | 0 → 0 → 0 |
| muted | 3 | 29,865 | 614 → 620 → 614 | 30 → 30 → 30 | 0 → 0 → 0 |
| muted | 4 | 28,976 | 1,220 → 1,228 → 1,220 | 83 → 83 → 83 | 2 → 2 → 2 |

### Execution note

The first range wrapper reported a shell parsing error after the range process had completed and written all 10,504 trials. The full replay also finished its 69,390 captures before the wrapper stopped. The final runner passed a syntax check. The scorer was restarted on the completed, immutable native captures. Each digest was rechecked against the matching input and core. Both range tables, containing 10,504 summaries and 220,574 exported readings, match the earlier archives. The portable verifier passed.

This study uses host-engine callbacks. It does not measure latency or acoustic performance on a physical phone.

