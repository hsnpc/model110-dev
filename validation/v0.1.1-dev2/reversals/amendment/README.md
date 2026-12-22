# Post-freeze audit

An additional tuning panel exposed handoff faults after P10. P13 tightens the entry test for a short turn and revises the continuation of an active correction. Both changes affect the reported pitch. The original P10 measurements remain recoverable from the [sparse stream ledger](stream-changes.csv), [frame differences](frame-changes.csv) and [table digests](coverage.csv).

## Replay scope

| Panel | Full P10 runs | P13 runs | P10 results reused | P13 output differs from P10 |
|---|---|---|---|---|
| Original and diagnostic | 4,770 | 158 | 4,612 | 5 |
| Direct transfer | 576 | 76 | 500 | 4 |
| Confirmation | 864 | 864 | 0 | 3 |
| Confirmation transfer | 144 | 144 | 0 | 1 |

Replays include controls. Every changed stream on the original roster, including the diagnostic and extra start turns, received a new native run. The 5,112 unchanged streams were carried forward after [checking the source scope](../../../../tests/v0.1.1-dev2/verify_scope.py) against the [P10 source records](../../pilots/P10.sha256). A first correction in P10 would change the reported pitch by at least four cents. The new entry rule can only disallow a correction. The other changes only execute after entry. A stream that matched dev1 throughout cannot enter the revised continuation path from the same initial state.

The 24 confirmation recordings were reserved for P10. Their complete P13 replay is a repeated check on that roster. The additional panel that prompted the amendment was separate. P11 was an intermediate pilot on all 275 P10-changed streams. All its trial scores matched P13, with a single pre-stop frame difference on a C6 hand chime.

## Differences

P13 differs from P10 on 13 streams from six recordings. All 20 changed pitch readings occur 74–157 ms before the last stop. Against the fixed time-mapped guide, nine readings moved closer and eleven moved farther away. The largest increase in instantaneous absolute error was about 7.01 cents on the soprano recorder. These are correlated frames, including repeated profiles on the same recording. The revision changed no post-stop observation or scored outcome under any guide, including timing, intermediate leg checks and interruptions. Across all four captures, P10 differed from dev1 on 275 streams and P13 differed on 267.

The retained P13 tables can be checked by running the following from the Dev root. The second command reconstitutes the P10 trial and stream tables from the final results and verifies their archived digests. The first command expects the final Android source tree in the APP shell variable.

~~~bash
python3 tests/v0.1.1-dev2/verify_scope.py "$APP"
python3 tests/v0.1.1-dev2/reversals/amendment.py validation/v0.1.1-dev2/reversals
~~~

The [full replay procedure](../../../../tests/v0.1.1-dev2/reversals/README.md) reprocesses every stream with the supplied engine.
