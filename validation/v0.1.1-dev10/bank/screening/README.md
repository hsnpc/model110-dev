# Why the first candidate was dropped

[Final bank](../README.md) · [Optional replay](../../../../tests/v0.1.1-dev10/bank/README.md) · [Source patch](../../../../tests/v0.1.1-dev10/experiments/initial.patch) · [Core hashes and counts](summary.json)

The first candidate used a four-order phase estimate while a repeated-attack clamp was active and briefly after its release. It also accepted a wider range of low-note corrections. The final engine drops the four-order override and restricts low-note acceptance. The initial comparison covers just the 32,470 ordinary recording starts with no extra padding. The separate final study replays all 69,390 starts from scratch.

The [stream digests](streams.csv) and [changed callbacks](frames.csv) cover the union of starts changed by either candidate. The first candidate revised 69 readings on 37 starts. The diagnostic replay classified 42 edits during a clamp, 13 during release and 14 on the low-note path. No competing-cluster estimate was published on these starts. Of the 69 first-candidate edits, 69 gave exactly the dev9 frequency on the final build.

| Measure | Initial candidate | Final dev10 |
|---|---:|---:|
| Changed ordinary streams | 37 | 0 |
| Changed readings | 69 | 0 |
| Net steps above 1 cent | +23 | 0 |
| Net steps above 3 cents | +1 | 0 |
| Net excursions above 1 cent | +8 | 0 |
| Changed muted trumpet streams | 14 | 0 |
| Net muted trumpet excursions above 1 cent | +5 | 0 |

Net counts use dev9 as the reference. The [threshold crossings](crossings.csv) also give the signed change from the first candidate to the final engine. Individual crossings may share samples. The [muted trumpet panel](muted.csv) repeats 16 sources at 864 settings and is counted separately.

The [amplitude audit](limits-streams.csv) found no raw or simulated input at the rails on the 37 affected starts, and no simulated gain reduction or soft limiting. All 1,639 internal steps retained their dev9 filter inputs and states. The [pitch checks](limits-summary.csv) counted 15 raw estimates already bounded by the original filter. No affected reading reached the 56-cent publication bound. These checks cannot rule out distortion before recording or normalization.

The [low-note readings](low-partials.csv) used two recording excerpts. At the callback, the long 360/500 ms upper-partial estimate supported ten edits on the same bass pizzicato source. All ten moved farther from that estimate. At 1.5 hops earlier, the [same guide](low-summary.csv) showed all twelve supported readings moving farther from it. The two supported fundamental estimates on the second recording moved closer. Source estimates can disagree, and repetitions at different input settings share audio.

The [eight added excursions](added-excursions.csv) exceeded one cent in the initial output. None crossed one cent on the 100/160 ms waveform guide at the callback. Two crossed on the 36/60 ms guide. At 1.5 hops earlier neither guide exceeded one cent for any of the eight events. For example, the 44.1 kHz direct Standard flute C4 gained a 1.604-cent excursion at 928.57 ms while all four source estimates stayed below one cent. These local waveform estimates have limited time resolution, especially with vibrato.
