# MONO detection, pitch and stability across instruments

[Results](../../../validation/v0.1.1-dev10/bank/README.md) · [Previous comparison](../../v0.1.1-dev9/bank/README.md)

## Reproduce the replay

Use a Linux host with the [reference toolchain](../../v0.1.1-dev6/README.md) and a fresh scratch directory with at least 10 GB available. FFmpeg needs Rubber Band support for the transformed acoustic controls. Keep assertions enabled. Exact PCM and native checksums depend on matching compiler and numerical library versions. Run the following from the developer kit root.

~~~bash
export APP6=/absolute/dev6/InstrumentTuner110_Android
export APP9=/absolute/dev9/InstrumentTuner110_Android
export APP10=/absolute/dev10/InstrumentTuner110_Android
export AUDIO=/absolute/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=6
bash tests/v0.1.1-dev10/bank/run.sh
~~~

The audio folder supplies catalog.csv, sources.csv and the clips tree. The runner creates the legacy range metadata in scratch if needed. It writes comparison tables to `$SCRATCH/next/compact`. The dev6 build supplies a historical ocarina reference. The paired study uses dev9 and dev10.

The individual stages can also run in this order with a fresh scratch directory.

~~~bash
t=tests/v0.1.1-dev10/bank/run.sh
bash "$t" prepare build restore observer oca_base mutes9
bash "$t" main controls range tails score levels
bash "$t" mutes10 oca assess receipt
~~~

The dev9 baseline comes from archived tables and successive frequency deltas. The restore stage repeats four previously edited streams with late upper runs and checks nine primary and sixteen auxiliary table digests. The measured run also verified every dev9 stream against a complete archived playback cache, regenerated the 12,988 input buffers, and reused verified dev6 and dev9 ocarina and dev9 muted trumpet captures. With the original dev9 cache available, these optional checks can be run after restore and before main.

~~~bash
cache=/absolute/dev9-capture/lab/cache
d=tests/v0.1.1-dev10/bank
export PYTHONPATH="$PWD/tests/release18/prestudy/utils:$PWD/tests/release16"
python3 "$d/check_cache.py" "$SCRATCH/next/base/bank" "$cache"
python3 "$d/bass_grid.py" baseline --reference-cache "$cache"
~~~

The main stage runs the candidate on all 69,390 starts through a native player. Score may run concurrently, waiting for complete playback batches. Independent controls and focused checks can run alongside the main player. Run levels after tails and after score has produced error-summary.csv. Allow every stage to finish before assess.

## Interpretation

Each pairing fixes the recording, trial panel, sample rate, direct or simulated microphone gain, profile and padding. The archive uses `strong` for Basic and `prostrong` for Pro Strong. The routes use 44.1 or 48 kHz. The native output precedes Android polling and display. The simulated gain route cannot reproduce individual microphone hardware or device processing.

A lock needs three successive readings within 50 cents of the recorded label. Empty means no tracked reading during scoring. A wrong run and an octave run each require three readings. The octave criterion is less than 100 cents from a one- or two-octave displacement. A single stream can lock and later fail. Nominal labels can differ from the actual acoustic pitch. The 24,693 controls separately exercise range, transformed notes, overlapping sounds, tails and level changes. Repeated settings and additional starts on the same source are correlated.

The assessment captures all four harmonic channels on both binaries for every altered MONO stream. It checks that the extra capture leaves the MONO digest intact. Full-stream stability includes the tails. A step is the absolute difference between two adjacent readings of a fixed target. An excursion is the distance of the middle reading of three outside the interval between its neighbors. Missing readings and target changes break the sequence. Stability deltas identify crossings above one, three and five cents. Positive one denotes a new crossing and negative one denotes an avoided crossing. Reversing the frequency edits must recover complete dev9 and dev8 streams byte for byte.

The ordinary acoustic guide pairs 100 and 160 ms windows. The short guide pairs 36 and 60 ms windows and requires agreement between the root and at least one upper order within five cents. Each change is evaluated at the reported callback and 1.5 hops earlier where supported. Timing across all starts uses a 100 ms grid and three consecutive supported readings within tolerance. The fixed returns panel rechecks 46 positions. The controlled tuning trajectories are scored separately.

### Checking bounds and pre-publication values

The [diagnostic driver](limits.py) replays each changed stream twice, once for each build. It compiles temporary source copies in scratch and confirms that the MONO output still hashes to the corresponding untouched binary's capture. Its comparator checks the raw and limited estimates, spectral median, available phase estimate, blended and clipped values, Kalman input and output, and the control flags for each shared internal step. Control flags include the common-null condition, onset, phase agreement, peg follow and remaining clamp duration. The diagnostics distinguish competing partial clusters and the low-note path. They also recognize the four-order phase estimates used during and after a clamp by the discarded candidate. They check that each edited output remains inside the 56-cent chromatic margin.

When no MONO stream changes, these comparisons have no input and no diagnostic files are produced. The optional first-candidate replay below includes these checks.

The stream-level amplitude counters cover the entire padded input. Raw rail and input rail count samples at or above unit magnitude before and after the simulated gain stage. Soft knee and reduced count entries into its impulse soft limiter and peak-based gain reduction branch. These counts describe exposure in the host replay. They cannot diagnose clipping that was already present before a source was normalized or recorded.

