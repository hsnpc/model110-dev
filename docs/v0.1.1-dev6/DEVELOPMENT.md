# Instrument Tuner 110 · MONO development record

[Scope](PLAN.md) · [Measurements](../../validation/v0.1.1-dev6/README.md) · [Reproduction](../../tests/v0.1.1-dev6/README.md)

## What changed

The Android edits are confined to the development label and three files under `app/src/main/cpp/mono`. The engine publishes a refined frequency for an established, tracked MONO pitch in automatic chromatic microphone mode. Note selection, the target, detection state, Kalman history, the four independent harmonic tracks, input thresholds and POLY processing keep their existing paths. The code has no instrument names, MIDI keys, reference-pitch shortcuts or test IDs.

**A split between lower and upper partials.** Dev5 could react to a disparity between a robust local fundamental and the upper group at a crest of a beating waveform. Dev6 measures 2f and 3f on the current or preceding window. Both must have measurable energy and agree with the fundamental. The strength of the weaker line controls how much of the old correction is used. Disabling this check restored all 20 dev5 differences on the beat panel.

**Reacquisition.** The first few stable callbacks after an interruption can show a frequency several cents behind the sounding line. Check five phase tracks and two overlapping sets of time-domain estimates. The adjustment is limited to four cents. Each following callback must provide new evidence at the same target. A more tolerant fit can accept one noisier slope once the full group has been verified. When that fit fails, a majority of the upper partials plus the root can support a smaller adjustment. The reduced estimate uses 60% of the smaller current root offset and phase residual. No previous pitch is held as a measurement. Broken continuity, an attack, a target change or conflict with the new signal stops the run.

**Small turns and reversals.** When the pluck guard is active, a small correction needs agreement between 1f and 2f on two successive windows, a separate strong third order lagging the pair and a compatible direction of filter motion. The output correction is limited to 0.95 cent. A separate reversal test checks a strong pair of upper orders against the spectrum when the first phase track is weak. Its contribution is limited to 0.9 cent.

**A dominant fundamental.** When two much quieter overtones and the fundamental agree with a substantial measured lag, the first step is bounded to three cents. When the amplitude ratio of 2f to 3f changes by more than a factor of two between overlapping measurements, this correction cannot start. Other measurements and note acquisition are still available. A subsequent partial correction requires a fresh fit, compatible phase and amplitude, and an unchanged target. Only the limit on the next step depends on the previously published frequency. This is the main source of the remaining recorder returns.

The two new continuity records reset on track clear. The measurement code is part of the existing compiled MONO translation unit. There are no new worker threads, buffers of saved audio, dynamic allocations on this path, response presets or changes to Android permissions.

## Why several variants were discarded

[Iteration measurements](../../validation/v0.1.1-dev6/real/iterations.csv) identify the eight builds evaluated on the original recorded turns. These are engineering trials on reused material.

- Trial 1 avoided one departure. Trial 2 avoided three and introduced four. Earlier admission alone did not meet the acceptance criterion.
- Trial 3 avoided two. Trial 4 avoided five, yet 15 muted-trumpet streams showed a pronounced return just beyond the 600 ms measurement window.
- Trial 5 postponed that return by one callback. More of the original waveform showed why the earlier result was incomplete.
- Trial 6 stayed aligned through the final recorded callback. Extending the waveform with a fitted harmonic signal exposed a return at the join. A soprano saxophone also lost the current estimate partway through a real turn.
- Trial 7 adds the smaller, freshly measured majority estimate. All 75 modeled joins are below one cent. The observed +3.37 cent return during the paused saxophone movement fell to approximately +0.26 cent. These checks were used in development and have limited independence.

- Trial 8 handles the end of vibrato on two near-unison strings. In trial 7, two stress labels had zero imposed motion and identical input bytes. One partial lost strength as the next gained strength. A short phase fit on each line accepted a lagging carrier. The two lines changed by factors of approximately 0.69 and 1.57. Their ratio differed by a factor of 2.27. Trial 8 checks this ratio on entry. This removed the seven affected readings on the shared input while preserving the recorder and harmonica corrections. The [cancellation test](../../tests/v0.1.1-dev6/curves/cancellation.py) compares the builds with and without this check. The ratio limit is an engineering choice and needs further checks on other instruments.

The temporary source changes used for [isolated rule checks](../../validation/v0.1.1-dev6/real/branches.csv) are applied to disposable host builds. The shipped source contains only the final rules. These checks cover changed streams and establish which rule affected each. They do not estimate generalization to unseen performances.

## Remaining work

Inspect the alto recorder and high bowed-string recordings with longer natural tails. Six small post-correction reversals remain on the recorder. A large raw step can be directed toward a moving musical reference, so the step count, pitch error, target stability and final state should be read together. Keep the two reference methods and the opposite-direction panel in future comparisons. A wider correction would need independent evidence that the note is still moving, especially on vibrato and inharmonic strings.
