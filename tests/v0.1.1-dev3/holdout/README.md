# Recorded turns held for confirmation

Use the expanded RealAudio bank and a C++17 host build of each portable engine. The capture reads the existing host microphone callback from `tests/v0.1.1-dev2/reversals/jobs.cpp`. A separate Tuner and microphone gain state start each stream. Python requires NumPy, SciPy and SoundFile or the existing libsndfile wrapper.

## Replay

Set `AUDIO` to the expanded audio bank containing `catalog.csv`, `sources.csv` and `clips`. Set `BASE_APP` and `FINAL_APP` to the two Android source roots and `BASE_CORE` and `FINAL_CORE` to their respective native `core.a` archives. Set `SCRATCH` to a new working directory. Run `bash replay.sh` from this directory. The default worker count is two. Stage names allow an isolated capture or a separate comparison.

```bash
bash replay.sh dev2
bash replay.sh dev3 compare
```

For a replay requiring only the newer build and the expanded bank, run `bash replay.sh dev3 archived`. The comparison checks the input hashes, rates, profiles, alignments, roster and time maps. The archived dev2 observations are in `validation/v0.1.1-dev3/holdout`. Replaying an experiment writes to the scratch directory only. The archived package preserves the full-precision host observations for dev2 and all changed dev3 pitch, target and RMS readings. It contains no input audio.

## Frozen panels

The 43 rows of `roster.csv` are exactly the planned roster. Their upstream hashes exclude 504 distinct earlier sources in the selected motion and changed-output panels. Some recordings previously appeared in the natural bank. The new movement tests remained outside candidate selection. No file was filtered by tuning or output quality. The roster includes six sources per family, except one free-reed recording. Each runs at 44.1 and 48 kHz. The separate within-source panel uses all 61 available free reeds, alternating rates. Its overlap with the frozen roster is the button accordion `plk_acc_050_002`. Keep panel estimates separate. A profile, sample rate or motion variant adds an observation of a source and does not add an independent recording.

`plan.csv` lists each combination of source, speed, signed travel, beat spacing, phase and alignment. The imposed base speed is A4 / 440 times two to the power of the cent offset / 1200, preserving the recording's original tuning deviation. Both panels include 390 through 490 Hz, fractional A4 values, large detunings including offsets around ±50 cents, nine alignments, and both directions at 0.5, 1, 3, 5, 10, 20, 40, 49.7, 50.3 and 56 cents. The two rate rows of a frozen source also vary motion and alignment. They do not isolate sample rate alone.

Each of 147 scheduled rows runs six paths under Pro Standard, Pro Strong and Basic Strong, for 2,646 streams per build. A 193-tap low-pass and 8× polyphase interpolation precede continuous variable-speed playback. All cases have 390 ms of pre-onset history plus alignment padding. The signal is scaled by −42 dB before the existing microphone gain model. A dry control has 1.03 s from onset. Five test paths have 960 ms. No synthetic extension is attached to fading attacks.

| Path | Imposed motion |
|---|---|
| dry | Retuned control at constant speed |
| turn | Signed destination A. Move to −0.72 A from 105 to 291 ms, pause 27 ms, then move to A by 565 ms and hold |
| vib | ±17 cents at 1.9, 2.27, 2.63 or 3.1 Hz with an 85 ms fade-in from 100 ms |
| vibturn | Same vibrato over the turn |
| beat | Two or three unequal voices at fixed relative offsets, staggered a fraction of one period and decaying at unequal rates |
| beatturn | The same mixture with all voices following the turn |

## Scoring

The imposed change is exact by construction. Natural source pitch varies. `fixed` maps source time back to the dev2 dry recording, `own` uses each build's corresponding dry output, and `partial` uses an independent local multi-partial estimate from `tests/motion9/recorded/run.py`. Missing evidence stays unsupported. The fixed dry reference captures the engine's existing lag and bias. The partial estimate is approximate, especially for noisy, vibrato-rich or stretched notes. An exact zero on a control compared to itself is a consistency check only.

