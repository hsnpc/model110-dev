# v0.0.17 MONO fade, mute and pitch-grid checks

The 1,872 host replays use the existing expanded FLAC bank. The 100 source files are distinct by upstream SHA-256. No recording is bundled here. The panel was frozen on v0.0.16 before comparing the candidate. See the [measured results](../../../validation/v017/fades/README.md).

## Replay

Use Python 3.12, NumPy, SciPy, libsndfile, g++ and two host archives from the normal range build. Use absolute paths. APP16 and APP17 point to Android source trees. CORE16 and CORE17 point to the corresponding core.a files. AUDIO points to the expanded InstrumentTuner110_RealAudio folder. Run from the Dev root and use new output folders.

~~~bash
export PYTHONPATH="$PWD/tests/release16"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
RUN="$PWD/tests/release17/fades"
WORK="$(mktemp -d)"
OUT="$WORK/results"
python3 "$RUN/run.py" --app "$APP16" --core "$CORE16" --name v016 --audio "$AUDIO" --out "$OUT" --build "$WORK"
python3 "$RUN/acoustics.py" --out "$OUT" --build "$WORK"
python3 "$RUN/score.py" --name v016 --out "$OUT" --build "$WORK"
python3 "$RUN/checks.py" --name v016 --out "$OUT" --build "$WORK"
python3 "$RUN/tuning.py" --name v016 --out "$OUT" --build "$WORK"
python3 "$RUN/octaves.py" --name v016 --out "$OUT" --build "$WORK"
python3 "$RUN/run.py" --app "$APP17" --core "$CORE17" --name v017 --audio "$AUDIO" --out "$OUT" --build "$WORK" --cached
python3 "$RUN/score.py" --name v017 --out "$OUT" --build "$WORK"
python3 "$RUN/checks.py" --name v017 --out "$OUT" --build "$WORK"
python3 "$RUN/tuning.py" --name v017 --out "$OUT" --build "$WORK"
python3 "$RUN/octaves.py" --name v017 --out "$OUT" --build "$WORK"
python3 "$RUN/review.py" --out "$OUT"
python3 "$RUN/phase.py" --app "$APP17" --core "$CORE17" --out "$OUT" --build "$WORK"
~~~

The baseline digest check requires the v016 compiler and flags. Rendering verifies each clip's SHA-256 against the v016 catalog and compares the rendered hashes on every replay. The cached flag applies only inside the same frozen run. Remove WORK manually when no further raw trace review is needed. The release CSV files include each measured status string and stream digest. The compressed raw floating-point traces remain in the scratch build.

## Cases

- The six anchor recordings per family use physically distinct partners. Exclude upstream sources shared with the historical 82-motion panel, 48-follow-up panel, v016 balanced transitions and the preliminary decay queue. The full bank already served as a regression corpus. These recordings provide different transformations, without claiming a fully unseen population. The frozen panel.csv is sufficient for replay. To audit selection, run select_panel.py with --audio, --out pointing to a new CSV, and --queue pointing to the original planning study's queue.csv. The order prioritizes instrument diversity, band coverage, same-instrument pairs and minimal partner transposition, breaking ties deterministically. 43 of 48 pairs use the same instrument label.
- Each source has a 330 ms pre-roll plus one of nine phase positions over one hop. Lead phase rotates across the primary recordings. There is one phase per anchor. The acoustic guide is the nominal source pitch adjusted by catalog ref_delta_c. Apply rational polyphase time scaling with error below 0.02 cent. Target frequencies use A4 of 390, 415, 440, 442, 465 and 490 Hz with offsets of −49.9, +50.1, +23.7, −50.1, +49.9 and −31.3 cents. Each family uses all six references and offsets. The rate is 44.1 or 48 kHz. Each rate has twelve direct and twelve simulated-gain anchors. The per-clip peak is 0.27. The mic path adds −42 dB and callback gain with blocks of 256 samples. Direct bypasses that gain. Both paths use the microphone analysis profile. Pro Standard and Pro Strong use −66 dBFS. Basic uses Strong at −68 dBFS.
- Run a dry control, three additional fades and four release challenges per anchor. The constructed fades reduce gain by 6, 12 or 24 dB between 320 and 820 ms. Two cosine tapers lasting 6 or 120 ms cut the input to exact zero at 500 ms. No engine mute flag is set. Restart repeats the same recorded attack at 630 ms following the longer taper. Handoff layers a separately recorded note at 500 ms with a 30 ms pre-onset ramp, while the first source fades by 24 dB between 480 and 940 ms. Intervals are +1, −2, ±7 and ±12 semitones with one pair per interval and family.
- Two anchors per family additionally receive six fixed A4 references and a live update between 390 and 490 Hz in one direction or the other on the nearest 256-sample boundary to 500 ms. Identical PCM hashes are required within each group. The transformation offset column describes the original dry rendering. When changing the reference, its physical frequency stays fixed. No input changes with the selected target grid.
- The boundary panel uses two independent A0 piano recordings stretched down to C0, and two C8 piano recordings shifted around C8. Set each of six references at the edge, 49.9 cents outward, 55.75 cents outward and 60 cents outward. The last shift crosses the 56-cent publication boundary. Add pickup at Standard −66 dBFS to the three microphone profiles. Use direct samples with a peak of 0.15. Playback speed changes the duration and timing of the partials. These are stress fixtures and cannot establish real C0 microphone performance.

