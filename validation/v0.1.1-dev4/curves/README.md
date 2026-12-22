# Pitch motion, transitions and release

[Interactive traces](../index.html) · [Design notes](../../../docs/v0.1.1-dev4/DEVELOPMENT.md) · [Replay guide](../../../tests/v0.1.1-dev4/README.md)

A callback is one published analysis step, roughly 24 ms. A hold requires every reading in its window to be present and in range. A first arrival is the beginning of three consecutive hits. Confirmation is the third hit. We also count a final confirmation only if the last uninterrupted run through the end of observation has at least three hits. Signals recur under three sensitivity profiles.

## Stopping after vibrato

The 729 trials use 243 generated waveforms. Both engines received the same samples with the same callback times and tracking masks. Each [per-trial record](confirm.csv) identifies the source and output digests. The [callback array](confirm.npz) stores time in seconds, imposed cents, dev3 cents and dev4 cents in trial order. The [dev3 table](../../v0.1.1-dev3/curves/confirm.csv) provides the lengths.

| Measure | Dev3 | Dev4 |
|---|---:|---:|
| First ±1 cent confirmations in the first 600 ms | 724 | 727 |
| Final ±1 cent confirmations by 600 ms | 723 | 723 |
| Continuous ±1 cent holds, 100 to 600 ms | 687 | 692 |
| Continuous ±5 cent holds, 100 to 600 ms | 724 | 726 |
| Mean absolute error in the first 100 ms, cents | 2.331 | 2.183 |
| Readings over 5 cents in the first 100 ms, out of 3,039 | 74 | 60 |
| Three consecutive misses over 1 cent after first confirmation | 1 | 6 |
| Any miss over 5 cents after first confirmation | 0 | 0 |

Twenty-four trials confirmed earlier, three gained a first confirmation, and none lost one or confirmed later. Twenty-three confirmed the final uninterrupted run sooner. None confirmed it later. All new continuous holds occurred on positive turns. Signal 24 regained its one-cent hold in three profiles. Signal 5 remains problematic in Standard. All 18,333 post-stop positions in the first 600 ms had readings. [Profile and direction summary](confirm-summary.csv)

The five additional temporary departures deserve separate attention. Signal 15 at +2.5 cents never confirmed in dev3. It now confirms in all three profiles and then misses by up to 1.15 cents. Signal 139 has no imposed adjustment. In Basic and Pro Strong, first confirmation moved from 477 to 48 ms, followed by an excursion approaching four cents. Its final confirmation remains at 477 ms. Early arrival does not guarantee that tuning has finished.

Using the dev3 confirmation clock for both builds, one of 724 trials leaves the one-cent band for three readings in each build. Using the dev4 clock, six of 727 do so in each. Neither clock shows a worse peak after the common start. The individual-clock metric still matters to a player who stops turning at the first indication. The five-hop prototype on signal 104 crossed 13 cents before the normal hold window. The final version keeps post-confirmation error on that signal below 0.104 cent.

[Immediate readings](first-100ms.csv) · [Summary](first-100ms-summary.csv) · [Both clocks](equal-time.csv) · [Selected callbacks](focus.csv) · [Discarded prototype](../pilots/README.md)

## What happens at the correction boundary

The old sweep covers 1,377 trials and 140,454 callback positions. We preserved the original 1,325 adjacent pairs with a dev3 output difference from dev2, then checked the union with all dev4 differences. An opposing jump is a reported step over five cents against the imposed motion. A step error exceeds five cents of difference from the true step, regardless of direction. Reported pitch error uses the second observation in each pair.

| Fixed dev3 position | Pairs | Opposing jumps | Step errors | Mean absolute pitch error in cents |
|---|---:|---:|---:|---:|
| Entry | 179 | 55 → 15 | 112 → 72 | 4.073 → 5.080 |
| Inside | 984 | 0 → 0 | 3 → 31 | 3.569 → 3.610 |
| Release | 162 | 56 → 14 | 108 → 33 | 11.382 → 6.354 |
| All fixed pairs | 1,325 | 111 → 29 | 223 → 136 | 4.592 → 4.144 |
| Additional positions | 165 | 15 → 8 | 46 → 30 | 9.302 → 6.025 |
| Union | 1,490 | 126 → 37 | 269 → 166 | 5.114 → 4.353 |

