# MONO scorer and tracker diagnostics

This is a host-only experiment on the two release engines. No diagnostic writes or branch toggles are compiled into the Android project. Run from the Dev directory with Python 3, NumPy, GCC 14.2 or a compatible C++17 compiler, and unmodified app source trees. Assertions must remain enabled. Build the corresponding native archives with tests/range/native.py. The 48 kHz mono float32 soundtrack of 1000032594.mp4 must match the PCM digest in tests/release11/field/inputs.csv. Neither the video nor its decoded audio is distributed.

~~~sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
LAB=$(mktemp -d)
G=tests/release15/gates
# OLD_APP and APP are the v0.0.14 and v0.0.15 app roots
# LEFT and RIGHT are the respective absolute paths to core.a
# PCM points to the unpadded 48 kHz recording
python3 "$G/instrument.py" --app "$OLD_APP" --archive "$LEFT" --pcm "$PCM" --work "$LAB/a"
python3 "$G/instrument.py" --app "$OLD_APP" --archive "$LEFT" --pcm "$PCM" --work "$LAB/a" --bypass 1739 1605 1617
python3 "$G/contexts.py" --app "$OLD_APP" --archive "$LEFT" --work "$LAB/a" --out "$LAB/reports"
python3 "$G/instrument.py" --candidate --app "$APP" --archive "$RIGHT" --pcm "$PCM" --work "$LAB/b" --jobs 1
python3 "$G/score.py" --work "$LAB/a" --candidate "$LAB/b" --out "$LAB/reports" --bypass 1739 1605 1617
python3 "$G/check.py" "$LAB/reports"
~~~

For a data-only check against the archived piano traces, run `python3 tests/release15/gates/check.py validation/v015/gates --raw validation/v015/piano/raw`. Omit `--raw` for standalone trial checks. Running contexts.py depends on the unchanged driver source generated in the first step. The three bypasses compile separate scoring units, applying a single conditional change above 1,150 Hz throughout the prefix. Earlier history can influence later notes. All probes here are development diagnostics. Do not add their results to production hit counts.

## Input and timing

The full history up to 31 seconds remains intact. The driver prepends 0, 1,024 or 2,048 zero samples, then cuts after 31 seconds. A sample clock with a 0.0415 s media origin and 1,144 samples per output shifts annotation windows to compensate for that padding. The v014 Standard unpadded prefix also matches the start of a replay with a verified digest for the complete recording. Exact byte equality of ten output fields is required between each trace and its corresponding untouched driver. The stream digests are in streams.csv.

The test compares the same 50 chromatic attacks in each of three alignments for each profile. These 150 trials per profile are correlated. The three profiles are Pro Standard at −66 dBFS, Pro Strong at −66 dBFS and Basic Strong at −68 dBFS. Use a ±50 cent window around the measured guide. A strict hit ends at the third consecutive match before the next onset or 500 ms, whichever comes first. Stages are independent observations. A short-lived candidate can still lead to successful output through bridging.

## Files and fields

* inventory.csv maps the 43 outer candidate exits to the prior audit. The historical hypothesis counts use a different panel. The 15 rows marked “Trace first” define the priority set. The same three production translation units are hash-checked before generating temporary probes.
* events.csv gives event identity, strict output totals, failure stage, number of near-guide hypotheses rejected and per-stage counts, longest runs and milliseconds to the third matching reading. The “absent” label means no tracker input matched. “late” means fewer than three slots remained at the first matching input. “brief” means earlier but never sustained. “selection” denotes three matching input hops with no corresponding three-hop winner. “before_repair” and “output” identify the first missing run after the winner.
* stages.csv aggregates event counts by register. The C6–C8 row includes both subgroups. A stage suffix of _seen requires any match and _three requires a run of three matches.
* publication.csv compares P and O within each replay. A changed reading differs in retained Hz at 0.001 Hz resolution. The to_ fields classify the result of each change. Added or lost readings count crossings of the ±50-cent threshold. Added or lost hits count events whose matching run crossed three readings. These counts include every correction made by recoverPartialSeries and do not isolate a single branch.
* hops.csv is keyed by version, mode, pad and hop. The strongest matching S peak is selected by SNR and L candidate by score. Rival is the highest scoring valid off-target L candidate. The A through H flags report presence. W, P and O retain actual frequencies regardless of matching. Output classes in precedence order are target, blank, preceding guide and other. The final class can reflect a release transient or annotation uncertainty.
* rejections.csv joins to hops.csv by the same four fields. Each row is one hypothesis whose rejection frequency was within tolerance. Distinct seeds in several spectral windows can map to a single target and a single hop. The first rejecting condition in the scoring loop is captured. The first gate 143 uses the seed frequency, as refinement has not happened. The fit used for 217 and 221 is still the seed fit. Multiple concerted gates can mask an intervention.
* exits.csv counts near-guide hypotheses and distinct affected hops by site. A rejection can coexist with a matching L candidate and with correct output. A site having zero rejections in this panel says little about the lower register.
* interventions.csv and bypass.csv give one-to-one trials and matched summaries of each separate v014 intervention. A flag outside3 requires three consecutive voiced, off-target, non-prior readings. Pitches can differ across that run. The octave3 flag restricts those to the half or double guide bands. Neither flag is a reviewed error label.
* contexts.csv and context_effects.csv cover synthetic weak-wake, target-lock and preset cases. See the [measurement notes](../../../validation/v015/gates/README.md) for these separate tests.

| Stage | Meaning |
|---|---|
| S | Raw short-window peaks with no quality threshold |
| A | Initial midrange analysis |
| B | Short-window merge |
| D | Long window, sub-bass and persistence |
| F | Overtone suppression |
| G | Treble verification |
| H | Resonance reconciliation |
| L | Tracker input |
| W | Tracker winner |
| P | Selected pitch before recoverPartialSeries |
| O | Final native pitch after any treble handoff and other output corrections |

## Rejection details

The FFT bin spacing in Hz identifies resolution. amp_gate is the primary fitted peak amplitude divided by the base gate. Missing peaks receive zero amplitude and quality. The margin is measured value minus the scalar reference below. A positive margin can still occur when a different clause rejects the hypothesis. An omitted margin means that no scalar was recorded.

| Exit | Selected scalar comparison |
|---|---|
| 143 | Initial first partial SNR against 2.35 |
| 988 | Number of tonal components against one |
| 1076 | Maximum sharpness against the adaptive 0.58 or 0.62 |
| 1084 | Lag clarity against 0.64 |
| 1094 | Mean sharpness against minSharpReq |
| 1617 | Primary SNR against minP0SnrReq |
| 1646 | Local concentration against minNbConc |
| 1655 | Amplitude relative to base gate against 0.30 |
| 1661 | Local concentration against 0.50 |
| 1667 | Primary SNR against 8.20 |
| 1684 | Primary SNR against the regular 10.50 or 8.50 continuum threshold |
| 1739 | Primary SNR against minGenSnr |
| 1758 | Comb score against 0.05 |

For gate 1076, mask bits 1, 2 and 4 indicate failed shape without confirmation, failed periodicity and failed concentration. For gate 1739, bits 1, 2 and 4 indicate at least two subtonal components, at least one raw low peak and low-band RMS at least 14% of high-band RMS. Bits 8, 16, 32 and 64 indicate weak discrete concentration, evidence of a middle-register comb, insufficient sharpness and insufficient SNR, respectively. These are component flags and may overlap.
