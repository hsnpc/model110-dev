# MONO regression replay for dev17

## Environment and scope

Use a fresh scratch directory outside the source and developer kit. Set DEV to the extracted developer kit, BANK to the expanded recordings directory, APP15, APP16 and APP17 to the three project roots, CORE15, CORE16 and CORE17 to their native core.a archives, and SCRATCH to a writable work directory. Use absolute paths. The native archives, jobs, play and build.json are generated together by tests/range/native.py. The historical archives require the original compiler options and GCC 14.2. Use Linux, Bash, Python 3.11+ with NumPy, SoundFile and SciPy, and the bundled audio helper. Private video decoding requires ffmpeg. Keep assertions on. JOBS controls the worker count. For the private checks set FIELD and OLD to directories with the three primary and twelve older private videos. Do not export video, PCM, playback caches or private filesystem paths.

The screened procedure depends on the exact dev16 and selected dev17 source pair. Use the direct procedure for an independent replay. The verifier checks the selected archives and expected findings. A different source revision requires a separate review of archive identities and any changed results. Results here describe deterministic host processing. Device microphone behavior and Android UI latency require separate measurement.

## Audit without replay

The audit reads only the developer kit and the report. It checks the historical references, archive identities, counts, bank acquisition and retreat thresholds, paired response times, score digests and coverage. It checks both the A9 release candidate and the separate A8 screen. This does not establish whether an unobserved internal path could have changed a retained row.

~~~bash
runner="$DEV/tests/v0.1.1-dev17/regression/run.sh"
here="$(dirname "$runner")"
python3 -B "$here/verify.py" "$DEV" "$DEV/validation/v0.1.1-dev17/regression"
~~~

## Screened replay of A9

Keep the same scratch directory between invocations. The prep stage checks all 12,988 PCM buffers and briefly uses about 4 GB. After prep, the screened procedure requires only a subset of those buffers. The inputs stage can reconstruct that subset after pruning the disposable bank/lab/pcm directory. Calibration requires complete dev15 continuous and off-grid replays. The route named direct in the old players is a gain-path choice, independent of whether a row was replayed.

~~~bash
bash "$runner" prep restore series15 grid15
bash "$runner" inputs screen-tails
bash "$runner" grid range bank extra series reverse
bash "$runner" controls tail-results auxiliary
bash "$runner" reuse pair finish
python3 -B "$here/verify.py" "$DEV" "$PWD/results"
~~~

The reuse stage checks complete matching interference and field evidence from the A8 screen. The optional host inventory also comes from the A8 no-fixtures run. Set A8_RESULTS to an alternate copy of that report if needed. All reportable files are written to results. The intermediate report directory belongs to the old runner. Its second-arm labels follow the original dev16 scripts even when the supplied candidate is dev17. For each comparison the new scripts read the archived dev16 data separately.

## Basis of the screen

A retained row requires complete evidence on every relevant callback. Equality of the final result alone is insufficient. The dev16 validation describes how its own selected archive was assembled. The published dev16 regression hashes and the dev15 calibration archives are the starting point for this replay.

