# C0 and C8 when the A4 reference changes

**Host experiment before v0.0.7 · 19 December 2026**

## Recommendation

Prototype a wider internal MONO range with explicit chromatic bounds on the two ends. Keep the physical measurement separate from the displayed target. Disabling entire keys would discard useful lower notes and valid C8 readings. A plain change to global constants lets the engine publish targets below C0. The guarded version is the better starting point for device testing.

At A4 = 390 Hz, C0 is 14.4935 Hz and C#0 is 15.3553 Hz. A 440 Hz reference still puts C0 just below 16 Hz once the key is about 38 cents flat. At the other end, C8 at A4 = 490 Hz is 4,661.6919 Hz. The 4,800 Hz ceiling reaches only +50.62 cents above that key. At the current automatic +56-cent limit the desired input is about 4,814.95 Hz. C8 itself is a valid target throughout the reference range.

Three isolated copies ran the same signals. The first used v0.0.6 unchanged. The second widened the native search envelope and sample-rate cap. The third added a reference-dependent lower search floor, a C0 target floor and a proposed C0 −56-cent output limit before and after smoothing. The original Android source is unchanged. The [method and commands](METHOD.md) describe each change and how to reproduce it.

## Synthetic results

Counts are trials across modes, rates and stimuli. Each build ran 1,432 trials. The first table shows acquisition within the first 500 ms. This requires three consecutive frames within 50 cents of the physical input. The target check appears separately below. Cases are deliberately concentrated near the two limits.

| Input | Trials | Stock | Wide | Guarded |
|---|---:|---:|---:|---:|
| C0/C#0 below 16 Hz, harmonic | 104 | 12 | 104 | 104 |
| C0/C#0 below 16 Hz, sine | 52 | 0 | 0 | 0 |
| C0/C#0 at or above 16 Hz, harmonic | 136 | 136 | 136 | 136 |
| C0 at −30 cents, harmonic | 40 | 16 | 40 | 40 |
| C0 at −48 cents, harmonic | 40 | 10 | 40 | 40 |
| C0 at −52 and −55 cents, harmonic | 48 | 20 | 48 | 46 |
| C8 through 4,800 Hz | 184 | 184 | 184 | 184 |
| C8 above 4,800 Hz at A4 = 490 Hz | 16 | 0 | 16 | 16 |
| Locked low and high targets | 136 | 88 | 136 | 136 |
| D0 to B7 control sweep | 376 | 371 | 371 | 371 |

The lower harmonic set below 16 Hz includes complete spectra and spectra with the first two partials absent. In stock, some near-boundary estimates can sit just above 16 Hz and still fall within the pitch criterion. Over the full 1.2 seconds stock passed 18/104. The success on harmonic signals does not extend to a pure low sine under the tested MIC profile. Capture by a phone microphone is untested.

## Why the lower output check matters

| Diagnostic | Trials | Stock | Wide | Guarded |
|---|---:|---:|---:|---:|
| C0 at −48 cents, any target mismatch | 40 | 4 | 6 | 0 |
| C0 at −52 and −55 cents, any target mismatch | 48 | 14 | 46 | 0 |
| C0 at −65 and −100 cents, any pitch published | 48 | 16 | 48 | 0 |
| C8 at +60 cents, any pitch published | 40 | 0 | 0 | 0 |
| Native configuration rejected for a locked target | 136 | 32 | 0 | 0 |
| Ambient trials with a tracked pitch | 64 | 0 | 0 | 0 |
| Two-line tests with a common-divisor pitch | 80 | 0 | 0 | 0 |

For C0 −52/−55 cents, the desired target is C0 under the proposed symmetric edge policy. The wide version sometimes tracked the physical pitch correctly while assigning a lower note. The guarded version acquired C0 in all 48 within 1.2 seconds. Two 44.1 kHz missing-fundamental trials at A4 = 390 Hz and −55 cents first hit at 536 and 750 ms. The separate −65/−100-cent probes measure enforcement of the proposed range policy. A valid periodic input below the declared range is not acoustic noise.

## Controls

The D0–B7 sweep retained the same 371 successful trials out of 376 in each build, with the same first-hit times. The five missed synthetic notes are D#4 in all four rate/mode combinations and F#4 in 48 kHz Strong. The wider search reduced the longest streak on the G0 harmonic control at 48 kHz in both modes from 41 to 37 frames. The guarded build restored 41 frames in both cases. Check continuity independently of acquisition before release. The 64 noise and hum controls and 80 ambiguous two-line tests represent a limited stress set.

The recording spot-check used 65 screened clips from the original v0.0.6 suite, including 15 from A0 to B0 and at least one clip from each instrument/articulation label. Every build acquired 54/65 in Standard and 53/65 in Strong. All eight metrics selected for this check, including first-hit time, matched the original in all 130 paired conditions for each variant. This selected set includes known failures. The rate is not a population estimate. These recordings do not test C0, C#0 or the physical effect of a low-frequency pickup.

The six balanced-order [CPU 0 blocks](results/timing-pinned.csv) averaged 1,241 ms per ten-trial set in stock, 1,290 ms in wide (+4.0%) and 1,279 ms in guarded (+3.1%). Unpinned blocks were highly variable, with stock alone varying from 556 to 1,903 ms. These figures are a rough host cost check. They cannot establish real-time performance or heat on a phone. As a structural check, the 12 kHz periodicity search can visit up to 818 lags at the stock floor versus 969 in wide. In guarded, the corresponding values are 948 at a 390 Hz reference and 840 at 440 Hz before accounting for the window-length cap.

## Implementation risks

- Preserve measured hertz and true cents at the bounds. Keep the decision about an unsupported key distinct from a momentary lack of evidence for a valid note.
- The 48 kHz input decimates to 12 kHz. Raising the global maximum alone leaves the internal 0.40 × rate ceiling in place. Recheck alias rejection, phase response, 2f–4f support and configuration changes before releasing any revised rate cap.
- Locked targets below 16 Hz currently fail native validation. Check the preset, UI and JNI paths even if the automatic mode is fixed. Both the Java guide tone setter in MainActivity.java and the native oscillator in tone_synth.hpp have separate 16–4,800 Hz bounds.
- The ablation shares constants with POLY and has not validated POLY. Test real low-register input from a pickup or line, deliberate multi-note overlaps, quiet phone recordings, and sustained motion near both boundaries before a release decision.

The [summary](results/summary.csv), [per-trial data](results/trials.csv), [recording comparison](results/real.csv), [timing blocks](results/timing.csv) and [build record](results/run.json) accompany the probes.
