# Independent settling confirmation

[Scoring and replay](../../../tests/v0.1.1-dev16/confirmation/README.md) · [Results by family, size and path](summary.csv) · [Transitions](transitions.csv) · [Source-level uncertainty](uncertainty.csv) · [Changed streams](changed.csv) · [Changed movement callbacks](changed_callbacks.csv)

The 48 files are disjoint by upstream file digest from the 96 historical settling sources. Each contributes 30 movements, so the 1,440 replays are dependent. No reduction in departures or unresolved trials was observed. One strict hold was lost. Leaving out the one contributing recording removes the difference. The 45-file subset that also excludes the earlier dev3 holdout, release18 tails and motion9 recording list had identical output streams.

| Fixed dev15 controls | dev15 | dev16 |
| --- | ---: | ---: |
| Arrivals / follow-up eligible | 782 / 752 | 782 / 752 |
| Departures / unresolved after >1 cent | 122 / 34 | 122 / 34 |
| Sustained excursions >5 cents | 2 | 2 |
| Strict final confirmations / holds | 627 / 248 | 627 / 247 |
| Valid observations | 25,630 | 25,630 |
| Arrival median / P90 on the same arrivals, ms | 240.54 / 478.27 | 241.08 / 478.27 |
| Mean absolute deviation, cents | 1.242955 | 1.243289 |

All 37 changed callbacks were on six downward 2.4-cent turns in the same Hang recording, plk_han_062_009. The standard through-dip replay confirmed arrival at 320.14 ms in dev16 versus 201.09 ms in dev15. Its time outside tolerance rose from 47.62 to 119.05 ms. This was the sole lost strict hold. The file-cluster bootstrap interval for the change in holds was −3 to 0 among 1,440 replays. A degenerate interval for unchanged events only describes the observed files. It cannot bound the risk on new recordings.

The spectral check yielded 106 departures and 12 unresolved trials in both builds, with just 196 eligible and 21,159 valid readings. In the [time-aligned sign pairs](differential.csv), turn errors were unchanged. On 12,690 supported post-turn observations the response error increased from 0.965753 to 0.966089 cent and common displacement increased from 0.710020 to 0.710316 cent, measured as mean absolute values.

## Controls and coverage

Across 2,280 replay jobs per build, 166,028 callback timestamps matched. Detection, targets and all four strobe channels were unchanged. The 120 additional irregular-block replays per build produced byte-identical traces. Removing six hops of pre-roll did alter the onset history. At 2,292 aligned post-onset samples each build had three detection differences and 82 pitch differences greater than one cent between long and short pre-roll. See [diagnostics](diagnostics.csv).

All 480 synthetic two-step streams and 24 fixed-carrier streams were unchanged. The [timing table](timing.csv) shows 345 halfway crossings at a median of 126.83 ms, with 282 and 310 strict endpoint confirmations at 900 and 1,200 ms. These crossings use a different protocol from continuous-turn and paired reversal tests. Fixed-carrier tests had 52 adjacent steps greater than one cent in both builds.

## Longer observation windows

No historical recording supports 900 or 1,200 ms after the original stop. The [additional trials](horizons.csv) use either an earlier stop at the recording's original speed or an explicit −800-cent retiming sensitivity run. The retimed panel reproduced all 192 archived dev15 PCM and driver stream hashes. The [endpoint counts](horizon_summary.csv) below are identical between builds. Per-trial checks also found zero transitions in these outcomes. The earlier stop and retimed panel changed 8 and 9 pitch callbacks respectively across all streams. All other fields matched.

| Condition | Endpoint, ms | Trials | Three supported readings | Strict returns | Last reading beyond 1 cent | >1 cent run and no strict return |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original speed, earlier stop | 600 | 192 | 167 | 117 | 32 | 11 |
| Original speed, earlier stop | 900 | 192 | 163 | 112 | 37 | 13 |
| Retimed | 600 | 192 | 166 | 98 | 52 | 12 |
| Retimed | 900 | 192 | 160 | 104 | 41 | 12 |
| Retimed | 1,200 | 192 | 162 | 95 | 44 | 19 |

The final column retains the original arrival clock and extends the search for an excursion through the indicated endpoint. Unsupported final triples are never counted as returns. The per-build observation counts include both signs on 96 excerpts.

## Candidate recheck

The roster was selected before the first candidate. After removing the extended correction on a fading partial, the complete confirmation and longer-window protocols were repeated on the same roster. All input and output hashes, changed callbacks and scores matched the first candidate. Only the native archive identity changed. This second pass verifies consistency on the same files and adds no new independent recordings.