* In dev16 the root check runs on a tracked copy of the original carrier after target selection, tracking, the four strobe outputs and earlier corrections. The other change from dev15 can add a small residual only on a previously uncorrected carrier. A nonzero residual prevents a root publication on the same carrier. Neither adjustment feeds tracking. A visible root publication therefore differs from dev15 on that callback. The driver emits 17 significant decimal digits or the equivalent binary values. For the bank it also records all four optical channels in hexadecimal.
* A new extension needs a predecessor exactly one hop earlier at the same target with a compatible sign. The first root qualification retains the dev16 tests including both original margins. A9 also attenuates corrections on the ordinary path when the absolute gap exceeds 3 cents. This requires a prior accepted hop since the entry gap must be below 2 cents. A9 checks its margins using the actual published result. We replay the originally affected groups and controls directly on A9, without inferring A9 outputs from A8 peak changes.
* The screen assumes that a dev16 root publication capable of starting a different continuation is visible in the output evidence. A sub-resolution cold correction could hypothetically round to exactly the carrier frequency yet save internal state. A later gap over 3 cents could then pass a pitch margin only after the A9 attenuation. The archived digests cannot rule out this hidden sequence. Interruptions break the chain. Treat retained values as conditional comparisons. Use a full replay to remove this assumption.
* The bank compares all 69,390 full-stream pairs between dev15 and dev16. It recaptures every differing start, at least one control per instrument and all starts on the named natural recordings. Each candidate strobe digest must match. Every differing candidate MONO stream triggers a direct dev16 replay and a comparison of every callback, acquisition classification and onset. The original signed motion and retreat routines measure changes on their existing windows. Span counts start from the dev16 histograms. A change in detection, target, tracker or non-pitch output fails the run.
* For continuous response and the off-grid test the entire dev15 calibration runs first. The corrected series and travel scripts refresh whole affected groups including both signs, profiles, neighboring paths and their controls. They then run the original scorers. The reversal test compares all four inputs to each paired measurement. If either sign of a hold or reversal was edited on dev16, the entire source is replayed. The retained times come from complete output matches for all inputs. At least one source per family and the flagged chromatic harmonica supplement these checks.
* For the auxiliary range test, the scorer sees only callbacks from onset to 500 ms. Both complete dev16 reference tables are reconstructed and verified against the published digests. Every row's timestamps, mode, support and track are checked. Sources whose first scored callback is tracked or whose dev16 score window differs from dev15 are replayed in both modes. The remaining windows start blank and preserve every subsequent callback frequency. The blank breaks any predecessor chain from pre-roll. The two remaining archived full-digest tables cover all acoustic and treble level trials. Dense starts recheck every edited key and one control per source in both versions. The seven legacy field-control panels are replayed. The separate tail screen instruments the dev16 publication site only, verifies each table against its frozen digest and triggers a direct candidate rerun of any panel with a hit.
* Interference uses twelve ordered PCM and output manifests. A8 additionally reran 864 unison streams. All 93 field traces match the archived dev15 and dev16 evidence. A8 additionally reran four standard zero-pad older recordings and checked all 15 decoded PCM hashes. The A9 screen retains these two panels. The separate 19 disabled host checks remain skipped.

## Recreating the A8 screen

In a disposable copy of the selected A9 project use `patch -p1 < "$here/screen-a8.patch"` at the project root. Build a separate native archive from that copy and point APP17 and CORE17 there. Use a fresh scratch directory. Set HOST_LOG to the matching host suite results.json generated in no-fixtures mode. The optional host check inventory requires it. FIELD and OLD can point to the same private input directory when it contains all 15 videos. The field stage verifies each decoded input hash. The published A8 screen uses older recordings 2541, 2584, 2585 and 2586 as direct controls. Export FIELD_ALL=1 to rerun all 93 traces.

~~~bash
export A8=1
bash "$runner" prep restore series15 grid15
bash "$runner" inputs screen-tails
bash "$runner" grid range bank extra series reverse
bash "$runner" unisons controls tail-results auxiliary
bash "$runner" audio field
python3 -B "$here/host_overlap.py" "$HOST_LOG"
bash "$runner" pair finish
python3 -B "$here/verify.py" "$DEV" "$PWD/results" A8
~~~

## Independent direct replay

Use a fresh scratch directory with APP17 and CORE17 pointing to A9. Retain all bank PCM. Supply the private inputs and matching A9 host log as for the A8 screen. The full path recomputes all panels even where dev16 never published a root correction. If an interference digest differs, inspect the differing recordings and the legacy safety driver output before promoting. The scorer stops instead of carrying over the affected panel.

~~~bash
unset A8
export FULL=1
bash "$runner" prep restore series15 grid15
bash "$runner" grid bank series reverse
bash "$runner" unisons reversal mirror fixed held modulation expanded beats deep trough recorded late
bash "$runner" tails range controls levels auxiliary
bash "$runner" audio field
python3 -B "$here/host_overlap.py" "$HOST_LOG"
bash "$runner" pair finish
python3 -B "$here/verify.py" "$DEV" "$PWD/results"
~~~

## Comparing an additional host log

Use the matching archive in CORE17 and the same developer kit. The following form compares the fixture identifiers against the stored input inventory. It does not replay or decode audio. The output can be compared byte-for-byte with the A8 optional host inventory.

~~~bash
python3 -B "$here/host_overlap.py" "$HOST_LOG" --stored "$PWD/results/field/inputs.csv" --out "$PWD/optional-a9.csv"
cmp "$PWD/optional-a9.csv" "$PWD/results/field/optional-host-checks.csv"
~~~
