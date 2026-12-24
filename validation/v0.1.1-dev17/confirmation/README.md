# Independent confirmation of the amended MONO build

The 120-recording panel shows **no change in departures, sustained excursions, unresolved trials, arrivals, final confirmations or strict holds**. Three upward trials had higher mean absolute error. The earlier 48-file panel recovered one strict hold. These results support a narrow fix on the tested material. They do not demonstrate a general improvement in settling.

[Build and review record](freeze.txt) · [Initially reviewed files](initial-review.csv) · [Input ledger](inputs.csv) · [All movements](movements.csv.gz) · [Controls](controls.csv.gz) · [Changed callbacks](callbacks.csv.gz) · [Adverse rows](rejected/initial/adverse.csv.gz)

## Study groups

The preliminary selection was revised after a separate oscillating-gap challenge. Before revision, only native replay and edit counts on three of these files had been examined. The amended build was fixed on 24 December 2026 at 13:06:30 KST. Both runs use the same input ledger, a common dev15 control and a dev16 comparison. The three files are reported separately. The 117-file and 105-file groups have equal movement counts because three targeted recordings have the same weight as fifteen balanced recordings. Their membership differs.

The event counts in this table apply to both dev16 and the amended build. Each movement has at most one event per column. Eligibility requires sufficient supported observations after arrival. An unresolved trial has a sustained error above one cent after arrival and lacks a strict final triple.

| Group | Files | Movements | Arrived | Eligible | Departed | Unresolved | Final triple | Hold |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 120 | 38,880 | 18,072 | 17,554 | 3,007 | 1,126 | 15,102 | 6,174 |
| Previously unopened | 117 | 36,180 | 15,897 | 15,386 | 2,955 | 1,126 | 12,963 | 5,069 |
| Initial review | 3 | 2,700 | 2,175 | 2,168 | 52 | 0 | 2,139 | 1,105 |
| Exclude duet and off-grid overlap | 105 | 36,180 | 15,717 | 15,256 | 2,745 | 1,064 | 13,041 | 5,069 |
| Both exclusions | 102 | 33,480 | 13,542 | 13,088 | 2,693 | 1,064 | 10,902 | 3,964 |
| Down | 120 | 19,440 | 9,478 | 9,248 | 1,587 | 522 | 7,837 | 3,300 |
| Up | 120 | 19,440 | 8,594 | 8,306 | 1,420 | 604 | 7,265 | 2,874 |

The 96 balanced recordings contribute 17,280 movements. The 24 targeted classical guitar and hang drum recordings contribute 21,600 movements with five fractional starts. All 30 changed movements were in the targeted hang drum group. The complete [summary](summary.csv) separates the signs within every family and also reports results by mode, size, path and individual recording. The two groups have unequal weighting. Avoid comparing raw counts as equivalent family rates.

| Family | Files | Movements | Eligible | Departed | Unresolved | Sustained >5 c | Hold |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bowed | 12 | 2,160 | 1,283 | 505 | 188 | 20 | 109 |
| Brass | 12 | 2,160 | 1,306 | 411 | 190 | 4 | 416 |
| Free reed | 12 | 2,160 | 1,636 | 222 | 70 | 8 | 910 |
| Organ | 12 | 2,160 | 1,361 | 158 | 16 | 0 | 403 |
| Piano | 12 | 2,160 | 872 | 117 | 16 | 0 | 259 |
| Pitched percussion | 24 | 12,960 | 2,636 | 174 | 46 | 2 | 911 |
| Plucked | 24 | 12,960 | 6,717 | 937 | 391 | 62 | 2,360 |
| Woodwind | 12 | 2,160 | 1,743 | 483 | 209 | 2 | 806 |

## Error and support

The 38,880 movements share 1,296 controls. No control changed between dev16 and the amended build. The [cross-guide scores](guides.csv) retained the same event counts. On the common dev15 guide, both builds had 654,000 valid observations in the 100–600 ms window. Mean absolute error rose from 1.118301 to 1.118310 cents. The [19,440 signed pairs](pair-summary.csv) supplied 294,331 simultaneous source-time samples. Mean absolute midpoint displacement changed from 0.552751 to 0.552743 cents and differential response error from 0.913436 to 0.913445 cents.

