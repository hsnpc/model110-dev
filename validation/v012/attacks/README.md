# Independent attacks · v0.0.11 to v0.0.12

[Method and replay](../../../tests/release12/attacks/README.md) · [Trial pairs](trials.csv) · [Group totals](groups.csv) · [Review flags](review.csv) · [Supplement](supplement/trials.csv)

The main panel has 232 pitch changes and 88 controls per mode. Stable capture requires three consecutive estimates within ±50 cents, all before 500 ms. The earlier deadline requires confirmation by 250 ms. All counts compare identical input samples, native MONO and emulated microphone gain.

| All 232 pitch changes | Standard | Strong |
|---|---:|---:|
| Stable by 500 ms | 179 → 183 | 174 → 180 |
| Stable by 250 ms | 145 → 155 | 143 → 152 |
| Lost stable matches | 0 | 0 |
| Captures delayed by more than one hop | 0 | 0 |
| Correct hops | 2,689 → 2,822 | 2,641 → 2,774 |
| Previous-note hops | 1,826 → 1,722 | 1,894 → 1,784 |
| Other voiced hops | 122 → 104 | 101 → 92 |
| Blank hops | 234 → 223 | 235 → 221 |

**The clearest gain was in generated bright strikes.** Three formerly missed lower notes gained stable matches per mode, with 79 more correct hops per mode in that group. One sparse generated change also gained a stable match. True upper-strike counts stayed flat. All 88 retention traces were unchanged, including their pre-existing errors.

## Recording mixtures

Both new Strong captures were transpositions from one development mbira excerpt. No additional recording change met either deadline on the reserved instruments. Two reserved marimba attacks improved in both modes. Their stable completion times fell from 158.1 to 110.5 ms and from 129.8 to 106.0 ms. The 62 other reserved recorded changes had unchanged traces. These data support a small latency benefit on those two examples. They leave broad improvement in acquisition across other instruments unproven.

| Measurement | Standard | Strong |
|---|---:|---:|
| Development recording changes | 56 → 56 / 64 | 52 → 54 / 64 |
| Development recording changes by 250 ms | 48 → 51 | 46 → 48 |
| Holdout recording changes | 54 → 54 / 64 | 54 → 54 / 64 |
| Holdout recording changes by 250 ms | 45 → 45 | 45 → 45 |
| All recording changes | 110 → 110 / 128 | 106 → 108 / 128 |
| All recording changes by 250 ms | 93 → 96 | 91 → 93 |
| Confirmed hits excluding any pre-match | 106 → 106 | 102 → 104 |
| Lost hits | 0 | 0 |
| New hits | 0 | 2 |
| Jointly successful median completion in ms | 163.094 → 161.894 | 168.442 → 167.763 |
| More than one hop faster | 5 | 3 |
| More than one hop slower | 0 | 0 |
| Correct hops | 1675 → 1709 | 1637 → 1670 |
| Previous-note hops | 791 → 763 | 839 → 806 |
| Other voiced hops | 61 → 55 | 52 → 53 |
| Blank hops | 161 → 161 | 160 → 159 |
| Wrong upper octave hops | 19 → 19 | 17 → 18 |
| Wrong lower octave hops | 1 → 1 | 0 → 0 |
| Cases with a three-hop reversion | 3 → 3 | 3 → 4 |

The first six rows show the split and combined counts. Remaining rows use all 128 recording changes. The 16 repeated notes appear separately below. The recording mixtures are constructed overlaps using measured source lines. Their guides approximate the acoustic pitch as the timbre and envelope evolve.

## Two Strong tradeoffs

- **d000, mbira.** A second strike 9 dB quieter follows after 150 ms. The old output stayed near 514 Hz throughout. The new output matched 549 Hz for eight hops and then returned to 514 Hz for ten hops. That is a recovered short match and an incomplete handoff.
- **d050, bowed violin.** Both versions acquired the 493 Hz attack at the same time. An existing 994 Hz octave error lasted one extra hop, extending from five to six hops. The old output returned at 394 ms and the new output at 418 ms.

The [alignment review](alignment/trials.csv) reruns only those two development cases with nine starting offsets apiece. The extra octave hop and the new reversion each appeared only at zero offset. Across the nine starts, d050 retained 9/9 matches with 147 → 146 correct hops and d000 improved from 8/9 to 9/9 with 104 → 121 correct hops. These additional starts are correlated. They do not enter the main totals.

## Outcomes by stimulus

