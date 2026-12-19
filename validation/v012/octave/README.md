# Octave conflict results

[Method and build commands](../../../tests/release12/octave/README.md) · [Summary](summary.csv) · [v0.0.11](v011.csv) · [Treble only](isolated.csv) · [v0.0.12](v012.csv)

All 96 trials established the lower pitch before scoring. The isolated treble change and the full release preserved every pitch-class sequence, including the errors. All 24 independent higher attacks were detected. None of the 24 simultaneous re-strikes promoted the octave. An abrupt rise of 2f alone and a modulated 2f each produced false octave runs in all 24 trials. These failures already occur in v0.0.11.

| Scene | Stable high in v0.0.11 | Stable high with treble only | Stable high in v0.0.12 | High frames in v0.0.12 |
|---|---:|---:|---:|---:|
| 2f surge | 24/24 | 24/24 | 24/24 | 418/504 |
| Re-strike | 0/24 | 0/24 | 0/24 | 0/504 |
| Modulated 2f | 24/24 | 24/24 | 24/24 | 126/504 |
| Independent upper attack | 24/24 | 24/24 | 24/24 | 408/504 |

The new detector checks a rising octave pair over a fading root. This panel holds the root steady or raises it. It tests collateral changes and exposes an existing weakness. The [kalimba replay](../kalimba/) covers the fading-root case separately.

The [isolated build record](isolated.json) identifies the player and generator. The replacement treble.cpp SHA-256 was b14b8aaaa583bc60730aca61e42c196740ab829c8d74d997794896ade227d0f0. The v0.0.11 core.a SHA-256 was 0c61fb2e699567547d79053aafb88892b0ed20ac8c50893606b3cc0b3db891e8. The [release record](v012.json) identifies the final v0.0.12 player, SHA-256 911f11b8c16279e7e41487504088335e5c33f5c5462ff6f188682d39b029eb83.
