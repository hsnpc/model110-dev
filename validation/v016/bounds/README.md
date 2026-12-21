# MONO bass recognition, false low roots and range boundaries

[Fixtures, scope and commands](../../../tests/release16/bounds/README.md) · [Paired events](paired.csv) · [Gate probes](bass-effect.csv) · [Transposed results](summary-v016.csv)

Each comparison uses the same generated inputs on v0.0.15 and v0.0.16. These are host tests of native MONO output. No phone, pickup, acoustic room or visual strobe was measured. Rows that share instruments, recordings, transformations or profiles are correlated.

## Automatic pickup overlap

If 2f is already ringing and 3f enters, a lower root f can explain both. On the pickup path v015 could prefer that common divisor. The revised routing shares source memory and checks the spurious root in both the main and decimated searches. It requires the incoming fifth to dominate the old note, substantial amplitude relative to its earlier level and evidence of the incoming note's own third harmonic. Existing evidence of a real root or a distinct partial series still overrides the split. The MIC-specific attack recovery and handoff code retain their previous routing.

All rows below use the pickup profile. A hit requires three consecutive in-guide outputs in the first 500 ms after the new attack. Suspect and other are trials with at least three consecutive voiced readings near the hypothetical false root or anywhere outside both the new and prior notes, respectively. The suspect count is a subset of other. Blanks count individual frames. Earlier and later count timing changes on common successes.

| Scene | Suppression | n | Hits | Suspect | Other | Blanks | Gains / losses | Earlier / later |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Synthetic partners | Standard | 108 | 94 → 107 | 14 → 1 | 14 → 1 | 27 → 27 | 13 / 0 | 0 / 0 |
| Synthetic partners | Strong | 108 | 94 → 107 | 14 → 1 | 14 → 1 | 27 → 27 | 13 / 0 | 0 / 0 |
| Real-root controls | Standard | 90 | 50 → 50 | 0 → 0 | 24 → 24 | 39 → 39 | 0 / 0 | 0 / 0 |
| Real-root controls | Strong | 90 | 48 → 48 | 0 → 0 | 24 → 24 | 39 → 39 | 0 / 0 | 0 / 0 |
| Recorded fifths | Standard | 70 | 40 → 43 | 9 → 5 | 16 → 13 | 55 → 61 | 3 / 0 | 0 / 0 |
| Recorded fifths | Strong | 70 | 41 → 44 | 7 → 4 | 15 → 13 | 65 → 69 | 3 / 0 | 0 / 0 |
| Recorded low arrivals | Standard | 56 | 45 → 45 | 0 → 0 | 1 → 1 | 61 → 61 | 0 / 0 | 0 / 0 |
| Recorded low arrivals | Strong | 56 | 44 → 44 | 0 → 0 | 1 → 1 | 95 → 95 | 0 / 0 | 0 / 0 |
| Shifted fifths | Standard | 70 | 37 → 39 | 8 → 5 | 15 → 12 | 98 → 84 | 2 / 0 | 0 / 0 |
| Shifted fifths | Strong | 70 | 35 → 38 | 5 → 2 | 14 → 11 | 60 → 51 | 3 / 0 | 0 / 1 |
| Shifted low arrivals | Standard | 56 | 41 → 41 | 0 → 0 | 3 → 3 | 128 → 128 | 0 / 0 | 0 / 0 |
| Shifted low arrivals | Strong | 56 | 37 → 37 | 0 → 0 | 2 → 2 | 143 → 143 | 0 / 0 | 0 / 0 |

The 126 recorded arrangements use 182 unique clips, 28 instrument or technique labels and all eight instrument families. The shifted panel changes spacing, gain, transposition and residual tuning on those same pairs. It is a transfer check on reused sources. A missed acquisition during a mixture may still report a real prior note. A reading near the inferred false root is a warning flag, particularly on detuned or harmonically ambiguous mixtures.

The [unrestricted routing pilot](partners-summary-pilot.csv) recovered 13 of 14 false-root trials on 108 synthetic Standard pickup pairs but lost both previously successful sparse-root trials. [Additional partial checks](partners-summary-strict.csv) restored those two. [Selective routing](partners-summary-routed.csv) retained those improvements without sharing unrelated MIC behavior. The first 100 synthetic arrangements are also the controls in guards-v016.csv. Count these only once per setting.

In the recorded fifths, the new pickup logic recovered harp, piano and tuba targets. Some false readings now give way to gaps, especially on the pizzicato cello. The shifted arrangements produced no lost timely hits, but the third matched reading on one Strong pickup bassoon transition moved from 396.961 to 420.771 ms. Neither reading-level recovery nor the false-root count describes perceived latency on a handset.

## Extreme bass and acoustic boundaries

The first row group is a subset of the second. The transposed collection contains 390 stimuli, including 90 unfiltered excerpts plus bass-shelf, high-pass and missing-partial variants. A label-guided spectral check supports 375, including all 90 unfiltered inputs. The separate duration-preserving experiment supports only 20 of 30. [Spectral measurements](spectral.csv) include unsupported cases so failed pitch shifts are visible. No fixture here is a natural recording of C0 through G♯0. The transposition range and distortion are deliberately severe. The 50-cent threshold measures gross pitch identification, not fine tuning accuracy.

