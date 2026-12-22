# Instrument Tuner 110 · 0.1.1-dev2

[Measured results](../../validation/v0.1.1-dev2/README.md) · [Trace explorer](../../validation/v0.1.1-dev2/index.html) · [Replay](../../tests/v0.1.1-dev2/README.md) · [Previous baseline](../v0.1.1-dev1/BASELINE.md)

## Scope

The development build keeps code 19. The name and About badge advance to 0.1.1-dev2. Both language versions retain the single 0.1.0 closed-test announcement. This source snapshot is for local testing on the development branch. There is no store upload. No response preference, mode menu, POLY change or new Android telemetry is included.

The goal is to repair a specific MONO lag. After the pitch of a sustained note changes direction, the spectral winner can be near its new value while the published pitch still follows the previous leg. The first priority is to keep the existing note, beat and harmonic protections. A successful handoff needs continued evidence after the first improved reading.

## Why retain the original tracker?

Dev1 used the same portable core as closed-test 0.1.0 and 0.0.18. The [dev1 diagnosis](../../validation/v0.1.1-dev1/README.md) found close candidates behind large output errors. Repeated attacks can keep the nine-hop re-pluck limit active, but clipping and the velocity accumulated on the preceding leg are coupled. The limiter alone does not explain every lost hold.

We tested each broad change in isolation on a copy of the dev1 core. The [pilot table](../../validation/v0.1.1-dev2/pilots/limits.csv) pairs the 738 short movements with 660 stationary groups of two or three strings. More is better in the first two columns. Fewer is better in the last two.

| Experiment | Strict arrivals | Strict holds | End readings outside ±5 cents | Sustained false excursions in stationary groups |
|---|---:|---:|---:|---:|
| dev1 | 394 | 82 | 1,787 | 37 |
| Disable the repeated clamp | 420 | 96 | 1,492 | 55 |
| Allow a new timer only after expiry | 402 | 82 | 1,763 | 41 |
| Skip the previous phase landing block | 384 | 86 | 1,829 | 38 |
| First broad handoff candidate P7 | 400 | 92 | 1,708 | 37 |
| Final dev2 | 400 | 91 | 1,712 | 37 |

The broad changes cost beat protection. P7 kept it but introduced repeated reversions after an early improvement on new recordings. The final choice gives up one P7 strict hold to protect against a short false plateau. All comparisons retain the original thresholds, silence and unsuccessful trials.

## Signal path

1. In the existing MONO selection path, retain the current continuous winner in hop-local evidence. A new measurement requires candidate clarity of at least 0.82 and prominence of at least 0.55. Acquisition, HMM scoring, target selection, filter history and the original motion follower keep their existing inputs.
2. Complete normal publication, partial recovery and decay processing. Only a tracked pitch on the same automatic chromatic microphone target can enter the new path. It must still match the main output or the established motion output. A fresh correction starts on the main output. A note change, missing output, target change, reset or intervening gap breaks continuity.
3. Verify a plateau using phase slopes over overlapping Hann windows on the most recent samples. The guide must cover at least three cycles per hop and lie below 0.39 of the decimated sample rate. The upper partial checks stop at 0.41 of that rate. Inspect at most 16 existing hops of audio. Each earlier estimate recenters the next oscillator. A single fixed guide can lose fast movements in the treble.
4. Require multiple directional increments and at least 10 cents of coherent travel, a correction of 4 to 36 cents, a stable root and a power history without a pronounced minimum. Compare the same partial orders at the ends of the leg. An isolated root has stricter displacement and energy requirements. Rapid growth or uneven level on an isolated line can indicate a vibrato crest. Neither an amplitude dip nor an isolated phase step establishes displacement.
5. On subsequent callbacks, measure the previous confirmed line in **fresh** PCM. A noisy or displaced winner may bridge at most two successive hops, only with live phase support and bounded distance. Blend 65% of the local displacement and cap a continuing update at four cents. A larger local slope requires strong support near the previous line and stable live amplitude. Yield when the main estimate catches up, the sign ceases to agree or proof of continuity ends. This handoff can follow the existing multi-partial output if that follower is still behind the confirmed line.
6. No first correction is allowed on a hard onset. Attack blanks, semitone overlap, explicit treble re-strikes and active post-minimum recovery block the refinement. During continuation, a high spectral flux flag alone can occur on a steady reed. It needs a close, confident winner, stable power and root amplitude, low phase spread and at least two corroborating upper orders. The original onset timer remains active.
7. Change only the final MONO frequency and its cents value within the current chromatic range. A new correction must be within ±50 cents of the existing target. Ongoing updates respect the existing ±56-cent chromatic margin so a crossing near 50 cents does not abruptly return to an older estimate. There is no added input queue, audio-thread allocation or additional FFT. The existing Kalman state, re-pluck protection, gate thresholds, stored note, confidence, partial tracks and independent strobe phases are untouched. No historical estimate is written back to the detector.

