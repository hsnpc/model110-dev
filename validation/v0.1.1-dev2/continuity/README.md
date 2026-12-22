# Continuity, modulation and routing

[Stimuli](../../../tests/v0.1.1-dev2/continuity/probe.py) · [Per-condition comparison](summary.csv) · [Changes](changed.csv) · [Time reference comparison](modulation-summary.csv) · [Replay](../../../tests/v0.1.1-dev2/README.md)

There are 12 seeds, 17 scenarios or route variants per seed and three profiles. The test uses 44.1 or 48 kHz, six A4 choices from 390 to 490 Hz and offsets from the chosen semitone. Each signal lasts 1.82 seconds. The usual trajectory first moves by 20 cents, pauses and then reverses by 32 cents, with opposite polarities on alternate seed pairs. The turn ends at 1.12 seconds. The second event, if present, begins at 1.32 seconds. Rate, seed and frequency are coupled. Compare versions on identical keys.

## What stayed the same

The test compared 46,512 callbacks across 612 trials. Only the MONO frequency and corresponding cents changed, on 305 callbacks in 62 trials. The other 37 fields were compared as 64-bit values. They include detection, target, framing, level, clarity, matched string and all seven measurements for each of four harmonics.

- The steady carrier, stationary beat, phase reset, brief noise attack, 4.2–7 Hz vibrato, locked target, preset and pickup scenarios were identical to dev1.
- The repeated strike, octave jump, whole-step change and silence following an adjustment produced no changed callbacks after the second event. All measured reacquisition times were identical. Three erroneous and 39 missing readings still occur on the octave probes in the 120–450 ms interval after the jump. Missing outputs during deliberate silence are expected.
- Changing the input block lengths gave exactly the same data as 256-sample input on both builds. After pushing part of the signal and resetting, 32 of 36 trials matched a newly created instance exactly. Four trials each differed by one early onset callback. The [dev1](reset-dev1.csv) and [dev2](reset-dev2.csv) positions and original values at those positions match byte for byte. This pre-existing reset behavior remains open.

## Where modulation can cost stability

The 1.9–3.1 Hz sinusoidal sweep of ±17 cents is intentionally close to a pair of genuine turns. In 36 trials there are 1,980 voiced callback measurements from 0.50 to 1.80 s. The two time references use the same outputs. Absolute error is in cents. Jumps count adjacent voiced output changes greater than five cents.

| Reference | Mean absolute error | Readings over 5 cents | Closer / farther |
|---|---:|---:|---:|
| Current input position | 13.6174 → 13.4708 | 1,647 → 1,658 | 82 / 99 |
| 1.5 hops earlier, about 36 ms | 11.5509 → 10.5185 | 1,432 → 1,298 | 168 / 13 |

The number of jumps increased from 246 to 289. The measured frequency can be closer to the earlier carrier yet arrive late on the descending side of a crest. Report both references. The earlier reference approximates the window center. It cannot be used to subtract latency from the live result. The faster vibrato produced 53 jumps in either build.

Three moving two-string trials changed before the intended minimum. Error relative to the nominal center improved on all 12 changed observations in the evaluation window. Five-cent steps in that window went from 61 to 65. The nominal center need not be the frequency heard by a listener. The [stationary test](../beats/README.md) uses the physical string span to distinguish a legitimate component from an excursion. A published frequency step is distinct from a change in the independent phase tracks.

## Interrupting an active correction

The later stress pass selects all eight first corrections on the clean and beating reversals above, including repeated modes. For each, it changes the audio 1.5, 12 or 21 ms after that callback. The six interruptions are muting, a new onset at the same pitch, a whole step in either direction and an octave in either direction. Each measurement is conditional on prior action. This deliberately selected set tests continuity rather than prevalence.

[Source](../../../tests/v0.1.1-dev2/continuity/interrupt.py) · [Paired results](interrupt.csv) · [Input identities](interrupt-input.csv)

All 144 trials had a changed callback just before the new event. The first three consecutive matching callbacks within ±50 cents, or unvoiced callbacks after mute, had exactly the same completion time on both builds, including three absent octave-up arrivals. The previous frequency could still affect early callbacks. All differences ended by 35.7 ms for a different note, 22.4 ms for muting and 83.3 ms for the repeated pitch. Callback timestamps start at the first input sample of the event.

In the 120–450 ms window there were 41 misses after octave-up interruptions in both builds. Every other event type had zero misses in that window. The comparison counts wrong and absent readings as misses, with silence scored separately. The number of voiced readings outside five cents also matched for every keyed input. All non-pitch fields were identical. The input phases and new attacks are synthetic. A real strike can overlap the previous decay.