All 30 [changed movements](changed.csv.gz) lacked arrival in both builds. Of the 48 edited callbacks, 27 were on plk_han_062_008 at 626.02–644.54 ms after the stop. These were outside the original scoring window. There were no added or removed adjacent steps above five cents on common support, including the longer comparison from movement onset. The other 21 edits fell within the window on three Standard-mode trials. Each had 21 valid readings.

| File | Path | Turn | Start pad | dev16 MAE | Amended MAE |
| --- | --- | ---: | ---: | ---: | ---: |
| plk_han_065_022 | Quick | +3 c | 899 samples | 2.7502 c | 2.7611 c |
| plk_han_072_044 | Through dip | +0.5 c | 645 samples | 0.3633 c | 0.4418 c |
| plk_han_072_044 | Through dip | +0.75 c | 645 samples | 0.4742 c | 0.6517 c |

In [20,000 file-cluster resamples](uncertainty.csv), changes in all primary event counts were zero, including after omitting any single source. This describes observed data only. The cumulative absolute error increased by 5.606 cent-readings with a percentile interval from 0 to 16.590. Excluding plk_han_072_044 leaves an increase of 0.228 cent-readings. The earlier detection bank can include the same upstream files. Neither the bootstrap nor the overlap exclusions establish performance on unobserved instruments or devices.

## What was executed

The [stream ledger](streams.csv.gz) covers 40,176 dev16 streams and 2,586,144 callbacks. Each generated input was checked against its preflight digest. Both final builds preserve the original first root publication conditions. Before that first publication, no continuation or dominance weighting is reachable. The [native source inventory](entry-files.csv) and the reproduction protocol describe the exclusion proof.

The amended production probe replayed all 199 dev16 streams containing an accepted root publication. The preset independent audit included 708 inputs, two of which were also positives. This gives 905 native candidate replays in total. Every one of the 706 audited negatives was byte-identical. The other 39,271 negative results are inferred from unchanged entry conditions. Every directly paired stream retained all 29 fields outside the final pitch estimate. A protocol that changes entry or tracking needs a new proof or full replay.

## Component and independent checks

- In [16 controlled gap trajectories](gaps.csv) the largest amended step was 0.57501 cents. The candidate and phase estimates came from signal analysis. The carrier gap and entry velocity were prescribed.
- Across [72 shifted challenge cases](shift-events17.csv), dev16 had 95 adjacent steps above five cents and the amended build had 23. All 23 are present in the candidate and prescribed carrier. The largest remaining steps after excluding these inherited changes were 4.98522 cents on the bend and 4.49732 cents on second-line takeover. The [development arms](rejected/component-trials-summary.csv) include the rejected 12-cent extension and later variants. The amended build separately addresses repeated boundary crossings with strong competition.
- In the [previous 48-file study](prior/paired-scores.csv.gz), 1,440 movements retained 782 arrivals, 752 eligible trials, 122 departures, 34 unresolved trials, two sustained excursions above five cents and 627 final confirmations. Strict holds increased from 247 to 248. The sole recovery was the Standard −2.4-cent through-dip trial on plk_han_062_009. Arrival moved from 320.14 to 201.09 ms and time outside tolerance fell from 119.05 to 47.62 ms. Five streams reverted to their dev15 bytes, accounting for [25 changed callbacks](prior/changed-callbacks.csv). The 2,280 jobs retained 166,028 timestamps and passed all 120 irregular input-block repeats.
- All [216 harmonica interruption streams](interrupt17.csv) matched dev16 exactly. The [tail study](horizon-summary.csv) confirms 112 strict returns among 163 supported 900 ms triples at original speed and 95 among 162 supported 1,200 ms triples with explicit retiming. Both panels contain 192 movements. No endpoint result changed. The original clips cannot cover a full 1,200 ms after a nonzero movement stop at original speed.

- The [calibrated matrix](calibration-summary.csv) adds 480 full-length synthetic streams and 48,480 callbacks, including 32 irregular-block repeats per build outside the frame total. All dev16 and amended streams were byte-identical. Among 480 jobs, 468 and 472 supported the 900 and 1,200 ms triples respectively. Strict confirmations were only 66 and 74. Weak roots, evolving envelopes, vibrato and near-cancellation remain difficult in this protocol. Unchanged traces do not imply good absolute accuracy.

The compact [initial-to-amended comparison](rejected/initial/README.md) preserves the first candidate's aggregate results, changed inputs and adverse cases without duplicating identical reserve traces.
