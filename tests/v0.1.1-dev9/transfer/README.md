# Transfer replay for 0.1.1-dev9

Run from the Dev root on the Linux host toolchain used by the main validation kit. Dependencies include Bash, Python 3.10 or newer, NumPy, SciPy, SoundFile, g++ and the expanded separate audio bank. APP8 and APP9 contain app/src/main/cpp. CORE6 is used with compatible public headers only for the historical alignment comparison. PRIMARY contains the dev8 long/inputs.csv produced by tests/release18/motion/panel.py. Published baseline output checks are specific to the supplied build and replay settings.

~~~bash
export APP8=/path/to/dev8/InstrumentTuner110_Android
export APP9=/path/to/dev9/InstrumentTuner110_Android
export CORE6=/path/to/dev6/native/core.a
export CORE8=/path/to/dev8/native/core.a
export CORE9=/path/to/dev9/native/core.a
export PRIMARY=/path/to/dev8/panel
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export WORK=/path/to/empty/transfer-scratch
export OUT=/path/to/empty/transfer-results
export JOBS=2
R=tests/v0.1.1-dev9/transfer/replay.sh
bash "$R" baseline-crests directions-base base
bash "$R" crests directions candidate score levels verify
~~~

Running the driver without arguments performs all stages. Use fresh WORK and OUT directories for a new experiment. Generated PCM, scratch executables, caches and temporary observers belong in WORK only. The historical timing probe reuses packets keyed by core and driver digests, sample rate, reference, profiles and PCM. The optional freeze.py audit reads the **previous dev8 experiment's** scratch queue and compares 10,584 baseline output digests with archived records. It requires that old queue only to regenerate dev8-inventory.csv. A full cold replay uses the steps above and verifies against the prior validation records directly.

## New signed movements

directions.py excludes 544 upstream hashes from nine named comparison manifests. It balances six remaining files per family, excludes human review flags and offsets of 25 cents or more, and requires at least 1,198 ms of usable audio. It ranks unselected files by appearance in three additional older panels, instrument kind, pitch band, source and a deterministic tie-breaker. All 48 upstream files differ. The older flag identifies 12 recordings previously used on those older panels. The wider bank has already been tested, so this is a transfer check on new trajectories. Inspect plan.csv for the exact selections and clip hashes.

Each rendering includes a 390 ms lead-in, variable callback offset, a 44.1 or 48 kHz sample rate fixed per source, a −42 dB input scale and the MIC profile. Each source has a matched dry control for each of Standard, Pro Strong and Basic. The source read clock integrates the time-varying pitch ratio. A linear ramp starts at 160 ms, ends at 350 ms and holds its signed displacement A until the return begins. A second ramp over 220 ms moves to −0.6 A, covering 1.6 times the first distance. Both initial directions are run on each file.

| Panel | A magnitude in cents | Pause in ms | A4 in Hz | End in ms | Moving / dry streams |
|---|---|---|---|---|---|
| directions | 5, 10, 20, 40 | 0, 100, 230 | 390–490 | 1020 | 864 / 144 |
| long-pause | 0.5, 1, 3, 10, 20, 40 | 100, 500 | 390 | 1240 | 576 / 144 |

The extended panel uses a slower playback rate to fit the longer trajectory on the same source clips. Both panels also apply fractional offsets to the pitch grid. The 100 ms rows provide a control within each panel. Source, rate, size and alignment are linked. Compare directions and pauses within a panel, keeping the shorter post-stop observation window at larger pauses in mind.

direction_score.py uses the time-mapped dev8 dry pitch as the frozen guide. The partial rows use an offline harmonic estimate on the source clock as a second guide. Both can be inaccurate. A scheduled callback in the scoring interval from 160 ms up to the panel end is valid if the guide is within 50 cents of nominal and the reported pitch is within 50 cents of nominal plus imposed motion. Missing and coarse readings are also counted outside the valid subset. above5 and MAE use valid readings.

- The first midpoint requires half the initial signed displacement before the second leg ends. late_first is the subset first reached at or after reversal onset. end_first_leg_missed includes these late crossings and failures to cross.
- The return midpoint requires a subsequent callback from reversal onset onward, at or beyond 50% of the return distance. This is 0.2 A relative to the starting position. Unobserved crossings have no latency. The signed delay subtracts the true crossing time. Negative values are possible. Compare counts alongside conditional timing.
- A strict arrival requires three consecutive valid readings after the second stop within the smaller of one cent and a quarter of the initial ramp size. A further run of three valid readings establishes follow-up eligibility. Three successive valid out-of-band readings count as a departure. terminal tests the last three scheduled readings.
- thresholds.py checks 25%, 50% and 75% crossings independently for both ramps with either one or two consecutive readings. It times the final confirming reading, checks the midpoint results against the main tables, and compares matched crossing delays while recording gains and losses separately. A missing change-only file means there were no rows to emit.
- equal_time.py adds a secondary matched-duration comparison after observing different post-stop coverage in the dev8 data. Every return has exactly 160 ms of scheduled follow-up after its stop, independent of the pause. The last crossing is the return midpoint by this deadline. The available count requires at least one valid callback from the expected return midpoint to this deadline. Some crossings precede the expected time. This check leaves the primary measurements unchanged.

## Retained comparisons

The [dev8 transfer protocol](../../v0.1.1-dev8/transfer/README.md) describes source selection, harmonic references, shape controls, support masks and gain diagnostics. The current paired build labels are dev8 and dev9. The following details matter for replay.

- The alignment sensitivity screen retains the dev6 dry trajectory for Ocarina A5 and chromatic harmonica C6. It compares dry, turn, vibrato and turning vibrato over both rates, three modes, nine historical offsets and 18 additional offsets. The error threshold is five cents over supported callbacks in [185, 960) ms. The dev8 aggregate and callback support checks use the previous archive. The lag and center alternatives are timing diagnostics.
- The mirror roster retains 96 sources, two controls and five movements in three modes, using the v0.0.17 frozen guide. The scratch folders reflect/dev5 and reflect/dev6 are historical scorer slots for dev8 and dev9 respectively. The eight 32-slot schedules use dev4 through dev7 selections with two controls and two movements in each mode. clock.py keeps the dev8 arrival callback and follow-up cohort fixed as an additional test.
- The historical replay includes 147 schedule entries on 103 unique sources. The plateau replay executes dev8 twice and dev9 once and verifies that both dev8 streams agree. compact.py remaps previous scorer labels and checks baseline stream digests.
- The additional sources retain 14 harps, eight ocarinas, 34 bass and alto recorders, and the original paths. The comparison guide for these sources and schedules is now dev8. Re-evaluate both sides on the same guide when comparing with an earlier report.
- The gain diagnostic repeats 48 source-panel streams alongside up to +12 and +24 dB variants. Its scratch observer must preserve dev9 output exactly. The measurements include every sound picked up by a source recording. A stronger input amplifies background energy as well.

Tests share recordings, settings and controls. Avoid pooling denominators across different guides, follow-up lengths, or replay queues.