- Score the callbacks from 185 ms to just before 960 ms. Report absent output and coarse displacement separately. The latter flags readings beyond 50 cents from the imposed nominal region. Use caution when the original source was detuned. Neither silence in a decaying clip nor distance from nominal proves a detection failure.
- A supported pair needs a valid reference within 50 cents of nominal and a voiced output within 50 cents of the moving nominal region. The fixed paired comparison includes additional untrimmed, jointly voiced diagnostics. A reduction in shared support can bias trimmed means.
- The instantaneous guide includes both imposed center motion and imposed vibrato. The center guide omits vibrato. Report mean absolute deviation, the count of output steps over five cents, conflicts with guide direction and conflicts when the guide step exceeds one cent. Count absolute step errors over five cents separately. The guide includes natural movement.
- For mixtures, score distance outside the imposed component span around the guide of the leading voice. Report a supported excursion when at least three consecutive paired callbacks exceed the span by more than five cents. This approximation ignores natural differences among slightly shifted constituent clocks. The summary does not prescribe a unique pitch or direction inside the span.
- The endpoint window begins 100 ms after the 565 ms stop. Passing requires at least 90% of all endpoint callbacks and the last three consecutive callbacks in band. Missing callbacks never pass. Strict tolerance is the smaller of one cent or a quarter of the commanded destination. Arrival needs three consecutive strict observations after the stop. Departure needs three consecutive subsequent failures, including unavailable evidence. Signed leg tests require three observations beyond each half-destination, starting when that half-destination was commanded. The first leg closes when reversal begins. The second leg closes at the end.
- `center.py` supplements the dry comparison with the matching stationary vibrato or beat trajectory. It removes the imposed vibrato from both sides, then checks their difference against the imposed center change. It compares at the same callback and separately at the same source time. In a mixture the allowable difference between any two component offsets spans the mixture width on either side. Treat the result as a sensitivity test.

## Result files

The scheduled source keys join `plan.csv` to the stream hashes, per-trial scores and paired changes. In `traces.npz`, keys combine row number, profile and path. Matrix rows store callback time in seconds, tracked cents from the retuned nominal, target Hz, imposed center, vibrato, source time in dry playback seconds, independent partial cents, RMS and the low and high voice offsets. Gaps have NaN tracked pitch. Each changed frame records dev2 and dev3 values, including values outside the main scoring interval. The archived raw hashes also cover the callback's clarity field. A changed raw digest without tracked changes is reported separately.

`paired-summary.csv` counts keyed gains and losses from the fixed guide. The three shared error columns use a common trimmed dry mask, all jointly voiced dry-supported positions, and all jointly voiced partial-supported positions respectively. Suffixes 2 and 3 distinguish the two builds. For departure and excursion counts a gain means removing a flag. Check paired arrival and support before interpreting a removed flag. `dev2-summary.csv` and `dev3-summary.csv` give separate per-family totals for all three guides. The frozen free-reed row refers to the single button accordion. `center-summary.csv` contains both control clocks. All threshold comparisons use unrounded numbers.

## Stationary troughs

`troughs.py` flags local minima in stationary mixture RMS relative to the simultaneous dry callback RMS. The dry input must be at least −75 dBFS. A trough must be at least 4 dB below dry and must recover by 4 dB in relative level within four callbacks on each side. Mark the union of ±2 callbacks around each trough within the scoring window. A near-trough excursion requires three consecutive marked, paired observations over five cents beyond the component span. Record absent and coarse observations separately. The selection uses one fixed RMS mask and checks exact identity across builds. This is an amplitude proxy for interference. Natural transients can also meet these criteria.

`audit.py` checks separation from previous upstream sources, all recorded clip hashes, complete source and parameter coverage, identical rendered inputs and exact reconstruction of the new per-trial scores from baseline observations and sparse callback edits. Re-score the archived outputs without rerunning either engine using the validation directory as both `--dev2` and `--out`.
