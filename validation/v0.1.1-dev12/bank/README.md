# MONO detection on recorded instruments

[Replay and scoring](../../../tests/v0.1.1-dev12/bank/README.md) · [All instruments by version](three-versions.csv) · [Coverage](coverage.json)

Dev12 was replayed on a host using the candidate native core. The [source check](input.log) verified all 12,988 input buffers. The [historical checks](baseline.log) read the saved dev10 and dev11 runs and verified every primary stream, nine primary tables and 16 control tables for each version. The dev9, dev10 and dev11 records are identical for this bank. Some detailed comparisons therefore use dev9 as their common reference. The separate tuning studies contain differences between versions.

## Detection

All 69,390 primary starts retained their original note labels and acquisition times. The native output differed on 17 starts covering 11 excerpts. These changes affected 25 of 4,841,472 callbacks, all in reported MONO frequency. The maximum change was 1.248 cents. The [three-build recapture](three-rings.csv) checked all four harmonic channels directly on those 17 starts. Every channel matched on all 1,209 callbacks across dev10, dev11 and dev12. See the [primary digests](paired-hashes.csv), [timing and labels](bank-pairs.csv) and [affected recordings](changed-clips.csv).

| Family | Starts | Correct lock | Empty | Wrong run | Octave run | Median lock time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bowed | 11,808 | 10,546 | 771 | 1,332 | 608 | 185.9 ms |
| Brass | 8,352 | 7,550 | 738 | 388 | 102 | 166.7 ms |
| Free reed | 1,314 | 1,300 | 0 | 18 | 18 | 137.6 ms |
| Organ | 1,458 | 1,168 | 29 | 456 | 349 | 156.8 ms |
| Piano | 11,484 | 10,314 | 891 | 202 | 22 | 164.7 ms |
| Pitched percussion | 8,406 | 5,782 | 1,446 | 911 | 258 | 143.5 ms |
| Plucked | 11,466 | 8,898 | 1,753 | 722 | 344 | 167.3 ms |
| Woodwind | 15,102 | 14,568 | 252 | 877 | 415 | 140.9 ms |
| **All** | **69,390** | **60,126** | **5,880** | **4,906** | **2,116** | **158.7 ms** |

[Acquisition](summary.csv) covers 3,247 excerpts from 2,577 distinct upstream files, 71 instrument groups and eight families. Each excerpt contributes multiple combinations of gain, sample rate, suppression and initial offset. A nominal lock needs three successive readings within 50 cents of the catalog note. Wrong runs and octave runs also require three successive readings. Counts overlap. Empty means no tracked reading during the scoring interval. Catalog labels do not account for drift, vibrato or the full decay of a note.

For C6–C8, 9,090 of 10,944 starts reached a nominal lock. There were 1,427 empty starts, 558 wrong runs and 198 octave runs. [Follow-up](instrument-pairs.csv) held the interval after the original lock fixed. Across all frequencies, 45,813 of 60,100 starts with at least three remaining callbacks stayed continuously on the nominal note.

## Fine motion

The [new check](microsteps.csv) scored the recorded streams from each version independently. The [counts](microsteps.log) cover 2,421,436 adjacent same-target pairs and 2,350,058 triples. A one-frame excursion is the distance of the center pitch outside the interval of its neighbors. Thresholds are strict. Counts include intentional motion, natural vibrato and beating. These results alone cannot establish beat rejection.

| Threshold in cents | Steps dev10 and dev11 | Steps dev12 | Excursions dev10 and dev11 | Excursions dev12 |
| --- | ---: | ---: | ---: | ---: |
| 0.05 | 1,428,735 | 1,428,736 | 189,566 | 189,558 |
| 0.10 | 1,174,670 | 1,174,669 | 142,251 | 142,239 |
| 0.25 | 796,966 | 796,962 | 81,533 | 81,521 |
| 1.00 | 275,311 | 275,309 | 16,486 | 16,481 |
| 3.00 | 85,845 | 85,844 | 3,153 | 3,153 |
| 5.00 | 38,876 | 38,876 | 973 | 973 |

The [local results](neighbor-summary.csv) separate added and avoided crossings at the same sample. [Contiguous runs of corrections](excursions.csv) describe displacement outside both endpoints, which can increase even if individual frames have fewer reversals. Near [note boundaries](boundary-steps.csv), 1,802 of 22,008 same-target pairs exceeded 5 cents. The 666 adjacent-semitone pairs and 236 wider leaps kept their original steps.

## Fixed acoustic references

