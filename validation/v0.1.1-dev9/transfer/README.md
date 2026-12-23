# Recorded transfer checks for dev9

[Replay protocol](../../../tests/v0.1.1-dev9/transfer/README.md) · [Paired output hashes by panel](coverage.csv) · [Baseline recovery inventory](dev8-inventory.csv)

All 12,312 paired streams in the main transfer tests matched byte for byte. The 144 gain checks also matched. Across these panels the dev9 changes had no observable effect on the rendered trajectories. The archived dev8 queue supplied 10,584 baseline streams after verification of their recorded digests. The new signed-movement panels added 1,728 native dev8 streams before running dev9 on those panels. The historical plateau test reruns dev8 twice. A separate gain test contains 48 repeated controls and 96 modified inputs. All counts include correlated repeats across modes and alignments. The primary long-turn departure count has its own roster and scoring rules.

## Direction changes and pauses

All 1,728 output streams matched byte for byte. This includes 1,440 movements and 288 control replays in Standard, Pro Strong and Basic. The same 48 distinct upstream recordings, six per family, appear in both new panels. Selection excluded nine earlier source lists. The six free-reed and six organ recordings had appeared in older motion tests, and the wider audio bank was already in use. These are rendered changes in recorded instrument timbres.

| Panel and guide | Turns | First midpoint, including late | First reached after reversal began | Return midpoint | Median first / return delay, ms | Departures / eligible |
|---|---:|---:|---:|---:|---:|---:|
| [Short pauses](directions/summary.csv), dry | 864 | 681 | 229 | 563 | 141.5 / 140.8 | 18 / 285 |
| Short pauses, offline partial | 864 | 652 | 143 | 534 | 116.0 / 135.5 | 41 / 224 |
| [Extended pauses](long-pause/summary.csv), dry | 576 | 458 | 46 | 370 | 151.3 / 124.2 | 20 / 191 |
| Extended pauses, offline partial | 576 | 442 | 23 | 365 | 86.9 / 86.1 | 34 / 86 |

| Initial direction and dry guide | Turns | First on time | Late / unseen first | Return seen | Median first / return delay, ms |
|---|---:|---:|---:|---:|---:|
| Down first, short | 432 | 230 | 118 / 84 | 274 | 144.1 / 128.8 |
| Up first, short | 432 | 222 | 111 / 99 | 289 | 139.7 / 152.7 |
| Down first, extended | 288 | 216 | 22 / 50 | 184 | 151.3 / 119.7 |
| Up first, extended | 288 | 196 | 24 / 68 | 186 | 151.3 / 136.4 |

Delays are conditional on detecting the respective midpoint. A first crossing before the return ramp starts is counted as on time. With no pause the engine has just 95 ms after the first nominal midpoint. Failure to cross includes unavailable readings and unsupported guide windows. In the shorter panel, pitched percussion accounted for 2,070 of 4,404 blank callbacks. Abruptly decaying excerpts are particularly vulnerable. Reported errors include acoustic drift and errors from the chosen guide.

| Panel | Pause, ms | First on time / 288 | First late | Return by 160 ms after stop | Median return delay within that limit, ms |
|---|---:|---:|---:|---:|---:|
| [Short](directions/equal-time.csv) | 0 | 30 | 192 | 170 | 143.8 |
| Short | 100 | 195 | 31 | 173 | 132.0 |
| Short | 230 | 227 | 6 | 165 | 128.4 |
| [Extended](long-pause/equal-time.csv) | 100 | 182 | 46 | 183 | 146.3 |
| Extended | 500 | 230 | 0 | 167 | 90.9 |

The pause comparison uses the dry guide with the same return observation budget in each row, reducing the effect of different tail lengths. The fixed time limit censors late returns. At 500 ms the shorter conditional median also comes with fewer observed returns. Within each panel, longer pauses make the first movement easier to observe before the direction changes. The extended panel uses different pitch shifts and A4 settings. Sensitivity checks at [25%, 50% and 75%](directions/thresholds.csv), repeated on the [longer panel](long-pause/thresholds.csv) with one or two confirmation readings, show zero changes in crossing count or timing. The fast-reversal response limit persists.

## Ocarina and harmonica alignment

