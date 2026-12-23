# MONO stability at cancellation and during tuning

[Results](../../../validation/v0.1.1-dev12/safety/README.md) · [Earlier controls](../../v0.1.1-dev11/safety/README.md)

## Check packaged evidence

Use Python 3.12 with assertions enabled from the root of the development kit. Only the standard library is needed to check the published schedules, identities, measurements and aggregations.

~~~bash
python3 -B tests/v0.1.1-dev12/safety/verify.py "$PWD/validation/v0.1.1-dev12/safety"
~~~

## Replay native engines

The full protocol uses GCC 14.2, GNU binutils, Bash, GNU xargs, Python 3.12, NumPy 2.3.5, SciPy and libsndfile on x86-64 Linux. Provide absolute paths through APP6, APP9, APP10, APP11 and APP12 for the five Android projects. Set AUDIO to the expanded recording bank containing catalog.csv. Run in a fresh scratch directory.

~~~bash
export SCRATCH="$(mktemp -d)"
export JOBS=2
bash tests/v0.1.1-dev12/safety/replay.sh baseline
bash tests/v0.1.1-dev12/safety/replay.sh build panels score
~~~

A full run with no arguments executes those four stages in sequence. OUT defaults to the report directory in SCRATCH. PREV11 can point to a complete verified raw dev11 run including its dev10 reference. Without it the runner rebuilds the previous comparisons. NATIVE12 may point to an existing directory containing the dev12 core.a. Use the matching compiler and sources because small build differences can change the recorded digests.

[legacy.py](legacy.py) reads the dev10 and dev11 native outputs under the earlier run, validates both binary rosters and compares the ordered input and output digests with [the dev11 inventory](../../../validation/v0.1.1-dev11/safety/inventory.csv). The nested replay driver labels its right-hand slot dev10, which is private to each build directory. A new final replay must supply every panel marker and the exact dev12 library. The 22 historical panels include 20,564 ordered output comparisons, 738 short-turn frame tables with 23,616 rows and 36 slow-turn score checks. The short and slow controls only cover their recorded fields. Comparison indices are zero-based.

The baseline stage also re-scores the raw [recording and second-turn captures](../../v0.1.1-dev11/safety/README.md) against the published dev10 and dev11 observations. The final stage replays all 864 and 120 respective schedules with the dev12 build, preserving the earlier windows, mixture controls and arrival criteria. The isolated pair in [stationary.py](stationary.py) comes from the historical expanded schedule. It reports actual steps at six thresholds in [micro.py](micro.py). This is a detailed view of one earlier trial.

## Two and three simultaneous lines

[unisons.py](unisons.py) generates 96 base signals. Twelve off-grid centers from 23.74 to 3,268.4 Hz are crossed with two or three components and amplitude ratios 0.20, 0.55, 0.92 and 1.00 between the last and first line. The 44.1 and 48 kHz clocks, starting phases, arrival offsets, A4 references of 390 to 490 Hz, beat spacing and signed turn magnitudes from 0.25 to 20 cents vary across the schedule. Each waveform shares an exact prefix up to 650 ms across a stationary control, a 150 ms ramp applied to the first line and that same ramp applied to every line. Basic, Pro Strong and Standard give 864 streams. The three settings reuse each waveform.

At the reference time of 725 ms with a shift of −45, 0 or +45 ms, stationary fundamental phasors have equal angular spacing. The test stores normalized residual amplitude at that time and locates actual minima on each generated trajectory. Unequal levels can produce shallow minima. Upper harmonics can remain audible. Dip windows admit step endpoints within 48 ms of a minimum after 120 ms. The full window begins at 120 ms, the turn window runs from 650 to 900 ms and the late window begins at 1,100 ms.

Each valid reading is measured against the interval between the current component pitches. A step requires two adjacent tracked frames. Raw steps include commanded movement. The adjusted five-cent threshold removes the known common ramp when all voices move. For that schedule only, the paired error between 900 and 1,100 ms compares output with the stationary replay after subtracting the commanded offset. Both observations must be tracked, with moving error below 50 cents outside the interval and stationary output within 50 cents of the nominal center. Counts of unsupported and missing readings remain separate.

## Small turns on previously sensitive prefixes

[turns.py](turns.py) starts from the eight of 270 [historical neighboring signals](../../../validation/v0.1.1-dev11/controls/neighbors.csv) with late steps above 0.1 cent in dev11. These are targeted diagnostics selected using prior behavior. Each stationary replay must match its archived PCM and earlier output for each baseline build. Sixteen new turns per prefix change the first line or both lines over 75 ms by ±0.25, ±1, ±2 or ±5 cents. The onset is 40 ms before the stationary fundamental-envelope minimum nearest 1,656 ms. For each build the pre-turn output must equal the matching stationary prefix.

[turn_summary.py](turn_summary.py) pairs the positive and negative turns of each magnitude at identical times and divides their pitch difference by two. The paired displacement cancels drift shared by the two trajectories. For two moving lines the mean absolute error compares that displacement with the imposed ramp in the first 100 ms, from 100 to 240 ms and from 240 to 450 ms. This statistic can hide a common bias. For one moving line there is no unique correct displacement, so only observed response and sign are shown. The individual tables retain containment, missing observations and post-1,813 ms step counts. Opposite-sign counts include very small values. These cases informed development and should be interpreted alongside the broader controls.

All results concern portable MONO engine output. Neither synthetic interference nor replayed recordings cover room acoustics, handset processing, display timing or the player's intended pitch inside a beating pair.

## Additional analysis of changed fields

[expanded.py](expanded.py) aggregates the original component envelopes and movement-adjusted increments, preserving all four windows on changed streams. [precision.py](precision.py) reads the packed thirty-channel beat frames and compares each non-pitch field before exporting changed pitch rows. The follow-up checks on changed beat streams use raw steps with both endpoints inside the same interval. The whole interval is 610–1,510 ms, the dip interval is 862–958 ms and the tail is 1,010–1,510 ms. Every changed schedule here has a dip anchor at 910 ms. Only that subset is in the supplementary beat metrics. Threshold crossings count adjacent observations, including genuine pitch changes.

Reversal scores use the earlier [paired comparison](../../v0.1.1-dev2/reversals/compare.py) in three ways. The own guide pairs the output with the same build's control. The fixed guide uses the archived reference control. The spectral guide uses the independent measurement in the existing protocol. Changes to a control can affect scores even if the moving waveform produced identical output. The table flags named changed and control_changed are legacy fields measured against the dev1 reference. The supplemental summary compares scored fields with dev11, excluding those flags.

[sensitivity.py](sensitivity.py) checks the remaining 17 historical panels against dev11. It retains per-field counts and sums as arithmetic checks along with individual field differences. A metric count excludes empty and non-finite values. Sums of timing observations are for verification only. These records use the nested runner's original field names, including historical version names for the right-hand slot. The columns named dev11 and dev12 identify the actual builds. For the two trough schedules, it applies the original [trough scorer](../../v0.1.1-dev10/safety/trough_scores.py). The [partial boundary scorer](../../v0.1.1-dev10/safety/evaluate.py) retains guide-specific outcomes. Dry and control-guide rows use the same ordering as the corresponding inventory.