[All initial alignments](all-starts.csv) yielded 493,614 reference ticks with 72,651 missing readings, unchanged. [Seven readings](all-starts-changes.csv) changed. Two moved closer to the guide and five moved farther away. The count within 1 cent fell from 157,800 to 157,798. Both losses came from two offsets of a single bass trombone A♯2 recording at the 1,050 ms tick. The count within 5 cents remained 322,505. [Arrival and departure scores](all-starts-timing.csv) matched across 44,982 eligible reference segments at both thresholds. These examples cover naturally played notes. The controlled tuning benchmarks measure deliberate pitch changes separately.

## Changes by source

| Instrument | Note | Starts changed | Readings changed | Largest absolute edit in cents | Net steps over 1 cent | Net excursions over 1 cent |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Alto saxophone with vibrato | D4 | 2 | 2 | 0.724 | 0 | -2 |
| Alto saxophone with vibrato | G4 | 2 | 2 | 0.344 | 0 | 0 |
| Bass trombone | C♯2 | 2 | 4 | 0.647 | 0 | 0 |
| Bass trombone | A♯2 | 2 | 2 | 0.960 | 0 | 0 |
| Tenor trombone | E3 | 2 | 4 | 0.777 | -3 | -3 |
| Felt upright | D1 | 1 | 1 | 0.507 | 0 | 0 |
| Muted horn | D♯3 | 1 | 3 | 1.248 | +2 | 0 |
| Oboe | D5 | 2 | 2 | 0.613 | 0 | 0 |
| Trumpet | F4 | 1 | 1 | 0.416 | -1 | 0 |
| Tuba | A♯1 | 1 | 2 | 0.424 | 0 | 0 |
| Button accordion | F♯4 | 1 | 2 | 0.382 | 0 | 0 |

The [source guides](guide-by-clip.csv) include callback-centered estimates and estimates 1.5 hops earlier. The [upper partial and root checks](all-partials.csv) and [stiff-string fit](piano-fit.csv) are exploratory checks added after the first edited clips appeared. A blank field indicates insufficient support. Results from the same recording under multiple conditions are correlated.

On the first D1 upright edit, the absolute difference from the [stiff-string estimate](piano-fit.csv) based on orders 3–7 fell from about 6.06 to 5.56 cents. For button accordion F♯4, the 44.1 kHz direct Strong readings near 643 and 667 ms moved farther from the long source guide by 0.38 and 0.05 cents. The muted horn D♯3 reading illustrates disagreement between references. At 44.1 kHz in direct Strong mode, 100 and 160 ms windows placed three edited readings closer on average to the root, yet farther from the agreeing upper partials. The direction of an accuracy change therefore depends on how a time-varying sound is measured.

The [local comparisons](local-summary.csv) below cover only altered readings with sufficient spectral support. Each window may have a different denominator. The timing of the source reference influences the direction of the change.

| Reference | Supported readings | Closer | Farther | MAE dev10 and dev11 | MAE dev12 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Long, at callback | 15 | 5 | 10 | 3.738 cents | 3.943 cents |
| Short, at callback | 7 | 0 | 7 | 3.805 cents | 4.164 cents |
| Long, 1.5 hops earlier | 13 | 11 | 2 | 2.402 cents | 2.040 cents |
| Short, 1.5 hops earlier | 8 | 3 | 5 | 2.221 cents | 2.162 cents |

## Additional controls

- [Low-note references](bass-grid.csv) compare the root and agreeing upper partials with two pairs of analysis windows. The 11,520 starts are a subset of the main bank.
- [Controls](controls.csv) add 24,693 starts across transformed recordings, extreme note boundaries, treble levels, overlap and decay. Fifteen of 16 control tables matched in content, including all 6,240 treble level tests. The [control hashes](control-hashes.csv) show a single changed digest in the [overlapping flute pair](pair-edits.csv). One reading rose 0.535 cent about 17.87 ms into the higher note. All three versions reached stable recognition in 160.726 ms. The tracked labels and aggregate recognition metrics matched.
- [Ocarina](ocarina-summary.csv) and [muted trumpet](muted-summary.csv) cover 324 and 864 starts, respectively. All four harmonic channels matched. Ocarina MONO outputs matched. One [muted trumpet reading](muted-full-edits.csv) changed by +0.529 cent at 1,193 ms. All 32,651 focused trumpet triples between 80 and 1,100 ms remained unchanged. Repeated alignments of the same recording are correlated. The ordinary bank hashes cover MONO only. Android display behavior and device latency are outside this test.
