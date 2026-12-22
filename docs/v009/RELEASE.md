# MODEL 110 · v0.0.9 engineering record

19 December 2026 · Android version code 9

[Validation report](../../validation/v009/README.md) · [Earlier release record](../v008/RELEASE.md)

The release targets tuning response in a sustained MONO note while preserving note acquisition, octave selection, voiced-state continuity and the previous handling of beating partials. Accurate acoustic measurement remains the highest priority. The analysis rate, supported reference and note range, microphone thresholds, Basic/Pro configuration, POLY and public app README remain unchanged. The English and Korean version history is updated without changing its compact scrollable layout.

## 1. Baseline and test design

The previous Android source archive was extracted and compared with the independently verified v0.0.8 host core. New tests were defined and run on that baseline before accepting a new engine version.

- Controlled phase-continuous waveforms distinguish actual pitch change from amplitude-only modulation and interference between stationary sources. They include fine and wide turns, reversals, different attack and decay profiles, missing fundamentals, independent envelope troughs and close-source beating.
- A separate successor/overlap panel examines persistent earlier notes during subsequent plucks or attacks.
- Recorded-audio dynamic replays resample actual instrument signals with a continuous time map, independent of the candidate's output. Matched controls use the same playback mapping and bounds. They complement the fixed-pitch instrument recordings and the A4/range tests already supplied.
- Six supplied field videos are replayed with the recorded PCM decoded from the video. The captured display and spectral reference are independent evidence; video timing and compressed audio are not equivalent to an on-device PCM/ground-truth capture.
- Both suppression modes are measured separately, including four native harmonic bands in the controlled and selected field recordings.

See [the motion test design](../../tests/motion9/synthetic/README.md), [recorded motion reproduction](../../tests/motion9/recorded/README.md), and [field reproduction](../../tests/motion9/field/README.md).

## 2. Keep the detection result and the tuning measurement independent

The field analysis revealed several instances in which a valid candidate moved with the sound while the filtered output remained near an earlier note. In the earlier implementation the ordinary quadrature pitch loop, candidate ranking and selected/published track share information. A more aggressive attempt to advance the existing filter also changed its continuity decisions on overlapping tones. A guitar recording gained 23 missing frames and the chromaharp tuning recording gained 154 in early experiments. These changes were rejected.

In the new implementation the original quadrature pitch loop runs unchanged. The existing candidate decision and state updates happen first in `mono/selection.cpp`. After the normal output and its persistent tracking history have been computed, `followContinuingOutput` may update the current published measurement. The corrected frequency, chromatic target and modified harmonic presentation fields are not fed back into the existing candidate scorer, tracker, release state, PLL or harmonic history. This separation prevents an output correction from creating a new note or sustaining a frame that the ordinary detector considers absent. The ordinary detector still owns attacks, handoffs and very low/high register detection.

## 3. Confirm real sustained partial motion

`mono/strobe.cpp` maintains a six-hop ring buffer of the selected frequency, ordinary filtered estimate and up to twelve measured spectral partials. New correction requires a continuing note in the 68–880 Hz region, at least 18 tracking hops, adequate tonal evidence and at least a nine-cent discrepancy. The ordinary output must have remained nearly stationary while the candidate moves. A spectral match uses measured peak locations rather than inferred harmonic frequencies.

The relative movement of at least three persistent partials must agree with the candidate in two consecutive subintervals. Partials must retain significant amplitude throughout the history; the set of orders must have a greatest common divisor of one. A single overtone, static strong harmonic, or lone phase reversal does not qualify. The relation uses relative cents displacement, preserving fixed stretching of string partials. Verification relaxes only after valid movement, with remaining consistency checks and a limited follow interval.

A rejected prototype also allowed monotonic candidate history plus agreement of two PLL tracks to start the correction. A close unequal-amplitude A2 pair at a 1.7 Hz frequency difference generated repeatable false starts during its envelope valleys. The two source pitches were stationary; the prototype briefly published beyond either physical source. This is why a momentary dual PLL consensus, even with a smooth candidate trajectory, cannot start the release correction. The physical-partial path is now mandatory. The same phase evidence is still useful after independent movement has already been confirmed.

The correction smooths its estimate, bounds per-hop movement, requires continued corroboration, and temporarily holds its last supported estimate across a short evidence gap. It retires when the normal estimate catches up and resets on onset, overlap, lost track or discontinuity. After prolonged insufficient evidence it returns toward the ordinary estimate. This deliberately avoids a blanket reduction in damping or noise suppression.

## 4. Preserve independent strobe evidence

The existing harmonic bank remains independently tracked. During a verified correction, a low-confidence fallback can use the corrected fundamental and estimated stretch. An independently measured, confident harmonic may catch up only when its own phase measurement and crest or persistent amplitude support it. An absent harmonic remains absent. The corrected chromatic target is checked against the current reference and range; a preset correction cannot transfer the matched string. The phase-offset accumulator keeps the published harmonic phase coordinate consistent when the output target differs from the ordinary target.

The published measurement is still an estimate, not a unique physical truth in the presence of two equal or unequal nearby pitches. Sparse or rapidly decaying notes may not provide enough evidence for the new path. Slow and weak tuning adjustments, extremes of the supported pitch range and other cases therefore retain the pre-existing behaviour. The new path is intended to rescue clearly confirmed, significant, sustained pitch changes rather than to act as a global fast-response setting.

## 5. Implementation and packaging

Only the four MONO files `mono_engine.hpp`, `mono_engine.cpp`, `selection.cpp` and `strobe.cpp` change in the native core. No new third-party library, include-chain module, sample buffer or FFT bank is introduced. The app keeps the 26 core translation units already enumerated in CMake. Additional computation consists of bounded peak lookups and a small fixed-size history. Native host validation is not a substitute for ARM/MEMS device measurements or thermal profiling.

The app ZIP contains the owner's original Git-ignored `local.properties`, the Gradle wrapper JAR, and no test or validation files. The Dev ZIP contains the English development record, host replay scripts, test plans, metrics and version-specific reports. Private recording files and synthesized PCM are excluded. The original reference-audio package remains a separate input to replay tests.