| Inputs | Profile | n | Hit by 500 ms | Hit by 1 s | All blank | Other runs | Octave runs | Changed digests |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Raw transposed | Standard MIC | 90 | 51 → 51 | 63 → 63 | 12 → 12 | 16 → 16 | 0 → 0 | 0 |
| Raw transposed | Pro Strong MIC | 90 | 47 → 47 | 59 → 59 | 18 → 18 | 16 → 16 | 0 → 0 | 0 |
| Raw transposed | Basic MIC | 90 | 47 → 47 | 58 → 58 | 18 → 18 | 16 → 16 | 0 → 0 | 0 |
| Raw transposed | Pickup | 90 | 62 → 62 | 80 → 80 | 6 → 6 | 17 → 17 | 7 → 7 | 0 |
| Transposed, supported | Standard MIC | 375 | 192 → 192 | 248 → 248 | 64 → 64 | 83 → 83 | 12 → 12 | 0 |
| Transposed, supported | Pro Strong MIC | 375 | 173 → 173 | 222 → 222 | 92 → 92 | 74 → 74 | 8 → 8 | 0 |
| Transposed, supported | Basic MIC | 375 | 173 → 173 | 223 → 223 | 92 → 92 | 74 → 74 | 8 → 8 | 0 |
| Transposed, supported | Pickup | 375 | 199 → 199 | 293 → 293 | 36 → 36 | 122 → 122 | 43 → 43 | 0 |
| Fixed time, supported | Standard MIC | 20 | 11 → 11 | 17 → 17 | 2 → 2 | 3 → 3 | 0 → 0 | 0 |
| Fixed time, supported | Pro Strong MIC | 20 | 11 → 11 | 15 → 15 | 4 → 4 | 3 → 3 | 0 → 0 | 0 |
| Fixed time, supported | Basic MIC | 20 | 11 → 11 | 15 → 15 | 3 → 3 | 3 → 3 | 0 → 0 | 0 |
| Fixed time, supported | Pickup | 20 | 12 → 12 | 15 → 15 | 2 → 2 | 6 → 6 | 3 → 3 | 0 |
| Synthetic in route | Standard MIC | 132 | 120 → 120 | 120 → 120 | 12 → 12 | 0 → 0 | 0 → 0 | 0 |
| Synthetic in route | Pro Strong MIC | 132 | 119 → 119 | 120 → 120 | 12 → 12 | 0 → 0 | 0 → 0 | 0 |
| Synthetic in route | Basic MIC | 132 | 119 → 119 | 120 → 120 | 12 → 12 | 0 → 0 | 0 → 0 | 0 |
| Synthetic in route | Pickup | 132 | 131 → 131 | 132 → 132 | 0 → 0 | 0 → 0 | 0 → 0 | 0 |

The stretched instruments respond quite differently. On v015 Standard MIC, the unmasked transpositions of a single electric bass and a single pizzicato double bass reached 9/9 within 500 ms each. A single Kawai A0 and a single marimba sample reached 0/9 even within a second. The pipe organ reached five by one second but often reported other notes first. Source count matters. These examples describe the renderings of individual recordings, not a transferable ranking of instrument families.

The last row group includes synthetic C0 and C8 inputs inside the relevant automatic or selected string contract. The 18 additional automatic trials per setting deliberately extend 60 cents outward. A near reading on a slightly out-of-range signal can arise from measurement error. At A4 = 390 Hz the outward C0 missing-first-partial control in Standard MIC already produced a sustained octave on v015. Exact predicate tests do not imply that the physical pitch will always be inferred correctly.

## Why keep the two range and target exits

Both [v015](contracts-v015.csv.gz) and [v016](contracts-v016.csv.gz) pass 8,282 cases using the original scoring statements and production resolver. They agree on 4,040 accepted candidates and all expected rejections. The 1,616 range exits enforce full or local analysis windows. Their removal could admit a frequency outside a bank's valid region. The 2,626 target exits protect C0/C8 margins and the selected preset or lock. The test independently checks target frequencies, string indices, snap limits and held-string hysteresis at both sample rates and 101 reference values. Neither check rounds the measured frequency to a target.

## Isolated low-frequency probes on v015

We verified full native output hashes for 980 traced Standard and Basic trials before 2,591 isolated reruns. The 390 transposed treatments and 100 controls were each traced in both settings. Counts below refer to the selected reruns and include repeated uses of each source.

- Removing the deep-comb test at line 1215 on all 599 near-guide transposed trials recovered six early hits and lost 19. It introduced 25 sustained octave runs and removed two. Line 1252 reached no guide-adjacent hypothesis on C0–G♯0. Its 26 targeted control reruns did not change the status tracks.
- Removing line 1352 on 211 near-guide transposed trials recovered two early hits. It also introduced one other run. At one second two hits appeared and two were lost. The evidence does not support removing this condition across the board.
- Relaxing line 797 on 332 selected early failures recovered one early hit and introduced eight other runs while removing two. By one second five hits appeared but nine were lost. Removing the line 1758 score floor on 318 early failures recovered one early hit and introduced an octave run.
- Trials with no near-guide candidate are not evidence that a gate is unnecessary. Earlier rejection, a later score threshold, target selection or tracker history can mask the effect of changing one exit. No per-line total should be added to the release hit count.
