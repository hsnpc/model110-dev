# MONO settling after conflicting partial estimates

0.1.1-dev16 · 24 December 2026 · versionCode 19

[Original plan](PLAN.md) · [Measurements](../../validation/v0.1.1-dev16/README.md) · [Replay](../../tests/v0.1.1-dev16/README.md) · [Patch against develop](model110-dev16.patch)

## Starting point

The published app branch was at c68e244 (0.1.0). Development resumed from hsnpc/model110 develop edb2977 (dev15), with 0adb106 (dev14) and 49d7e38 (dev13). The test and report baseline was hsnpc/model110-devkit main 9e1632f. The earlier unfinished dev16 source was unavailable. The reconstructed panel uses the existing dev15 driver, the historical scoring functions and the same expanded audio. Counts from the interrupted run are cross-checks. Only data reproduced here enter the result files.

Input definitions and comparator versions were fixed before experiments. The historical replay was checked before editing. The two large panels ran in parallel with observer, implementation and verification work. A separate roster of 48 source files was frozen before tuning. All decisions used causal signal properties. File IDs, mode labels, nominal note, commanded displacement, movement type, guide and scoring clock never enter the correction logic.

## Evidence and selection

The read-only instrumentation reproduced 2,880 production streams byte for byte, including callback times, selection and harmonic channels. The stage extract records the first departure triple and all changed samples. An unavailable raw or phase estimate remains missing. The limiter effect is the numeric difference between raw and clipped cents, independent of the re-pluck timer. The two local phase fits use the same partial over three Hann windows with a midpoint roughly three and four and a half analysis hops before publication. They overlap and cannot be counted as independent samples. The later fit must support the earlier one.

A broad fundamental blend was rejected during screening. Natural motion, vibrato and interference produced misleadingly steady fits. A separate low-register attempt to counter a rapidly moving filter with the spectral lag removed some severe runs but introduced departures. Very weak low lines did not resolve the competing upper group. That experiment is excluded. A looser initial distance for the stronger root path also created a new severe excursion. All screening numbers are exploratory. The retained code was then replayed from the first audio sample with the normal, uninstrumented core. See [stage rows](../../validation/v0.1.1-dev16/stages.csv.gz).

## Displayed fundamental at a crossing

On some plucked and struck notes a resolved first partial and a weaker second partial remain separated. The ordinary carrier can cross the stronger line and continue toward the other group. In mono_engine.cpp the display check runs only for a supported continuing automatic chromatic microphone pitch still on the original carrier. Existing post-dip, motion, plateau, independent partial or fallback changes take priority. The check cannot create a tracked frame or change its target.

In settling.cpp the root must have adequate cycles, level, low spread, and phase-lock confidence. Both spans must show the split. The long root must corroborate the spectral winner and fundamental phase lock, and the weaker second order must lie on the opposite side of the displayed carrier. The first observation is restricted to a gap below two cents, against the direction of filter travel. It spends half the current residual. A consecutive confirmation on the same target, with the same residual direction, can use the new spectral measurement. No frequency is copied from a previous frame. A gap, reset, target change or loss of evidence prevents extension. The existing chromatic margin and range checks apply.

## Fine movement and a fading second partial

The established dev15 path in strobe.cpp validates the root, third and fourth orders under an attack clamp. A drop of the second order can expose a smaller residual first. The new early blend accepts a 0.5 to 0.85 cent measured gap only at the beginning of the separation, with limited second-order displacement and slope spread. It uses 65% of that gap. Larger residuals keep the original 90% blend and the original fallback acceptance limit.

The first prototype renewed this correction for five callbacks using current short and long slopes of the first and third orders. That prototype cleared two additional unresolved trials. On a +19-cent electric guitar with a stationary amplitude dip it added six sustained misses relative to the fixed control. On the Pro Strong example the previous 1.44-cent return step moved to expiry, where it became a 1.95-cent step. This position followed the initial fallback by six hops. The final revision removes that extension and its state. The narrower early blend still handles the initial separation. The wider prototype is retained as a rejected experiment in the review notes. It is not a recommended binary.

The optical phase bank, shared Kalman state, voiced history, input scheduling, acquisition rules and POLY code are untouched. UI changes are limited to development labels. The existing release history and Basic and Pro behavior remain in place. The AppOnly package preserves the ignored local Windows SDK path from dev15 and the CRLF batch wrapper.
