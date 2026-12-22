# Whole-bank replay and late errors

[Replay recipe](../../../tests/release18/README.md) · [Reference](reference.csv) · [Matched counts](summary.csv) · [Family totals](families.csv) · [Upstream source effects](sources.csv) · [Every classification change](frames.csv)

## Population and scoring

The existing expanded bank contains 3,247 distinct audio clips from 2,577 upstream file hashes. The catalog includes 1,183 VSCO2, 978 Iowa, 420 FreePats, 352 MetaPiano and 314 VCSL clips. There are 71 instrument or technique labels in eight families. All are included. The excerpts extend up to 1.2 s after the attack. There is no score beyond the last available sample. Other collections, including the separate private recordings, are outside these denominators.

| Conditions | Clips | Replays per clip in this row | Trials |
|---|---:|---:|---:|
| Native onset, all ten signal paths | 3,247 | 10 | 32,470 |
| Eight additional onset positions in all ten paths | 152 | 80 | 12,160 |
| Eight additional positions on one rotating path | 3,095 | 8 | 24,760 |
| Historical comparison | 3,247 | Varies | 69,390 |
| Additional unique trials in the 24-source extension | 21 | 72 | 1,512 |
| Union of historical and additional trials | 3,247 | Varies | 70,902 |

The ten paths use 44.1 and 48 kHz, with five conditions per rate. Direct sends the decoded signal at its original level to the MIC algorithm in Standard or Basic Strong. The simulated microphone path attenuates by 42 dB then applies block pre-gain and clipping in Standard, Pro Strong or Basic Strong. This does not reproduce a specific physical microphone. The offsets are rounded ninths of the analysis hop. The 152-clip group was fixed previously from the v016 pilot and instrument controls. Assignments for the other 3,095 rotate within each instrument. Each clip sees every start phase somewhere. All combinations on all sources would be 292,230 trials. The union covers part of that cross product. Correlated replays are not independent recordings.

The archived [v017 results](../../v017/decay/) supply the original note marks. Each native v018 stream has a [hash](stream-hashes.csv.gz), as do the additional historical starts. [Changed rows](changed.csv) contain the three v017 substrings followed by the complete v018 string. An unchanged row is represented by the original archive. The symbols use a nominal guide of A4 = 440 Hz to preserve the historical comparison.

- A plus means strictly within 50 cents of the catalog note. A minus means blank.
- Lowercase u or d is within 100 cents of one octave up or down. Uppercase indicates two octaves. The remaining voiced errors are x.
- Lock requires three consecutive plus signs within the stated window. Bad run requires three consecutive off-guide readings. A trial can have both. Empty means no voiced result over that window.
- Initial covers 0 to less than 500 ms. The primary late window covers 500 to less than 1,000 ms, 21 readings per trial on 2,984 unflagged clips of sufficient length. The 207 remaining short clips and 56 flagged clips are included in full-panel counts. Whole covers the entire available excerpt.
- A nominal miss can be caused by genuine detuning or a questionable label. A match to this band alone gives no cent-level guarantee. The separate measured-frequency checks below and [shifted tests](../controls/README.md) address that distinction.

## Historical 69,390-trial panel

There are 3,416,735 aligned output positions. The 114 changed classification strings cover 34 clips and 995 changed positions. Of 982 removed errors, 973 become on-guide and nine become blank. Thirteen blanks become on-guide. No on-guide position is lost. Blanks fall by four overall from 918,744 to 918,740. Octave errors fall from 44,344 to 44,070. Whole-window locks gain 43 with zero losses. No new sustained wrong trial appears. These counts use the historical nominal test and exclude the extra dense trials.

| Family | Clips | Trials | Wrong readings, 17 → 18 | Three-reading locks, 17 → 18 |
|---|---:|---:|---:|---:|
| Bowed | 500 | 11,808 | 16,093 → 16,087 | 10,546 → 10,546 |
| Brass | 436 | 8,352 | 3,516 → 3,489 | 7,548 → 7,550 |
| Free reed | 61 | 1,314 | 679 → 679 | 1,300 → 1,300 |
| Organ | 69 | 1,458 | 15,622 → 15,542 | 1,166 → 1,168 |
| Piano | 574 | 11,484 | 4,365 → 4,364 | 10,314 → 10,314 |
| Pitched percussion | 363 | 8,406 | 16,280 → 15,966 | 5,773 → 5,782 |
| Plucked | 493 | 11,466 | 13,485 → 12,939 | 8,868 → 8,898 |
| Woodwind | 751 | 15,102 | 13,947 → 13,939 | 14,568 → 14,568 |
| All | 3,247 | 69,390 | 83,987 → 83,005 | 60,083 → 60,126 |

Of the 986 additional on-guide positions, 263 are outside the selected 24 clips. With each of the 2,577 upstream files weighted equally, the on-guide fraction improved by 0.0388 percentage points, with a descriptive 95% bootstrap interval from 0.0177 to 0.0658. Thirty-one upstream files gained, none lost. The interval for the change in blanks includes zero.

All 7,339 previously measured [gap positions](gap.csv) retained their classifications, including 583 restored out of 3,862 independently supported positions from the earlier release. [Upright C♯3](upright.csv) retained all 189 on-guide late observations for each of the two 48 kHz direct settings.

## Initial and late windows