There were 96 removed and seven new opposing jumps in that union. The reduction survives a check of every step in the full sweep, 2,350 to 2,261. A smoother entry sometimes trails the physical pitch. The increase in internal step errors is also real. Neither is visible in the exit count alone. [Fixed and new positions](transitions.csv) · [Counts](transitions-summary.csv)

| Original sweep | Opposing jumps, dev3 | Opposing jumps, dev4 |
|---|---:|---:|
| Wavering | 566 | 548 |
| Uneven modulation | 625 | 569 |
| Damping | 230 | 230 |
| Drifting center | 753 | 738 |
| Eight other scenes combined | 176 | 176 |

The total absolute error decreased on 42 streams and increased on six. The other 1,329 matched. Across 104,154 scored voiced observations the mean fell from 12.791 to 12.780 cents. The 1,752 missing readings in the scoring window and 2,055 observations beyond the component range by more than 50 cents remain. These are challenging mixtures and movement tests. A large error on such a frame is not an independent false-note count. [Full sweep](dev4.csv) · [Groups](summary.csv) · [Changed streams](changes.csv) · [Changed observations](frames.csv)

In the [36 original slow cases](slow/summary.csv), mean absolute error fell from 10.903 to 10.582 cents, opposing jumps from 148 to 107 and step errors from 625 to 584. Mean error at the 59 fixed starts rose from 3.407 to 4.322 cents. At the fixed ends it remained 4.329 cents. The mean at each build's own last position rose from 6.819 to 8.677 cents on different sets of 84 and 35 positions. These are selected endpoints and cannot replace the full-signal comparison. [Endpoint detail](slow/positions.csv)

## Small changes at a vibrato peak

A separate set of 324 trials used zero and ±0.5, ±1, ±3 and ±5 cent movements at 44.1 and 48 kHz, including A4 at 390 and 490 Hz. Every trial arrived within one cent. Eight arrived earlier and none later. The continuous holds were identical on every trial, with 312 at one cent and 324 at five cents. During movement through the first 100 ms of follow-up, absolute error fell from 2.798 to 2.343 cents, with three individual increases. Error relative to the matched zero-turn control fell from 0.495 to 0.426 cent, with 12 increases. [Inputs and outcomes](step.csv) · [By amount](step-summary.csv)

## A second turn during release

The discarded five-hop build provides 17 [frozen post-stop positions](../pilots/five/anchors.csv) from six signals across the three profiles. The added test starts each intervention 1.5 or 19 ms after the fifth follow-up. It preserves every preceding sample. The 204 comparisons use both production engines on identical inputs. They specifically exercise the former cutoff. These are repeated stress cases from the development panel.

For the 136 additional turns, the pitch moves by ±2 or ±8 cents in 95 ms. Across the first 450 ms after the start, mean absolute error falls from 1.223 to 0.979 cent. There were 177 → 143 readings over five cents in 2,516 observations. All turns reached one cent, eight sooner and none later. After an additional 100 ms from the new stop, 115 of 136 held continuously at one cent and all 136 at five cents through the end of the window in both builds. No individual hold changed.

On the 34 replacement notes two semitones higher, all 34 reached one cent. Only eight held continuously at one cent from 100 to 450 ms after the onset, and 23 held at five cents. All 34 mutes remained silent in this interval. Neither the time to three hits nor the holds changed on the replacements or mutes. The last pitch difference occurred before 4.84 ms in each group. All observed fields other than the published MONO pitch and cents matched. [Comparisons](next-turn.csv) · [Summary](next-turn-summary.csv)

