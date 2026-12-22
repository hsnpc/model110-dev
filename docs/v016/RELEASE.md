# MODEL 110 · v0.0.16 engineering record

December 21, 2026 · Android versionCode 16 · versionName 0.0.16

[Release results](../../validation/v016/README.md) · [Gate review](../../validation/v016/gates/index.html) · [Reproduction](../../tests/release16/README.md)

## Scope and decision criteria

This revision focuses on automatic MONO detection. Preserve valid notes, the speed of tuning changes and stability at amplitude minima. Allow a measured musical line through some noise checks when the evidence supports it. Track sustained octave and harmonic substitutions separately from silence and one-frame errors. Give no recording source a special pass. Use separate reports for live performances, unmodified notes, derived signals and analytic controls. The same recording can generate hundreds of correlated trials.

The suite added tests for bass transposition, reference changes with identical audio, detuned short passages, a moving string beside a fixed string, motion through beat minima and dominant upper partials. The v0.0.15 comparisons use the archived streams plus fresh baseline replays. The extra 284 renders and the decay-offset investigation are follow-up diagnostics added after reviewing the main comparisons.

## Engine changes

- In mono/scoring.cpp, revisit the two previously tested weak-start checks at v015 lines 983 and 985. During acquisition after silence, a measured line between 135 and 880 Hz can qualify with harmonic evidence and independent period agreement within 36 cents. A lone overtone also requires a substantial fundamental. Above 880 Hz, check line strength, purity and any conflicting lower period below 1.8 kHz. The normal persistence and tracking stages still apply.
- At v015 line 1252, accept a fresh fundamental with just its octave in the 52 to 74.8 Hz low register when the measured spacing is within 24 cents, the two lines are coherent and the waveform repeats. Limit this to the first 18 live hops with no prior pitch, decaying upper note or mains lock. This change leaves the sub-A0 decision unchanged.
- In mono/octave_decision.cpp, fill a blank during the first 20 live hops when an isolated 220 to 1,150 Hz resonance survives a second observation and checks for a lower series or credible competitor. Existing voiced and recent treble decisions take precedence.
- In mono/treble.cpp, renew a weak high strike only when the relaxed path has sufficient signal, stays within 12 cents of its prior line and passes two disjoint waveform checks. The general comb-score floor stays intact.
- In mono/persistence.cpp, test repetition at the candidate period for strong 90 to 720 Hz lines that also repeat at a supply-related lag. Require little energy at the supply frequency. Near twice the supply frequency require both second and third harmonics. Rich rectified interference can still pass this test.
- In mono/bass.cpp, mono/legato.cpp and mono/overlap.cpp, share antecedent evidence across the main and decimated bass searches on pickup. A ringing first note at 2f followed by a dominant new note at 3f can imply a fictitious f. Check the new note's own third harmonic, the earlier level and evidence of an independent low series before excluding that root.

The Android metadata and English and Korean in-app version history have been updated. The POLY engine, strobe renderer, response controls, preset data and Android SDK targets are unchanged. The Android archive retains the local Windows SDK setting and the ignored release directory rule. Test sources, data and review tools live in the separate development archive.

## Why broader changes were rejected

Of 34 open checks, 32 permitted isolated bypass and two enforce frequency or target validity. Only the sparse bass check received a new exception. The [individual decisions](../../validation/v016/gates/review.csv) retain distinct categories for checks with demonstrated harm on removal, potential future changes and inconclusive evidence. The [pair comparisons](../../validation/v016/gates/interactions.csv) show that later conditions can hide earlier ones.

- Removing the upper-fundamental safeguard at 797 recovered 23 stable detections and lost 56. The specific pickup overlap change addresses a narrower source conflict.
- Removing 1252 entirely gained four and lost seven, adding twelve runs of off-guide readings. The sparse two-line exception improved C2 in the daily panel.
- Removing 1646 lost twelve acquisitions with no gains. Removing the final score floor at 1758 gained seventeen, lost eleven and added seventeen off-guide runs. A trial continuation exception changed longer piano histories and was excluded.
- A broader initial resonance recovery could interrupt established pitches and allow key-action artifacts. The [rejected build](../../validation/v016/host/rejected/README.md) documents these failures. A later weak-start variant favored two bowed upper lines, motivating the stronger root condition.
- A [fixed-bin tracker experiment](../../validation/v016/grid/README.md) changed frequency streams without adding stable hits. It also slowed three synthetic attacks. The baseline tracker remains in place.

## Follow-up priorities

Investigate how a small acquisition change affects decay confidence and the first bass clarinet tuning turn. Improve separation of a moving string from a stationary neighbor. Examine the two organ registrations and high-register reattacks with independent spectral evidence. Preserve the known difficult controls and repeat the acoustic and device checks before distribution.