The implementation is in the five existing files under `app/src/main/cpp/mono/` listed in the [source check](../../validation/v0.1.1-dev2/build/app.log). The added observation belongs to MONO, resets with the note loop, and only survives while callback positions and target identity are continuous. No device trace field or public ABI was added.

## Decision trail and limits

- A first re-centered implementation improved diagnostic ±5-cent holds from 53 to 82 out of 108. It also introduced 23 interrupted landings. Rechecking the new line after each improvement removed these failures on the three diagnostic recordings.
- The broader P7 panel still found six new interruptions from one vibrato flute source and eight in the matched direct transfer set. A prototype linked against an earlier publication object was discarded. The final host archive was rebuilt from all 29 translation units and compared byte for byte against the accepted trial archive.
- The discovery and reserved halves of the 96-recording panel were fixed before playback. After reviewing aggregate scores, some reserved faults were inspected for diagnosis. The new 24-source confirmation roster was frozen before P10 playback. The same sources were also replayed on the final revision. They are independent of the initial selection and have been seen once before final confirmation. Keep their results separate. See the [pilot comparisons](../../validation/v0.1.1-dev2/reversals/pilots.csv).
- Off-grid playback after P10 revealed large one-hop reversions at both A4 limits. On the soprano recorder, one fresh estimate moved beyond ±50 cents while the normal target remained valid. On the bass recorder, the source was still bending and outran a narrow local-window limit. A separate synthetic reversal entered too early on its previous leg. The [amendment](../../validation/v0.1.1-dev2/pilots/README.md) narrowed first use on weakly supported small corrections and let strong continuing lines follow modest drift with a bounded output step.
- There is no rule for a particular instrument, note, equal-temperament center, microphone model or A4 choice. Fine sub-cent travel, the lowest registers and ambiguous multi-string motion continue to rely heavily on the original path. The improvement is most evident on sustained, clearly supported turns. It cannot reconstruct a missing fundamental or restore an already lost lock.
- The filter can report an earlier correct pitch then leave the strict band. A closer measurement at the analysis window center can be late at callback time. Both effects matter to a musician. Report temporary departures as well as sustained holds, callback-time errors and the separate partial-phase checks. The independent spectral reference can itself be biased by inharmonicity, modulation and source decay.
- A future experiment should examine the time spent outside tolerance after first arrival, short residual motion on long tones, vibrato crest timing and recovery during unequal-string beating. Keep acquisition and octave inference as separate changes. A field recording supplies no exact peg trajectory. Confirm responsiveness, display behavior and resource usage on hardware before promoting a build.

## Packaging

The app archive contains the Android Studio project with the original local SDK setting and ignore rules. All validation code, dry controls, native observations and written results live in the separate Dev archive. No recordings, decoded audio or compiled host drivers are bundled. The earlier inventory files preserve both directory indexes as they appeared in dev1.
