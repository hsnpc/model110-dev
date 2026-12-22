# Natural audio and control checks · 0.1.1-dev3

**Every scored note label and first lock matched dev2.** The candidate changed 17 pitch readings on ten streams from two A4 flute recordings. Error against the longer local guide rose on one alignment and fell on another. All eight runs on the other recording ended at the clip boundary. The data cannot establish whether those corrections would have settled or reversed.

## Full replay

Both the fixed blend pilot and the final engine directly processed all 69,390 primary keys and 24,693 auxiliary cases in separate working directories. Each included the keys with no prior changes. The two builds yielded identical [trace and score table digests](pilot-hashes.csv) on this battery. See the [build identities and totals](pilot-summary.csv) and the [callback comparison](pilot-pitches.csv). Equality here does not imply equal behavior on controlled tuning motions.

The [test procedure](../../../tests/v0.1.1-dev3/bank/README.md) checked the 3,247 source excerpts, [12,988 input buffers](inputs.csv.gz) and all 69,390 host trace digests for each archived reference. It verified the dev2 reference against all 25 archived score and control tables. The [dev2 development run](../../v0.1.1-dev2/bank/README.md) inferred part of that reference using a narrower change. No such reduction was applied to either new build.

The primary bank comprises 32,470 native starts, 12,160 dense offset starts and 24,760 balanced offset starts. It contains 2,577 distinct upstream files and includes all 56 review flags. Modes, sample rates, gain paths and starts on a shared recording are correlated. These are portable host tests. They do not measure phone capture latency, screen movement or perceived strobe stability.

## Recognition and late output

The [paired results](bank-pairs.csv) cover 3,416,735 callback classifications. No trial acquired a new wrong label, blank, octave run or delayed first lock. All measured pitches stayed on their previous side of the nearest-semitone boundaries. Only the reported frequency changed. On all ten [affected streams](changed-streams.csv), both native players repeated the ordinary trace exactly while also reporting the four harmonic orders. All four [ring records](rings.csv) matched on all 711 callbacks, including the neighboring unchanged output.

| Family | Trials | Locked | Empty | Sustained wrong label | Sustained octave | Changed streams |
|---|---:|---:|---:|---:|---:|---:|
| Bowed | 11,808 | 10,546 | 771 | 1,332 | 608 | 0 |
| Brass | 8,352 | 7,550 | 738 | 388 | 102 | 0 |
| Free reed | 1,314 | 1,300 | 0 | 18 | 18 | 0 |
| Organ | 1,458 | 1,168 | 29 | 456 | 349 | 0 |
| Piano | 11,484 | 10,314 | 891 | 202 | 22 | 0 |
| Pitched percussion | 8,406 | 5,782 | 1,446 | 911 | 258 | 0 |
| Plucked | 11,466 | 8,898 | 1,753 | 722 | 344 | 0 |
| Woodwind | 15,102 | 14,568 | 252 | 877 | 415 | 10 |
| **Total** | **69,390** | **60,126** | **5,880** | **4,906** | **2,116** | **10** |

Three consecutive correct readings establish a lock. A stream can lock and later produce a sustained error. The octave column is a subset of wrong-label runs. The [family table](families.csv) and [full results](summary.csv) retain the existing misses. Separate [late-output checks](decay.csv) still find 306 supported blank runs following lock on 86 clips and 37 supported upper-partial runs on 16 clips. Both detailed tables have the same [digests](paired-hashes.csv) as dev2.

## Timing and pitch

All [229,790 fixed observations](error-summary.csv) and bass-guide results were unchanged. There were 73,707 readings within one cent and 153,286 within five cents. The [229 positions](frozen.csv) changed by dev2 relative to dev1 were also unchanged in this release. At the 55 paired runs with support at both ends, [mean absolute error](frozen-summary.csv) remained 2.76 cents at the first callback and 4.39 at the last. This natural subset shows no recovery of the previously observed last-reading error. Relative to dev1, dev3 had [75 difference runs](endpoints-summary.csv), including ten new runs.

All [17 new readings](local.csv) were at 44.1 kHz. The centered 100 and 160 ms guide covered two, both on alto flute A4. These are different analysis starts during one rising note. The unshifted comparison time is the callback. The earlier center lies about 35.7 ms behind it and represents the historical three-hop measurement. Neither guide measures the player's intention.

| Leading samples | Time in excerpt | Dev2 absolute error | Dev3 absolute error |
|---|---:|---:|---:|
| 583 | 748.68 ms | 11.94 c | 9.47 c |
| 700 | 746.03 ms | 5.62 c | 9.14 c |

Mean absolute error on these two readings rose from 8.78 to 9.30 cents. Using the earlier center it fell from 4.36 to 3.84 cents. The [shorter 36 and 60 ms spectra](peak-detail.csv) confirm both signs at the callback. At the 700-sample start, the second and third partials support a rising root near 442.6 Hz while dev3 moved down to 440.57 Hz. Both builds rejoined on the next callback. The [excursion beyond the common endpoints](excursions.csv) was 2.48 cents.

The other 15 changes were repetitions of the end of the Iowa non-vibrato flute A4 excerpt. The longer guide had insufficient audio. At 1,166.67 ms in the unpadded direct Standard run the short guide was 443.15 Hz, with four agreeing higher orders. The output moved from 441.70 to 442.99 Hz. Short-guide absolute error fell from 5.69 to 0.66 cents. Across the nine supported short-guide readings on both recordings, eight moved closer and one farther. [Mean absolute error](local-summary.csv) fell from 6.19 to 2.43 cents. Repeats of the same event dominate this result.

All eight Iowa changes reached the end of the recording with 9.5–17.5 ms of audio left after the last callback. The [12–18 ms check](boundary.csv) was added after seeing this truncation. At 1,190.48 ms on the same unpadded run, the 12 and 16 ms estimates split two orders in each direction. The 16 and 18 ms estimates favored dev3 on all four. These short spectra are sensitive to leakage. The final callbacks remain unscored on the main guide and no subsequent recoil can be assessed.

Among 19 [affected adjacent pairs](steps.csv), the number of steps over five cents increased from one to eight. The eight large steps in dev3 were repetitions of the Iowa event. Only four pairs had both endpoints covered by the long guide. On those four, opposing steps over five cents fell from one to zero, yet all four step errors still exceeded five cents. The [motion sensitivity table](step-summary.csv) and [surrounding output](context.csv) show the limits of this small comparison.

## Auxiliary controls

All 16 [auxiliary tables](control-hashes.csv) matched dev2 exactly. The checks comprised 10,504 range probes, 2,280 acoustic and boundary trials, 2,558 field controls, 60 tail checks, 19 extensions, 1,008 overlaps, 512 incoming-note trials, 1,512 extra starts and 6,240 treble level checks. The level panel includes 1,560 duplicate gain checks. See [paired outcomes](controls.csv), [condition groups](control-groups.csv) and [treble results](level-summary.csv). Existing errors remain visible in the absolute counts.
