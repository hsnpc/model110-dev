# MONO reversal and settling study

23 December 2026 · 0.1.1-dev3 · version code 19

[Plan and frozen source roster](PLAN.md) · [Results](../../validation/v0.1.1-dev3/README.md) · [Reproduction](../../tests/v0.1.1-dev3/README.md)

## Scope

Only app/src/main/cpp/mono/strobe.cpp changed in the engine. The development badge and Gradle version name advance to 0.1.1-dev3. The closed-test history still has one entry. No change to POLY, presets, public options, target selection, note admission, noise sensitivity, Kalman dynamics, native partial trackers, SDK settings or device trace logging.

The new decisions operate on the final automatic chromatic microphone reading of an established track. All observations use the acquired PCM history available at the callback. They do not write the underlying tracker, detection, target or partial state. The existing eligibility, attack blank, semitone overlap, treble re-strike and post-dip protections remain. No note number, reference-grid remainder, instrument identity or assumed concert pitch enters the estimator.

## Experiments

The original slope fit averages two overlapping estimates at an observation age of roughly 1.5 hops. Adjacent values can agree around a vibrato extremum. A constant cap on duration loses useful late observations on true turns. See the [cutoff reconstruction](../../validation/v0.1.1-dev3/observer/cutoffs.csv).

An initial trailing measurement restricted to continuation lowered last-position error but increased the number of step errors over five cents from 764 to 794. The entry-only variant had 781 and the combination 792. Those variants were rejected. [Pilot table](../../validation/v0.1.1-dev3/pilots/slow.csv) includes intermediate host results. The retained build repeats the comparisons on the same development panels. The fixed-blend pilot was superseded before its full field replay finished. The slow panel is development evidence. Repeated comparisons against these 12 seeds can overstate generalization.

## Repeating carrier

The short-lived estimator can supersede a stale motion output or plateau if it independently verifies a slow cycle. It requires at least five cycles of the carrier per analysis hop and room for the second harmonic. This raises the lower limit of the new cycle check to about 210 Hz. The older correction remains available from about 126 Hz. The new check also needs 44 hops of input history, around 1.05 s, and an established note. It inspects at most 40 preceding hops with a re-centered phase oscillator and exits early on a nearly flat recent history. No extra capture buffer or waiting period is added to initial detection.

Three alternating extrema must include two similar legs with a complete period of 15–26 hops, roughly 1.6–2.8 Hz. The first span must be between 14 and 48 cents. The currently observed frequency, signed changes between phase slopes and a shorter trailing measurement must agree with the second harmonic. This partial must also confirm the previous extrema. A verified cycle publishes a weighted position in log pitch, at least 60% recent carrier and up to 40% measured center. A short-window slope check and the two latest full-hop displacements raise the recent weight to 100% when the line settles, even if an old cycle is still in the window. It clears the superseded output correction, preventing an immediate stale re-entry on that callback. It does not try to predict future phase.

The regular oscillator panel improves. Uneven modulation exposes a discontinuity when the cycle ceases to qualify and the underlying tracker still lags. The [transition table](../../validation/v0.1.1-dev3/curves/transitions-summary.csv) measures it. A future experiment should test a bounded transfer of confidence at both ends on new material. A confirmed note change or beat minimum still requires immediate protection.

## End of a cycle

A late stress test found an adoption blocker. Slow vibrato stopped at a crest followed by a small tuning adjustment. The fixed blend held within one cent on only 285/324 conditions, versus 312/324 in dev2. The original troughs and attack tests missed this failure. On a five-cent outward adjustment the most recent carrier had already settled, while blending the old center could leave the reading more than eight cents short. The [pilot](../../validation/v0.1.1-dev3/pilots/fixed-mix.csv) is retained. Columns called dev3 in that folder identify a development candidate. Outside that folder dev3 always refers to the retained source.

I tried fully trusting the recent carrier, then using only the most recent slope to decide. Following it throughout a full cycle increased the original slow panel's raw jumps to 450. A single slow slope can describe a normal reversal. The final rule checks both overlapping phase fits and recent travel before dropping the center component. It requires no new state. The input and target admission rules are unchanged. At a normalized travel of two or higher the original 60/40 blend remains. At one or below the live line receives full weight. The transition is linear.

The 324 cases now belong to development. I rechecked the 43-recording roster and 61 free reeds on the same material after this change. The separate randomized post-cycle generator uses new waveforms selected after the final source freeze, with no tuning of the code on those observations.

## Settling during decay

Continuation normally moves 65% of the measured local displacement, subject to the existing cap. A slowly fading root can disagree with stable upper orders. For a supported, non-attack continuation of at most four cents, dev3 reduces this contribution to 10% only when both second and third orders are sufficiently strong, phase-stable, separated from the root estimate in the opposite direction, and show no comparable relative movement. It compares each order against its own previous value, allowing static inharmonicity. A weak bridge retains the existing policy. The default response remains available on a genuine common shift.

The direct long comparison improves one Iowa piano excerpt in two Strong profiles. The dev2 observer found that 119 of the 121 three-frame departures occurred on trials without this output correction. The result is not broad evidence for faster settling. Instrument-specific tuning changes, weaker partial criteria and global smoothing were left out.

## Next experiments

Measure transition confidence separately from continuity of the underlying tracker. Keep the uneven-cycle regressions, free-reed opposing steps, violin center sensitivity and the recorder recoil as explicit controls. Investigate the unchanged supported gaps and high-partial runs in a separate detection experiment with genuine octave transitions. Device-side audio timing, strobe perception and package installation remain independent checks.