### Interpreting newly crossed thresholds

The [crossing audit](crossings.py) checks the two or three samples surrounding every changed threshold crossing against the source waveform. A guide contributes only when every required sample is supported. It uses 100/160 and 36/60 ms estimates at the callback and 1.5 hops earlier. The step statistic compares absolute movement and the excursion statistic compares distance outside the neighboring interval. Both can change even when the individual pitch readings move closer to the waveform. Errors here refer to event magnitudes in cents. Each threshold has its own count and one movement can cross multiple thresholds.

## Additional bass checks

The new [fixed grid](bass_grid.py) covers every original and shifted start from A0 through B2 within the primary bank. It uses 11,520 starts from 572 excerpts across all eight families and 28 instrument groups. The offline reference is independent of either engine. At 300, 500, 700 and 900 ms after onset it checks orders one through eight on the direct 48 kHz source. Each order must supply at least seven nominal cycles in the shorter window. Its frequency divided by order must agree within five cents across both windows. The short pair spans 100 and 160 ms, the long pair 360 and 500 ms. A probe requires the full longer window within the available recording. The tuner receives only the ordinary streaming input.

The root and upper estimates are separate. The upper guide is the median of at least three upper orders within three cents of the initial upper-order median. The seven-cycle requirement leaves the short root estimate unsupported below C2. Each probe compares the nearest actual callback after accounting for input padding. Ties select the earlier callback. Counts of missing readings and errors above 50 cents stay visible. The columns mae50 and bias50 respectively measure mean absolute and signed error among tracked readings within 50 cents. Bias is positive when the output is sharp. Agreement with partials is informative but can reflect vibrato, inharmonicity or change during the window. The two guides and two window pairs may overlap, so avoid adding the row counts.

The separate [changed-frame check](low_partials.py) follows each changed reading whose target provides fewer than three cycles per hop. It applies the same two window pairs and separate acoustic guides at the callback and 1.5 hops earlier.

### Baseline phase disagreements

The [dev9 observer](observer.py) instruments a scratch copy of the strobe implementation. It replays the same 11,520 starts and rejects any stream whose MONO digest differs from the original. It counts streams where each event occurred at least once after the note tracker reached 14 hops. The flags can overlap.

| Column | Event |
|---|---|
| held | An active repluck clamp or an onset without phase agreement |
| rise | An onset without phase agreement |
| low | A target below three cycles per hop |
| gap | A valid phase estimate more than eight cents from the spectral median |
| low_gap | A gap on a low target |
| agreed_low_gap | A low gap with phase agreement |
| bass_gap | A low gap below 68 Hz |
| agreed_bass_gap | A bass gap with phase agreement |
| bass_gap_without_agreed | At least one bass gap and no agreed bass gap in the entire stream |

The observer describes where dev9 estimates diverge. It neither establishes which estimate is correct nor predicts exactly where a correction will occur. The original, uninstrumented engine supplies the reference scores. The full dev10 run is independent of all observer flags.

## Focused stability checks

The C♯5 ocarina panel repeats one unmodified excerpt at 27 positions in a hop, two rates, two routes and three profiles. The padding is round(j × hop / 27) with j from zero through 26. Hop lengths are 1,050 and 1,144 samples. The 540–760 ms scoring window contains seven historical one-cent crossings on the five original 48 kHz paths. The fixed 650 ms reading is evaluated against the source guide at 650 ms. The muted trumpet panel uses 16 excerpts, two rates, nine offsets and three profiles on the direct route. It tracks five historical positions and scores triples from 80 ms to just before 1,100 ms.

## Recreate the discarded candidate comparison

The [screening tables](../../../validation/v0.1.1-dev10/bank/screening/README.md) describe the first candidate separately. They use only the 32,470 ordinary starts and the 864 muted trumpet cases. The final comparison above has independent, full playback coverage. To repeat screening, first complete that comparison. Use a second scratch directory and temporary copy of the Android project for the [initial patch](../experiments/initial.patch). Run from the same developer kit root.

~~~bash
initial=$(mktemp -d)
cp -a "$APP10" "$initial/app"
patch -d "$initial/app" -p1 < tests/v0.1.1-dev10/experiments/initial.patch
initial_run="$initial/capture"
APP10="$initial/app" SCRATCH="$initial_run" bash tests/v0.1.1-dev10/bank/run.sh \
    prepare build restore mutes9 main score mutes10
export PYTHONPATH="$PWD/tests/release18/prestudy/utils:$PWD/tests/release16"
python3 tests/v0.1.1-dev10/bank/screening.py \
    --initial "$initial_run/next" --initial-app "$initial/app" \
    --base-app "$APP9" --final "$SCRATCH/next" --jobs "$JOBS"
~~~

The development run retained the ordinary starts when it stopped the first candidate. This optional reconstruction runs the complete first-candidate bank and reads only its ordinary starts. Both routes compare every ordinary callback with dev9 and the final build. Changed frames are recovered by exact three-way stream hashes, then replayed in diagnostic mode to attribute each change to the corresponding estimator. The muted trumpet comparison includes the union of streams altered by either candidate.
