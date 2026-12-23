# MONO cancellation, motion and handoff checks

[Results](../../../validation/v0.1.1-dev11/safety/README.md) · [Existing controls](../../v0.1.1-dev10/safety/README.md)

## Reproduce the comparison

From the development kit root, use Python 3.12 with assertions enabled, NumPy 2.3.5, SciPy, SoundFile, libsndfile, GNU binutils and GCC 14.2 on x86-64 Linux. The published tables can be checked with Python alone.

~~~bash
python3 tests/v0.1.1-dev11/safety/verify.py
~~~

For an audio replay, provide the earlier projects, final app source, expanded recording bank and a fresh scratch directory. All paths must be absolute. The full run includes the original dev9 and dev10 comparison, which itself uses a dev6 reference.

~~~bash
export APP6=/path/to/dev6/InstrumentTuner110_Android
export APP9=/path/to/dev9/InstrumentTuner110_Android
export APP10=/path/to/dev10/InstrumentTuner110_Android
export APP11=/path/to/dev11/InstrumentTuner110_Android
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=2
bash tests/v0.1.1-dev11/safety/all.sh
~~~

The output goes to `$SCRATCH/report`. To reuse a verified run of the [previous protocol](../../v0.1.1-dev10/safety/README.md), link its complete scratch directory at `$SCRATCH/base` before running. Do not substitute the smaller published tables for these raw captures. The optional `NATIVE11` points to the directory containing a matching `core.a`. Compiler and source changes can alter exact hashes even when the measurements appear similar.

The comparison preserves the original schedules, clips and frame clocks. The legacy runner uses the slot called `dev10` under separate scratch roots for the proposal observer and the final library. [match.py](match.py) assigns version labels from the root and verifies binary digests. It checks the ordered inputs and outputs for every trial, all 23,616 scored short-turn frame rows, all short-turn trial scores and the 36 slow-turn metric rows. The short and slow checks are limited to those recorded fields. A slow-turn input entry identifies a seed. The remaining input entries identify PCM. Each ordered digest covers the corresponding column in row order with one newline after every value.

A separate diagnostic [observer](instrument.py) logs positive dev10 proposals before the final acceptance test. It adds a side-channel write in a temporary copy of one source file, using the exact archived dev10 object order and compiler. The original source tree stays untouched. An empty observer field denotes a panel with no observer replay. A numeric zero means that the observer ran without seeing a proposal. Final comparisons always require native dev11 output, regardless of the observer result.

## Recording controls

[recorded.py](recorded.py) uses two distinct recordings from each of eight families. The source list includes button accordion, chromatic harmonica, harp, electric guitar, two bowed violin recordings, alto recorder, oboe, trumpet, tuba, two organs, two piano recordings, vibraphone and marimba. Each clip is rendered at one of 44.1 and 48 kHz, with its own A4 reference, off-grid displacement, fractional-hop lead, beat spacing and signed tuning amount. The parameter schedule spans A4 = 390–490 Hz and adjustments from 0.5 to 20 cents in magnitude. It is a crossed test of motion, interference and modes within clip. Do not infer an independent effect of pitch, spacing or instrument from differences between clips.

The 864 trials comprise six paths, three mixture weights and three microphone settings per clip. Each waveform is derived from the recording with a common resampling clock. The added copy is inverted and its clock moves slightly faster, meeting the original at 530 ms. Weights are 0, 0.94 and 1. With unit weight the signals cancel at that exact sample. The energy of a finite window may still be appreciable. The `ratio_center` column divides 24 ms mean-square power around the center by the smaller power measured 72 ms to either side.

- The stationary path adds no tuning movement. The stop path turns for 155 ms ending at 530 ms.
- The other paths complete their first turn 80 ms before the minimum. The second turn lasts 105 ms, reversing 80 ms before, at or 80 ms after the minimum, or continuing in the same direction at the minimum.
- [recorded_score.py](recorded_score.py) counts misses and offsets of at least 50 cents over 280–1,025 ms. For adjacent voiced frames near a minimum, it subtracts the scheduled motion from each observed increment. The midpoint of the pair must lie within 48 ms of the minimum.
- An arrival is the first of three consecutive observations at least halfway through the signed test leg, measured against the matching stationary replay at the same time and mixture weight. The search ends 255 ms after the leg. Both observations must be tracked within 50 cents of their guides. Latency is conditional on arrival. A reversal count covers voiced changes opposite the scheduled direction through 120 ms after the leg. Ring disagreement requires opposing steps over 0.25 cent in both the first ring and MONO.
- The solo comparison requires a mixed and a dry observation in the expected register. The tail window spans 100–300 ms after the leg. Endpoints depend on the finite recording and available observations.

## Late movement after an active correction

[late.py](late.py) reuses two measured prefixes for the button accordion and harp. The next turn starts at 895 ms, lasts 75 ms and adds 0, −2, +2, −5 or +5 cents. Each prefix matches through 820 ms. The second cancellation, when present, uses a 98% inverted copy with a clock-rate offset of 0.35% and a cosine-squared weight tapering to zero at ±52 ms. Its center falls 20 ms before, at, or 75 ms after movement onset. The dry setting omits this added notch, preserving the initial movement and any original dip. The two recordings each contribute five movements, four conditions and three settings. The unmodified dry streams must reproduce the reference study in all three builds.

[late_score.py](late_score.py) reports adjacent voiced step error within 48 ms of the added notch and from 48 to 165 ms afterward. For the dry reference the origin is the onset of the second turn. Reverse steps and missing readings cover the first 225 ms of the second turn including its tail. The 100–225 ms tail error subtracts the signed imposed movement from the difference against the matching no-second-turn replay. The dry discrepancy compares a notch with the same movement without that notch. Both paired denominators exclude self-comparisons and missing readings.

The clock perturbations approximate controlled interference. Natural source drift remains and the modified signals do not capture independent player behavior, room response or handset gain control. A paired discrepancy is a measure of sensitivity to the added change. It cannot establish the player's intended acoustic pitch.

## Stationary control

[stationary.py](stationary.py) isolates the Standard-mode two-component case at index 14 of the unchanged [expanded schedule](../../v0.1.1-dev6/scenes.py). The full interval begins 100 ms after onset. The trough subset uses endpoint distance within 48 ms of an analytic fundamental-envelope minimum, matching the legacy schedule. Some adjacent-step panels above use the midpoint clock instead. Distance outside the interval between components, large steps and absolute variation are all retained because the pitch inside a beating pair is ambiguous.