| Native onset | v017 | v018 |
|---|---:|---:|
| Initial locks in 32,470 trials | 27,820 | 27,835 |
| Initial off-guide readings | 17,717 | 17,587 |
| Initial blanks | 227,028 | 227,034 |
| On-guide readings in 626,640 primary late positions | 505,684 | 506,065 |
| Off-guide in that window | 10,806 | 10,432 |
| Blank in that window | 110,150 | 110,143 |
| Late trials with a sustained error | 716 | 689 |
| Late trials with a sustained octave error | 458 | 447 |
| Full native clips with three consecutive matches, counting settings | 28,288 | 28,309 |

There were 124 initial wrong-to-correct changes and six wrong-to-blank changes, all six on one Hang F4 in three Strong paths. No correct reading was lost in the native-onset trials. Of the 381 additional late matches, 374 corrected an error and seven filled a blank. Reductions in late errors by family were 233 plucked, 80 pitched percussion, 42 organ, 18 brass and one woodwind. Bowed, piano and free reed totals did not change in this window. By register, the primary late C6–B6 errors fell from 1,091 to 938, including 912 to 759 octave errors, with blanks unchanged at 16,196. C7–C8 errors stayed at 203 and blanks at 15,791. A0–B1 counts also remained unchanged. The 15 new initial locks were nine plucked, four pitched percussion and two organ trials. None of the prior initial locks arrived later. The [arrival table](arrival.csv) identifies native runs with changed first lock timing and includes gained and lost events separately.

## Fresh late screen

The [prior study](../../../tests/release18/prestudy/results/late-detail.csv) selected runs of at least three consecutive off-guide estimates at or beyond 500 ms. A run may start earlier. It must have a modal integer order between 2 and 8 and three consecutive estimates within 50 cents of that order to qualify as an upper. The stricter check requires a periodic, falling signal with lower-order support and a spectral check against alternative roots. Both use the same waveform, so they can share errors. The procedure was repeated on the full set of native-onset trials.

| Screen | Runs in v017 | Runs in v018 | Clips in v017 | Clips in v018 |
|---|---:|---:|---:|---:|
| All sustained off-guide runs | 1,070 | 1,054 | 252 | 244 |
| Repeated upper order | 346 | 330 | 132 | 124 |
| Falling signal and both checks | 60 | 37 | 24 | 16 |

[Run list](late18.csv) · [Totals by stage and family](late-summary.csv)

All 37 newly screened intervals overlap previously supported intervals on the same source and path. The duration above the screening threshold fell from 18.21 to 7.94 seconds summed over the respective selected intervals. A correction can shorten or split a run and therefore change the waveform window used for support. Use the [fixed-window result](../tails/README.md) for the original errors. That test still finds 42 persistent windows out of 60 and a reduction from 774 to 439 upper-order readings. The two results cannot be added.

## Sensitivity to the starting position

The [dense replay](dense.csv) covers all 24 prior error sources on all 90 combinations and reruns both versions. Of 2,160 trials, 648 overlap the historical comparison. The other 1,512 add 52 locks from 1,025 to 1,077. Across all 2,160, locks rise from 1,487 to 1,563 with 76 gained and none lost. Of 2,173 removed wrong positions, 2,147 became correct and 26 became blank. A further 35 blanks became correct. The [summary](dense-summary.csv) has separate subtotals by source and overlap. In this file, late covers the entire available signal after 500 ms.

## Frequency changes and stability

Of 32,470 native-onset trials, 2,505 had a changed raw stream hash. Replaying those 2,505 with the original code reproduced all archived v017 digests. [Hashes](recapture.csv) · [Changed measurements](measured.csv) · [Accuracy](measured-summary.csv)

The [local analysis](../../../tests/release18/local.py) uses the original, unattenuated waveform. For each changed measurement it estimates the strongest peak within 5% of the catalog frequency in centered 100 and 160 ms Hann windows. Windows move inward at the clip edges. Both peaks must exceed −14 dB relative to their own strongest bin and agree within five cents. The 160 ms peak serves as the comparison line. The detector never receives these estimates. The line is a noisy proxy, especially with pitch modulation, several strings or an ambiguous partial.

Of 74,165 changed positions on 371 clips, 71,254 meet this screen. On that subset, 5-cent matches increase from 60,198 to 61,208 with 1,701 gains and 691 losses. The 50-cent count gains 540 with no losses. The remaining 2,911 lack a sufficiently clear reference. Unchanged positions are deliberately excluded.

On the [common subset](common.csv) of 70,565 changed positions where both engines are within 50 cents of the local estimate, the mean absolute discrepancy fell from 2.6415 to 2.5291 cents. Its median fell from 1.2682 to 1.1526 cents. Per-clip scores are [available separately](common-clips.csv). Woodwinds dominate these observations. Organ contributes only one common clip and its mean error rises from 0.78 to 0.95 cents. A D♯4 alto flute has a local peak around 316 Hz at 954 ms. The Standard 48 kHz direct estimate moved from 315.96 to 313.37 Hz. The measured first order oscillates several hertz within this recording. A smoother tuning center can differ from a moving partial.

The [adjacent-pair diagnostic](quiet-motion.csv) further requires two consecutive changed positions on the same path with a local line moving by at most one cent. Its error columns describe absolute *output step size*, with no correction for the residual movement. Among 49,462 such pairs the mean step fell from 0.363 to 0.341 cents. Steps over five cents fell from 131 to 104. Some families have small increases. This is an offline stability diagnostic on changed outputs. It does not establish physical strobe stability.

The [source table](sources.csv) groups all excerpts and runs by upstream digest. Each row reports the pooled change in percentage points, the equal-source average, its 2.5th and 97.5th percentiles from 4,000 cluster resamples, and a sensitivity check excluding the best contributor. Negative changes in errors and blanks favor the new release. The numbers describe this screened collection.
