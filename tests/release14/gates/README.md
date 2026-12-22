# MONO gate review

[Measured counts](../../../validation/v014/gates/summary.csv) · [One change per probe](../../../validation/v014/gates/bypass.csv) · [Engineering decisions](../../../docs/v014/RELEASE.md)

These diagnostics operate on complete recordings of take 2607. Reuse the acquisition labels, thresholds and sample clocks from [the field panel](../field/README.md). For each build there are 70 certain changes × 9 starting offsets × 2 MIC profiles. The profiles are Standard at −66 dB and Basic Strong at −68 dB. Pro Strong at −66 dB has a separate full release comparison in the field panel.

Run from the Dev root with assertions enabled. The first three commands require no audio.

~~~sh
R=tests/release14/gates
V=validation/v014
python3 "$R/audit.py" --verify --out "$V/gates"
python3 "$R/bypass.py" --verify --out "$V/gates"
python3 "$R/reconcile.py" "$V"
~~~

To replay the source experiments supply the previous and current Android projects, the matching archives from tests/range/native.py, and the original mono 48 kHz float PCM used by the field scripts. Use absolute paths and a new output folder. The first capture compiles a temporary copy of two files with trace calls and links them before the production archive. No production source is edited. The instrumented player is checked against an ordinary player on the same input. Each capture records SHA-256 digests for the six output fields. The reconciliation step compares these with the separate ten-field release replays and all measured strike labels.

~~~sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
work="$(mktemp -d)"
python3 "$R/audit.py" --version v013 --app "$OLD_APP" --build "$OLD_BIN" --pcm "$PCM7" --out "$work"
python3 "$R/audit.py" --version v014 --app "$APP" --build "$BIN" --pcm "$PCM7" --out "$work"
python3 "$R/audit.py" --out "$work"
python3 "$R/bypass.py" --app "$OLD_APP" --build "$OLD_BIN" --pcm "$PCM7" --out "$work"
~~~

## How to read the columns

Every letter counts hops with at least one observation inside ±50 cents of the measured reference. The run column is the longest consecutive sequence. The ms column measures the first appearance from the attack and stays empty for a missing candidate. Later windows can create, replace or remove observations. Comparing two columns alone cannot assign blame to one line of code.

| Column | Measurement point |
|---|---|
| A, B, C, D | Following the mid, short, long and sub-bass passes |
| G, H | Following treble verification and the resonance check |
| J, K | Immediately before and after sparse attack processing |
| L | Final candidates passed to the pitch tracker |
| W | Tracker decision, including a possible gap bridge |
| strict | Three matching published readings before the deadline |

Among missed attacks, absent means no matching L candidate. Brief means at least one L candidate but a run shorter than three. Lost selection means the longest L run reached three and the longest W run did not. Lost output means W reached three while the published output did not. The gain counter for the sparse stage counts events where K has more matching hops than J, including already successful notes. A failure after L can also result from a late nomination.

## Isolated conditions

The single-condition probes use the v0.0.13 source and core exclusively. The distance probe changes only the sparse rescue comparison to 735 cents. The other probes bypass a single continue statement in the baseline scorer at the indicated source line. Do not run the patch generator against an unrelated revision. Rows are paired by suppression, label and offset. The integer error fields use the strike scorer rather than the more restrictive continuity rules of the separate register audit. Each test retains all earlier decisions. A later difference can be a consequence of the earlier trajectory.

## Why the pair guard became narrower

[Changed decisions on 2599](../../../validation/v014/gates/2599-changes.csv) · [Latest kalimba counts](../../../validation/v014/gates/2607-counts.csv) · [Build identities](../../../validation/v014/gates/earlier/identity.json)

Run `python3 tests/release14/gates/decision.py validation/v014` from the Dev root. It replays the scoring on saved frequencies from v0.0.13, the discarded candidate and the release. The earlier folder contains a separate diagnostic data set. No figures from that folder enter the primary release totals.

The discarded candidate has two source differences from the shipped `mono/attack.cpp`. Its adjacent-partial renewal checked up to a factor of 8.1 in place of 4.1. Its continuing upper-mode check accepted a level at least 0.55 times the root, in place of the full root level. The earlier folder stores the SHA-256 of both source files so an isolated reproduction can check these substitutions. Use only temporary copies when reproducing a discarded build.

The changed-decisions table retains all strictly acquired, sustained octave or sustained divisor statuses that differ among the three versions. It uses the older 2599 register rubric, which excludes prior pitches from the divisor flags. Its Strong setting corresponds to Basic MIC at −68 dBFS. The 2607 table uses the newer strike annotations. The last column counts readings in the 1,600–1,700 Hz band between 22.23 and 22.58 seconds over all nine starts. Diagnostic flags and note acquisition are separate measures.