The first six rows use resampled recording mixtures, followed by generated cases and the separate supplement. Counts measure stable matches. The repeated-note and second-partial-swell rows measure continuation of the intended pitch. An early correct estimate can be followed by a long false run.

| Measurement | Standard | Strong |
|---|---:|---:|
| Semitones and whole tones | 60 → 60 / 64 | 57 → 59 / 64 |
| Octaves | 13 → 13 / 20 | 12 → 12 / 20 |
| Wider leaps | 10 → 10 / 12 | 10 → 10 / 12 |
| Return to a prior note | 13 → 13 / 16 | 12 → 12 / 16 |
| Bass entrance | 14 → 14 / 16 | 15 → 15 / 16 |
| Repeated notes, scored as continuation | 15 → 15 / 16 | 15 → 15 / 16 |
| Sparse changes | 26 → 27 / 32 | 26 → 27 / 32 |
| Generated octave strike | 8 → 8 / 16 | 8 → 8 / 16 |
| Remain on the lower pitch during a swell | 14 → 14 / 16 | 14 → 14 / 16 |
| Lower strike with simultaneous bright mode | 10 → 13 / 16 | 10 → 13 / 16 |
| True high strike | 9 → 9 / 16 | 8 → 8 / 16 |
| Final tone of staggered high notes | 4 → 4 / 6 | 4 → 4 / 6 |
| Generated low series | 5 → 5 / 6 | 5 → 5 / 6 |
| Generated low series with absent 1f | 2 → 2 / 6 | 2 → 2 / 6 |
| Generated low series with staggered partials | 5 → 5 / 6 | 5 → 5 / 6 |
| Supplement with filtered bass | 11 → 11 / 16 | 10 → 10 / 16 |
| Supplement with extended lead | 11 → 11 / 12 | 12 → 12 / 12 |

## Generated changes and negative controls

| Measurement | Standard | Strong |
|---|---:|---:|
| Generated changes | 69 → 73 / 104 | 68 → 72 / 104 |
| Generated changes by 250 ms | 52 → 59 | 52 → 59 |
| False upper hops during second-partial swells | 142 → 142 | 142 → 142 |
| Lower strikes with bright modes, false upper hops | 36 → 24 | 24 → 14 |
| Lower strikes with bright modes, correct hops | 127 → 206 | 137 → 216 |
| False outputs below 190 Hz on staggered upper notes | 0 → 0 | 0 → 0 |
| Changed trajectories in retention controls | 0 | 0 |

Four generated changes gained a stable match in each mode, all in the reserved set. Across those 52 changes per mode the result was 33 → 37 stable and 25 → 31 by 250 ms. The 16 true octave attacks and 16 independent high strikes remain difficult. Existing false octave switches during exaggerated single-partial swells also persist. The retention comparison covers all 88 input traces through the end of playback, including the 16 recorded repeats.

## Bass and extended leads

The 28 [supplementary mixtures](supplement/groups.csv) per mode had byte-identical numerical traces in both versions, with 22 stable matches per mode. On the arriving bass alone, measured 1f attenuation was 34.8–35.8 dB and the absolute 2f change stayed below 0.72 dB. Five filtered double-bass attacks failed per mode, three with upper-octave hops and two dominated by the prior note. Strong also missed one filtered electric bass. The 12 long leads include one kalimba case that stayed blank in Standard. The clean and filtered bass cases share performances. They provide a controlled comparison of fundamental strength.

A separate [high-order diagnostic](orders.csv) added after the first candidate build uses six pairs of adjacent upper components. Its 36 driver outputs across both modes matched the baseline byte for byte. Neither build produced false sub-190 Hz readings. Both captured 6/6 complete and 5/6 absent-1f bass arrivals in each mode. These outcomes do not prove that an internal rejection branch executed.

## Verification

This report uses the final v0.0.12 host executable with SHA-256 starting `911f11b8` and core archive starting `3005dc30`. The reserved split was first measured on a provisional build. The final replay produced byte-identical primary, supplemental and alignment traces to that provisional build. Treat the final run as a repeat validation on the same split.

The reference and candidate manifests retain the same PCM digests. The main and supplemental numerical captures together comprise 696 replays per build. All 336 replays per build at A4 440 Hz matched the corresponding stock play executable. The additional offset and high-order checks stay outside these counts. The two split inventories share no upstream recording SHA-256. See [baseline](baseline/capture.json) and [candidate](candidate/capture.json) for native build and frame digests.
