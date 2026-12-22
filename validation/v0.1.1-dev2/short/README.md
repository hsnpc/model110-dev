# Historical short turns

[Interactive trace explorer](../index.html) · [Paired endpoints](paired.csv) · [Grouped changes](summary.csv) · [Source inventory](manifest.csv) · [Replay](../../../tests/v0.1.1-dev2/README.md)

The source is a stratified set of 82 real recordings from eight families. Each imposed trajectory is matched to its unmodified control using the resampling clock. These are controlled replays of real timbres, not 738 live peg adjustments. Standard and the legacy Strong profile run on identical float samples. Strong uses the Basic threshold. Newer suites also exercise Pro Strong.

Three successive observations inside the final band define an arrival. A hold requires at least 90% of all scheduled late observations and the final three in tolerance. Strict tolerance is the smaller of one cent and one quarter of the final movement. The smallest ±0.5-cent movement must finish within ±0.125 cent. Missing data count against retention. The late window starts 120 ms after the last movement, capped at 970 ms. See the [frozen renderer](../../../tests/motion9/recorded/run.py) and [endpoint definition](../../../tests/release18/controls/occupancy.py).

| Metric | 0.0.17 | dev1 | dev2 |
|---|---:|---:|---:|
| Three strict matches | 384 | 394 | 400 |
| Strict holds | 86 | 82 | 91 |
| Holds within one cent | 105 | 101 | 110 |
| Holds within five cents | 212 | 211 | 220 |
| Three voiced misses in a row after arrival | 39 | 42 | 42 |
| Matched late observations | 9,011 | 9,009 | 9,009 |
| Late observations over five cents from matched control | 1,829 | 1,787 | 1,712 |
| Late blank outputs | 1,522 | 1,524 | 1,524 |

All 394 dev1 arrivals are retained. Among these, 17 arrive earlier and none later. The median paired delay change is zero. No dev1 strict or five-cent hold is lost. All 738 PCM digests match, with no changed mapped controls. For 7,956 late readings with a separate source spectrum, 602 were blank in each build. The same spectral guide puts 5,215 → 5,286 observations within five cents. The guide is estimated and can be inconsistent with the dry tracker. A poor dry lock may make an otherwise useful movement impossible to score.

## Previously degraded cases

| Clip and mode | Maximum absolute late error in cents, dev1 → dev2 | Result |
|---|---:|---|
| Hand chimes B♭4, Standard | 6.209 → 0.618 | Strict hold restored |
| Bagpipe G4, Strong | 5.709 → 0.830 | Five-cent hold restored, now also strict |
| Soprano recorder C7, Strong | 13.306 → 1.375 | Five-cent hold restored, outside strict tolerance |
| Diatonic harmonica C4, Standard, wide movement | 6.642 → 6.642 | A prior loss remains |
| Diatonic harmonica C7, reversal, Standard and Strong | 1.002 → 1.002 and 1.003 → 1.003 | Two prior strict losses remain |
| Flute D♭7 with vibrato, Standard | 6.937 → 6.937 | A prior five-cent loss remains |

The net score exceeds 0.0.17, but only one of the four lost strict holds and three of four lost five-cent holds were individually restored. The harmonica cutoff was not rounded or relaxed. Use the viewer filter **Still below 0.0.17** to see those strict losses.

Rows in paired.csv carry a terminal build suffix. For example, held_5_1 means the five-cent hold in dev1. The field later_loss counts three consecutive voiced errors after the first strict triplet. Separate blank counts cover unvoiced frames. A new_back5 flag marks a backward step over five cents out of the matched band after a relative improvement. Windows without a usable control do not provide error evidence.