All [1,296 paired native streams](crest-hashes.csv.gz) matched exactly. At both sample rates, the original nine alignments and 18 additional alignments per rate covered dry, turn, vibrato and turn with vibrato. The comparison retains the historical dev6 dry control. Three lines in [crest-changes.csv](crest-changes.csv) reflect dev6 differences shared by dev8 and dev9.

| Standalone 17-cent vibrato | Instantaneous errors above 5 cents | Pitch steps above 5 cents | Step residuals above 5 cents |
|---|---:|---:|---:|
| Ocarina A5 | 4,533 / 5,268 | 319 | 1,380 |
| Chromatic harmonica C6 | 4,450 / 5,268 | 598 | 1,346 |

[Per-path measures](crest-summary.csv) use the imposed trajectory at the callback. Smoothing can increase the instantaneous error when following vibrato. The [lag sweep](crest-delay-summary.csv) separates that reference from the center of modulation. The harmonica recording here ends in 1d8652cf, at A4 = 415 Hz and −23.1 cents with microphone input. Other harmonica and ocarina excerpts use different motion schedules. A targeted fix elsewhere did not change this alignment screen.

## Mirrored turns and older schedules

The [mirrored replay](mirrored-summary.csv) changed none of 2,016 streams. In 1,440 movements there were 854 arrivals and 178 departures in 818 eligible trials, including 90 above one cent and 17 above five cents. Both versions retained 685 terminal matches and 212 strict holds. A gain in the primary direction does not necessarily transfer to the opposite direction.

The [eight earlier schedules](groups.csv) retained all 3,072 output streams over 282,096 callbacks, covering 252 distinct source recordings. The [following half-second results](schedules.csv) use the common dev8 dry or matched control. The [early response](response-summary.csv) and [fixed arrival timing](clock.csv) checks preserve the same observations in both builds.

| Schedules | Path | Movements | Departures / eligible | Above 5 cents | Strict holds | Last three in tolerance |
|---|---|---:|---:|---:|---:|---:|
| First six | Plain | 576 | 44 / 277 | 4 | 115 | 237 |
| First six | Vibrato release | 288 | 14 / 143 | 0 | 73 | 118 |
| First six | Envelope dip | 288 | 19 / 123 | 0 | 17 | 121 |
| Last two | Plain | 192 | 9 / 97 | 0 | 50 | 90 |
| Last two | Vibrato release | 96 | 13 / 46 | 5 | 22 | 35 |
| Last two | Envelope dip | 96 | 8 / 47 | 0 | 1 | 41 |

## Additional source recordings

All 714 recorder streams retained the same readings. The [34 bass and alto recorders](recorders/summary.csv) had 510 movements and 204 controls. Under the fixed guide, 360 turns reached the strict band, 85 of 340 eligible turns subsequently left it and 248 ended with three in-band estimates. The offline partial guide recognized only 100 arrivals. Its poor agreement on this set makes absolute performance difficult to estimate independently.

The [14 harps and eight ocarinas](sources/summary.csv) showed no changes in 792 pairs on their separate schedules. In the [plain turns](sources/turn-coverage.csv), the 84 harp trials still had 1,183 blanks out of 2,730 callbacks, 33 coarse readings and 16 strict arrivals. The 48 ocarina trials had no blanks in 1,560 callbacks, 57 coarse readings and 44 arrivals. A rapid reversal can produce a coarse reading while the estimate still follows the previous leg. A coarse observation alone does not identify an overtone lock.

## Beat minima and plateau controls

The [147 historical schedules](historical/comparison.csv) cover 103 distinct recordings, including 61 additional free-reed entries. All 2,646 streams matched. Around [474 local amplitude minima](historical/minimum-summary.csv), 78 of 1,889 supported observations were more than five cents outside the component interval. Eight trials had at least three such errors in a row. These windows still included 255 missing and 54 coarse readings. The [48 plateau checks](plateau/streams.csv) also agreed, including a second dev8 capture for determinism.

## Level diagnostics

All [144 gain checks](levels/summary.csv) matched between builds, including full output from the diagnostic observer against unmodified dev9. On the low harp F2 clip, missing readings fell from 195 of 195 at the original quiet level to 96 of 195 at +12 dB and zero of 195 at +24 dB in both builds. This is an input-level effect. It leaves low-level sensitivity as a separate problem.