## Scores and caveats

An early hit requires three consecutive readings within 50 cents of the measured guide during the first 500 ms. The late hit uses the next 500 ms, with the incoming note as guide after a handoff. For restart, begin scoring again at 630 ms. Live changes use hops strictly after the update. The all_ok field is reserved for the C0/C8 1 s score. A plus represents a match, a dash an unvoiced frame, P the previous pitch during handoff, O a deviation within 50 cents of one or two octaves, and x another pitch. P takes precedence over O. Three consecutive O symbols may cover different octave errors. This is a note-recognition diagnostic. It cannot quantify fine tuning. All mute scores use elapsed time after the taper reaches zero. Activation during muted input earns no recognition credit.

For decay scores, separate an independent source mask from whether the tracker had locked. The mask checks 150 ms of original rendered audio ending at each hop, before simulated input attenuation. Require at least five periods, RMS ≥0.00032, and a fundamental or coprime pair of partials among the first eight orders. Each qualifying peak must be within 50 cents, above 6% of maximum spectral magnitude, and over four times the median sideband level 0.29–0.48 harmonic spacings away. The joint mask also checks windows centered at and following the hop. Future windows exceeding the recording length receive no score. The mask is an acoustic plausibility screen. Overlapping windows and inharmonicity limit its accuracy, especially around release. Requiring an early lock separates interrupted tracking from initial acquisition failure. The 150 ms window screening has a short memory of earlier energy. Always read the secondary forward mask, raw mute controls and unconditioned detection together.

- The active count represents all qualifying source frames. Eligible includes only early hits. Supported hits, blanks and errors partition eligible frames. Gap3 counts trials with at least three consecutive supported blanks after acquisition. Comparison rows expose changes in the eligibility denominator.
- For reference sweeps, common counts hops voiced at all six settings. The spread is the max-to-min measured frequency ratio in cents, computed before any grid rounding. Use the sibling identical PCM trial to interpret dropouts after live changes. A target is off grid if its frequency does not correspond to a chromatic step at the active reference. This check does not test every target selection policy.
- For C0/C8 compare catalog-based and independently estimated boundary membership. The latter fits a Hann-window spectral comb across a full second on a ±200-cent grid at 0.25-cent spacing. Sum the square root of magnitude divided by order over the first twenty orders, retaining orders below 43% of sample rate. Accept support when the best fit is within 50 cents and a fundamental or coprime peak pair reaches 3% of spectral maximum. Report the actual reference guard separately on every emitted frequency. A noisy estimate can lie inside the guard even if the input label lies outside.
- summary.csv rows aggregate within one category. Do not pool the total fade row with its three component rows. The live and reference sweeps share the original audio. Trial counts reflect replays and profiles. Read changes.csv and frames.csv for paired exceptions and complete track strings. Every stream digest covers the six emitted fields including pre-roll.

The exploratory tuning.py check selects the v016 source with the most six-reference spreads above 5 cents. It finds the two strongest local magnitude peaks within ±5% of each of the first five orders in a Hann-windowed, zero-padded spectrum. The two first-order frequencies bound a diagnostic interval for the output pitch. This clip was chosen after observing v016 and cannot independently validate a change. A voiced reading inside the interval may still oscillate between the sources.

The callback in phase.py captures all tracked partials at each newly on-guide late hop replacing a blank. It verifies identical regular output hashes against the corresponding unmodified driver and measures the wrapped phase increment minus 2π times (measured partial frequency minus display frequency) times hop duration. For the gap recovery path this should be near zero when the same harmonic was observed on the preceding hop. Phase values are native engine outputs. Android animation and post-gap re-lock continuity require separate tests.

The follow-up octaves.py diagnostic freezes dry sources with failed early acquisition and a late octave run on v016. It searches the one-second Hann spectrum for the strongest local peak within 50 cents of each half-order through 6f. Relative decibels use the global spectral maximum. The reported profile frequencies are medians of voiced measurements between 500 ms and 1 s. Source ambiguity leaves every frozen label and score intact.