A separate [432 interruptions](cut.csv) at dev3 modulation boundaries include mutes, re-strikes on the same note, two-semitone changes and octave changes in both directions. There were no changed readings at or after 70 ms. All times to confirm a new target or silence were identical. There are still 84 missed or out-of-band positions during upward octaves from 120 to 450 ms. A change in the correction duration cannot resolve these handoffs on its own.

## Longer follow-up on new waveforms

The two panels each cover 18 parameter sets, ten scenes and three profiles. Sample rates are 44.1 and 48 kHz. A4 and the carrier are drawn independently of the chromatic grid. The second panel uses an independent seed sequence. No further engine changes followed these results. The 432 turning trials in each panel exclude continuous irregular modulation and fixed pairs. The first group also includes a zero-turn control. Mixture error is the distance outside the range spanned by the physical components. A pitch anywhere between them has zero error by this measure. The hit time is the third consecutive reading in range. Holds require every scheduled reading from +100 ms for the specified duration.

| Turning trials | First panel | Independent seeds |
|---|---:|---:|
| Opposing jumps with true movement over 0.1 cent | 577 → 436 | 542 → 492 |
| Step errors over 5 cents | 1,767 → 1,601 | 2,217 → 2,163 |
| Individual readings over 5 cents | 5,328 → 5,293 | 5,025 → 5,034 |
| Mean absolute error in cents | 20.259 → 20.223 | 7.423 → 7.418 |
| Missing readings | 223 → 223 | 152 → 152 |
| One-cent holds, 500 ms | 314 → 317 | 349 → 349 |
| One-cent holds, 1 second | 314 → 317 | 342 → 342 |
| One-cent holds, 2 seconds | 307 → 310 | 330 → 330 |
| Five-cent holds, 2 seconds | 368 → 368 | 391 → 391 |

The three new two-second holds represent one fading waveform under three profiles. Thirteen and six one-cent arrivals respectively came earlier. The first set also gained two confirmations. No turning trial arrived later or lost a hold. The independent seeds nevertheless show nine more individual errors above five cents, including eight extra on fading signals and five in a level valley, partly offset by reductions in two kinds of mixtures. Stable endpoints do not imply equally accurate motion along the way.

Across all 540 trials per panel the opposing jumps fell from 979 to 719 and from 1,124 to 951. Three later five-cent hits in the independent panel all involve one continuously modulated signal, about 23.8 ms later. Three additional two-second five-cent holds also occur under continuous modulation. Such a window is a motion test, with no physical stop. The stationary pairs produced identical outputs.

[Summary](stress-summary.csv) · [First dev3 run](stress3.csv) · [First dev4 run](stress4.csv) · [Independent dev3 run](blind3.csv) · [Independent dev4 run](blind4.csv)

## Direct observations at release

The [temporary observer](../../../tests/v0.1.1-dev4/observe.py) checks the full callback digest for each instrumented run. It records actual cycle decisions, independently of the fixed positions measured relative to dev2. The sample consists of 36 slow cases, 54 sweep cases selected by changed output, and 37 confirmation cases selected by late changes, timing, holds or five-cent failures. The counts are descriptive for this subset.

Of 88 observed releases on the confirmation subset, 34 occurred after movement stopped. None of the 34 had a step error over five cents. Sixteen occurred just after the maximum eighth follow-up. Five of the sixteen increased absolute error by over one cent and correspond exactly to the five additional temporary departures. Signal 15 exits near +209 ms in all profiles, with a jump in error of 1.09–1.15 cents. Signal 139 exits near +168 ms in Basic and Pro Strong, increasing error by 3.62–3.63 cents. Signal 104 hands back near +145 ms within 0.104 cent. The extra time helps where the underlying tracker converges but can still expose a lag at its limit.

Across the sweep, 96 exits were observed. None reached the eight-hop ceiling. There were 17 opposing jumps and 38 step errors above five cents at these actual exits. In the 36 slow cases there were 19 exits and 16 step errors above five cents. Other errors during a moving cycle remain. [Every observed decision](observed.csv) · [Entry and release counts](observed-summary.csv)
