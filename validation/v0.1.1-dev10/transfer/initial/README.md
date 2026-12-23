# Initial candidate, rejected

These files describe native archive 8e210e02f23d56cfffea929c295d972c4f210eff7f5f771e5eed1317e746b2ab. The dev10 column in this directory refers to that initial candidate only. The final comparison is one level up. The initial run completed [14,328 comparisons](coverage.csv) before further gain tests were cancelled. [Eleven changed streams](changed-streams.csv) came from four source files. The [paired outcomes](paired-effects.csv) separate timing gains and losses.

The horn return improved at one callback. On [mirrored movements](mirrored-frames.csv), the trumpet B-flat 4 reverse movement arrived 23.810 ms sooner in Pro Strong and Basic. On oboe B-flat 4, one callback in each Standard slow and quick trajectory had increased absolute errors of 0.906 and 0.881 cents. One dry callback in Pro Strong and Basic also shifted by 0.947 cents. The [chromatic harmonica](changes.csv) had two changed callbacks before the turn began in both Standard and Basic. Its playback was shifted to 335.526 Hz, a separate test from the vibrato alignment check.

## Follow-up on the two mirror changes

[Twenty-seven starting offsets](reflected-offsets/summary.csv) gave 648 matched input pairs including 24 repeats. The initial candidate changed 110 streams. The table covers the 26 added offsets for the trumpet, each in three modes. A departure uses a strict quarter-cent band. The dry guide choice reverses some conclusions.

| Movement | Departures with dev9 dry | Departures with own dry | Adjacent steps over 1 cent |
|---|---:|---:|---:|
| Slow | 22 → 30 | 22 → 19 | 756 → 792 |
| Quick | 12 → 12 | 12 → 9 | 788 → 826 |
| Reverse | 10 → 12 | 10 → 10 | 807 → 846 |

Against the frozen dev9 dry guide, the quick and reverse movements arrived later in eight and eleven trials respectively. Against [each build’s own dry guide](reflected-offsets/own-summary.csv), trumpet response errors decreased on all three movements. Offline partial errors also decreased. The adjacent step counts are independent of the guide. With no imposed movement, one-cent steps rose from 717 to 752 on the trumpet and from 848 to 862 on the oboe. The number of steps above five cents stayed the same. Natural vibrato can produce steps, so the counts measure changes in output smoothness under the same input. This follow-up motivated a more conservative candidate.
