# Recorded instruments and controls · 0.1.1-dev4

**All 3,416,735 primary classifications and every first lock matched dev3.** The native engine changed 148 frequency readings on 84 starts from 18 recordings. Most changes were well under a cent. A small subset of bass measurements moved closer to the existing upper-partial guide. A separate fit for piano string stiffness gives mixed results. This bank offers little evidence about the end of longer corrections during actual tuning.

## What ran

The [procedure](../../../tests/v0.1.1-dev4/bank/README.md) verifies 3,247 excerpts from 2,577 source files, all [12,988 PCM buffers](inputs.csv.gz), and the dev3 reference. We checked all 69,390 original stream digests against the dev3 cache and verified its archived tables. The final build directly replayed all 69,390 primary keys and 24,693 auxiliary controls. The primary panel includes 32,470 native starts, 12,160 densely spaced starts and 24,760 balanced starts. All eight instrument families and the 56 review flags remain in the panel. Profiles, input levels and starts on one recording are correlated.

The [first candidate](pilot-summary.csv) stopped during its offset and level panels when the revised build became available. We retained only its 32,470 native starts and 18,453 complete controls for comparison. All [20 corresponding tables](pilot-hashes.csv) matched the revision. No first-candidate outputs were substituted in the final replay. The [final build record](probes/run.json) identifies the portable GCC host core. These tests exclude Android capture hardware and the screen.

The [dev3 duration audit](dev3-lengths.csv) counted 4,841,472 callbacks including lead-in. Of the 69,390 starts, 64,596 contained at least 44 scored callbacks. An unchanged voiced target lasted at least 24 consecutive callbacks on 51,960 starts and 44 on 41,221. These counts do not establish whether the cycle detector fired.

## Detection

The [paired classification audit](bank-pairs.csv) found no new blanks, incorrect runs, octave runs or changes to first-lock time. A lock requires three consecutive correct readings. A later wrong run can occur on the same start. The counts below are identical for both builds.

| Family | Starts | Correct lock | Empty | Sustained wrong | Sustained octave | Changed frequencies |
|---|---:|---:|---:|---:|---:|---:|
| Bowed | 11,808 | 10,546 | 771 | 1,332 | 608 | 0 |
| Brass | 8,352 | 7,550 | 738 | 388 | 102 | 1 |
| Free reed | 1,314 | 1,300 | 0 | 18 | 18 | 0 |
| Organ | 1,458 | 1,168 | 29 | 456 | 349 | 0 |
| Piano | 11,484 | 10,314 | 891 | 202 | 22 | 130 |
| Pitched percussion | 8,406 | 5,782 | 1,446 | 911 | 258 | 0 |
| Plucked | 11,466 | 8,898 | 1,753 | 722 | 344 | 2 |
| Woodwind | 15,102 | 14,568 | 252 | 877 | 415 | 15 |
| **Total** | **69,390** | **60,126** | **5,880** | **4,906** | **2,116** | **148** |

See the [family pairs](families.csv) and [register breakdown](summary.csv). The C6–B6 lock count remained 6,120 of 6,966 and C7–C8 remained 2,970 of 3,978. The [decay checks](decay.csv) retained 306 supported blank runs on 86 clips and 37 supported upper-partial runs on 16 clips. Both detailed tables had the same [digests](paired-hashes.csv) as dev3. On the 84 affected starts both players reproduced the archived outputs, including the exact targets. All four [harmonic records](rings.csv) matched at every one of their 5,975 callbacks.

## Frequency and return to the previous trace

The [ordinary reference](error-summary.csv) was unchanged at all 229,790 fixed observations. Of these, 73,707 were within one cent and 153,286 within five cents. On a separate bass panel of 6,500 observations, [ten values](guide-changes.csv) changed. All ten used upper partials alone. Nine moved closer, and the D1 piano error at 691.7 ms grew from 1.362 to 1.579 cents. Mean absolute error on the ten changed values fell from 2.119 to 1.866 cents. None crossed one or five cents.

Of the [148 frequency changes](changed.csv), 147 were low notes with a maximum shift of 0.5694 cents. The only larger change occurred at the last callback of Iowa non-vibrato flute A4 with a 350-sample offset at 44.1 kHz. The output moved from 443.360 to 443.071 Hz. The step into the last reading eased from 6.878 to 5.750 cents. Two [short upper-partial estimates](edges.csv) favored the new value, but neither long guide covered it. There was no subsequent callback to test its release. It was also the only change among [246 positions](prior-positions.csv) affected in the previous two development builds.

The [112 contiguous runs of differences](excursions.csv) included 109 with a voiced, unchanged target on either side. The other three reached clip boundaries. Among the 109 [steps back to a shared output](steps.csv), mean absolute step increased from 0.187 to 0.196 cents. The maximum increased from 1.040 to 1.133 cents. Three exits exceeded one cent in dev4, all on one B0 piano recording (`meta_023_1`). One exit exceeded one cent in dev3 on a different B0 recording (`meta_023_3`). Neither build had an exit over five cents. These runs are defined by differences between builds. Their edges do not label internal correction state or the end of a player's adjustment.

## Sensitivity of the bass measurements

The [local upper-order check](bass-local.csv) supported 51 of the 147 low readings at the callback. Mean absolute error against its divided-partial median fell from 7.119 to 7.013 cents. A median can be sharp on a stiff string. We added an exploratory [piano fit](piano-fit.csv) after observing that the divided frequencies increased with harmonic order. At the callback it supported 114 of 130 piano changes. Mean absolute error rose from 0.638 to 0.648 cents. Across both window lengths and single-order deletions, 13 readings consistently moved closer, 27 farther, and 74 changed direction depending on the fit. At the earlier center, mean absolute error was about 0.699 cents for both builds on 116 readings. These estimated frequencies cannot establish the intended pitch. The bank does not demonstrate an across-the-board improvement in bass tuning.

## Auxiliary controls

All [24,693 control sequences](controls.csv) and measured outcomes matched dev3. These comprise 10,504 range probes, 2,280 acoustic cases, 2,558 field controls, 60 late tails, 19 extensions, 1,008 overlaps, 512 incoming notes, 1,512 additional starts and 6,240 [treble level checks](level-summary.csv). The latter include 1,560 repeated inputs for consistency. The primary and auxiliary panels overlap.

Of [16 auxiliary tables](control-hashes.csv), 15 matched byte for byte after decompression. The only differences were three output digests for one [transposed plucked bass](acoustic-changes.csv) at A4 = 490 Hz and +13 cents. Standard, Pro Strong and Basic each changed one reading by −0.0905 cents at 846 ms. Distance to the rendering aim increased from about 2.22 to 2.32 cents. That aim is a nominal transposition reference. All four harmonic records matched across the 156 callbacks of these three streams.
