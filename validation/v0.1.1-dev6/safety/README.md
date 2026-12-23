# Independent response and detection checks

[Report](../README.md) · [Baseline identities](baseline.csv) · [All motion groups](motion/overview.csv) · [Fixed endpoint groups](motion/fixed-summary.csv) · [Field checks](motion/guards.csv)

The same audio can contribute to more than one comparison. Keep panel counts separate. Most controls report one observation per condition, including the sensitivity setting, start position and direction. Historical drivers can mention earlier release names. The paired fields here compare dev5 with dev6 directly.

## Private recordings

The three private soundtracks are one digital piano recording and two chromaharp tuning recordings. Three settings and nine start positions from zero through 2,048 samples in 256-sample steps produce 81 streams. A second manifest confirmed the same 405,906 callbacks. All 81 complete stream hashes match dev5, including pitch, detection state, target and recorded harmonic channels. The recordings establish parity on these inputs. They contain no separate physical pitch measurement of the strings.

[Raw stream hashes](field-raw.csv) identify all traces. [Per-stream fields](motion/field-streams.csv) and [guard results](motion/guards.csv) report specific effects. The field guard suite has 51 checks. The 19 optional archived Gemini fixtures belong to a different test set.

## Short turns, troughs and reversals

- [Short recorded turns](short/summary.csv) use 82 source clips and 738 settings. Both versions had 400 arrivals, 91 strict holds, 110 holds within one cent, 220 within five cents and 42 later losses. The reported middle arrival time stayed at 218.1 ms. All reported missing, wrong and octave totals match.
- [Valley tests](valley-summary.csv) cover 192 generated signals. [Slow drift](drift-summary.csv) covers 80 more. Both sets retained the original output traces. The separate [nearby amplitudes and phases](neighbor.csv) changed six readings in 192 additional trials. Around the troughs, steps over one cent stayed at 155 and steps over five cents stayed at 38.
- [Continuity](continuity/summary.csv) and [reversals](reversals/summary.csv) report the indexed control paths. [Reversal details](reversals/paired.csv) retain the guide, direction and source. Use the fixed guide label for the main paired count.
- [Unequal mixtures](mixtures.csv) and [swept pairs](sweep-pairs.csv) retain separate full, late and dip measurements when present. The motion suite also includes unchanged and moving controls and the 2,772-stream tuning panel. [Motion identities](motion/identity.csv) list the seven constituent panels.

## Interpretation

The study intentionally includes difficult cases with missed notes, octave errors, vibration and real pitch changes. A passing guard means the specified measurement met its threshold. The underlying errors are visible in the accompanying tables. Terminal, continuous-hold and first-arrival definitions differ across generations of the test suite. Each table compares identical clocks on the two builds.

## Where the response changed

All 612 continuity streams remained identical. Of 6,354 reversal streams, 25 changed at 54 callbacks. On the 4,956 fixed-reference movement trials, complete traversal increased from 698 to 700 and arrivals from 1,947 to 1,948. Holds within five cents stayed at 1,706 and three-reading terminal agreement stayed at 1,739.

There was one additional reading outside five cents in the first 100 ms after a reversal. Across 15,270 supported readings the count changed from 10,472 to 10,473. This occurred on the quiet soprano saxophone recording `iop_sopsax_novib_pp_c5b5_077` in Standard. The early error is retained in [the paired rows](reversals/paired.csv). The separate original tuning panel has a different clock, including a 100 ms settling allowance.

All 51 field checks passed. The 60 unequal beat mixtures had 628 to 627 steps above one cent, with 113 beyond five cents in both builds. The 108 swept-pair comparisons had 461 to 458 steps above one cent and 111 beyond five cents in both builds. The measurements of the trough and later hold are separate from the whole-stream counts.
