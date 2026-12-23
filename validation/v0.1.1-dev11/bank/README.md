# MONO recording bank

[Reproduction and scoring](../../../tests/v0.1.1-dev11/bank/README.md) · [Three-version results by family and instrument](three-versions.csv) · [Run coverage](coverage.json)

The host C++ player ran the frozen dev11 build on all 69,390 starts and all 24,693 controls. The two older builds use their full recorded runs. [Input checks](input.log) read the original excerpts, recomputed 12,988 buffers and verified their bytes. [Baseline checks](baseline.log) verified the 69,390 streams and 4,841,472 callbacks for each prior build, plus nine primary tables and 16 control tables. Dev9 and dev10 produced exactly matching records in this bank. Paired tables use dev9 as the shared baseline. The separate tuning studies contain cases where the earlier versions differ.

## Results

The [primary result tables](paired-hashes.csv) and [control tables](control-hashes.csv) have the same content in all three runs. Every MONO stream on the main bank matched, including the timing of each reading. This establishes unchanged detection on the tested starts. The errors below remain in all three versions.

| Family | Starts | Correct lock | Empty | Wrong run | Octave run | Median lock time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bowed | 11,808 | 10,546 | 771 | 1,332 | 608 | 185.9 ms |
| Brass | 8,352 | 7,550 | 738 | 388 | 102 | 166.7 ms |
| Free reed | 1,314 | 1,300 | 0 | 18 | 18 | 137.6 ms |
| Organ | 1,458 | 1,168 | 29 | 456 | 349 | 156.8 ms |
| Piano | 11,484 | 10,314 | 891 | 202 | 22 | 164.7 ms |
| Pitched percussion | 8,406 | 5,782 | 1,446 | 911 | 258 | 143.5 ms |
| Plucked | 11,466 | 8,898 | 1,753 | 722 | 344 | 167.3 ms |
| Woodwind | 15,102 | 14,568 | 252 | 877 | 415 | 140.9 ms |
| **All** | **69,390** | **60,126** | **5,880** | **4,906** | **2,116** | **158.7 ms** |

Across the C6–C8 subset, 9,090 of 10,944 starts reached a nominal lock. There were 1,427 empty starts, 558 wrong runs and 198 octave runs. Among all frequencies, 45,813 of 60,100 evaluable follow-ups stayed on the nominal note. The large number of empty starts in plucked instruments and pitched percussion, and octave errors in organ recordings, warrant separate acquisition and decay investigations.

Of 2,421,436 same-target pairs, 38,876 differed by more than 5 cents. Of 2,350,058 same-target triples, 973 had an excursion above 5 cents. The same counts and event positions held across the versions. At target boundaries, 1,802 of the 22,008 same-target pairs exceeded 5 cents. All 666 adjacent-semitone pairs and 236 wider leaps also kept their original steps.

## Reading the results

- [Acquisition](summary.csv) covers 3,247 excerpts from 2,577 distinct upstream files, 71 instrument groups and eight families. Every excerpt is replayed with several combinations of gain, sample rate, mode and start offset. A correct lock requires three successive readings within 50 cents of the catalog note. A wrong or octave run also needs three successive readings. The counts can overlap on a single start. Empty means no reading during the scoring interval. Source detuning, vibrato, and short notes can all affect these measures.
- [Acquisition deadlines and follow-up](instrument-pairs.csv) hold the interval after the original lock fixed. Follow-up requires at least three more readings. Continuous means every remaining callback is tracked on the nominal note. [Stability](stability.csv) covers native callbacks with a common target. A one-frame excursion measures how far the center pitch lies outside the interval of its neighbors. Thresholds are strict and expressed in cents.
- [The new boundary check](boundary-steps.csv) uses the 2,412 starts with a baseline reading 44–56 cents away from its displayed reference. The measured step is the change in native frequency, in cents. A change of display target alone does not create a frequency step. A large step can represent actual motion. None of these pairs is automatically classified as a false handoff.
- [Low-note probes](bass-grid.csv) use two pairs of analysis windows and separate acoustic references for the root and agreeing upper partials. The 11,520 low starts are a subset of the main bank. [Additional controls](controls.csv) include transformed recordings, the edges of the tuning range, treble levels, overlapping tones and decay.
- [Ocarina](ocarina-summary.csv) and [muted trumpet](muted-summary.csv) contain many alignments of a small selection of recordings. These are focused checks of MONO plus the four harmonic channels. The full-bank hashes cover native MONO frequency, status, target, sample position, clarity and level. They do not cover the Android display or device latency.

## Diagnostic subset

The [dev10 estimator check](prepass.csv) covered 22,382 starts in queue order before the candidate replay. Of these, 18,220 reached the estimator at least once. The split check ran on 6,771 starts and the weak-root check on one. Neither branch proposed a replacement pitch. This subset is useful for checking invariance with ordinary recorded tones. It has little sensitivity to estimator behavior during actual tuning. The separate controlled pitch changes exercise those paths. [Batch hashes](prepass-batches.csv) identify the exact subset.
