# Response to a dominant second, third or fourth partial

[Protocol](../../../tests/release16/resonance/README.md) · [All scores](summary.csv) · [v015](v015.csv) · [v016](v016.csv)

All 912 six-column native stream digests matched v0.0.15. The results below count trials with three consecutive root readings or three consecutive readings near the dominant upper partial within 500 ms. The columns can overlap. Two noise settings share each waveform.

| Signal | Mode | Trials | Root acquired | Upper run |
|---|---|---:|---:|---:|
| 48 kHz, initial | Standard | 228 | 88 | 140 |
| 48 kHz, initial | Strong | 228 | 88 | 141 |
| 44.1 kHz, extension | Standard | 228 | 85 | 144 |
| 44.1 kHz, extension | Strong | 228 | 90 | 143 |

The initial controls exposed a rejected version of the short-window recovery. It could report an existing upper error one hop earlier on a weak fundamental with no consecutive companion partial. The retained implementation checks weaker peaks at possible lower roots and yields to a sufficient existing candidate. It can recover a missing reading only during the first 20 live hops, with no voiced tracker state or recent treble hold. The added 44.1 kHz panel changes the roots, relative levels, sample timing, phases and attack length.

These waveforms deliberately place most energy in one overtone. An unchanged result leaves the original upper locks unresolved. Natural instrument recordings and tuning motion use separate panels. No phone microphone or Android display was measured here.
