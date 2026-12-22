# Two-component pursuit study

This is a host-only research observer. No Android source or tests link against it. The observer estimates a moving frequency from a mono waveform, sample rate and end-sample query indices. It receives no nominal note, tuning grid, start time, direction, source assignment, stationary frequency, true target or native tuner output. A declined estimate is zero.

## Reproduction

Work from the Dev root with Python 3.12, NumPy, SciPy, libsndfile and a GNU C++17 toolchain. Set AUDIO to the absolute path of the expanded FLAC set, OLD and NEW to the two Android roots, and CORE16 and CORE17 to the portable archives built for each using tests/range/native.py. Use the full v016 Dev archives. Running check.py on supplied tables requires only Python and the Dev kit.

~~~sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
T=tests/release17/duets
OUT="$(mktemp -d)"
python3 "$T/run.py" --audio "$AUDIO" --out "$OUT"
python3 "$T/native.py" --audio "$AUDIO" --app "$OLD" --core "$CORE16" --tag v016 --out "$OUT"
python3 "$T/native.py" --audio "$AUDIO" --app "$NEW" --core "$CORE17" --tag v017 --out "$OUT"
python3 "$T/pair_check.py" "$OUT"
python3 "$T/check.py" "$OUT"
python3 "$T/check.py" validation/v017/duets
~~~

## Observer and timing

The first 5 ms block above the onset proxy starts a 190 ms spectral comb estimate. A bank of complex five-cycle Hann projections around six orders yields an overlapping history. Timestamps always refer to the ends of windows. Carrier initialization and the subsequent 210–400 ms projection history overlap. The code vectorizes projections over a recording and only uses completed projections for each query. For each observer, 41 truncated-input tests check that earlier results agree and 376 moving inputs check that all estimates agree with their corresponding controls up to the imposed movement. Playback uses the native tuner hop schedule.

Fit a pair of damped sinusoids to each order via a rank-two shift of lagged projection data. Reject weak second modes, a substantial third mode, extreme decay, out-of-band shifts and insufficient separation. The base observer uses agreement across at least two harmonic orders. The stretch observer first attempts a robust per-component fit of partial displacement in cents against order squared minus one, requiring at least three supporting orders. It falls back to the base estimator when this fit is unsupported. The stretch variant also allows order exchange through a crossing, only when the stationary match is unique. The comparison combines these two experimental changes.

Three consistent views form the starting anchor. After that, two consecutive estimates assigning the same component to motion must place it at least three cents from its starting value while the other stays within 1.25 cents. A moving estimate is an optional pursuit request. The observers never synthesize a generic pitch when the components cannot be resolved. These thresholds and the single stored anchor constrain the experiment to isolated note pairs. A live note-change detector, reset policy, strobe continuity logic and real-time cost validation would be necessary for deployment.

## Inputs

- Legacy repeats the v016 duet generator with 36 mixtures and three paths each. PCM digests must agree with all 324 archived profile rows. The matched native baseline is in legacy-comparison.csv. Count the observer once per waveform.
- Stress and holdout each contain 64 new pairs, each with a control, an opening and a crossing. Seeds 935701 and 237981 independently vary reference from 390–490 Hz, additional cent offsets, 5–25 cent spacing, relative phase, partial amplitudes, differential decay, two independent stiffness parameters and 74 dB below full-scale RMS noise. The moving source can start above or below, louder or quieter. Travel starts between 630 and 1,100 ms, lasts 120–610 ms and ends 5, 10, 12 or 20 cents farther from the static line for an opening. A crossing passes through unison and continues the prescribed distance. The stress panel was inspected before trying stretch. Holdout uses the same parameter distributions with a new seed.
- Recorded uses 48 pairs with one control and one opening each. Each pair comprises distinct source files with matching instrument and note labels. Playing styles may differ. Grouping excludes the upstream hashes in the recorded and composite motion panels of v016, and reuses none of the 96 files across pairs. Six pairs per family come from a deterministic selection favoring instrument and register variety. See roster.csv. These are newly mixed recordings, not live tuning videos. A pair is shifted by continuous time resampling to off-grid lines separated by 9, 19 or 26 cents initially. Early RMS is matched with moving-to-fixed ratios 0.72, 1 or about 1.18. The moving line travels outward by 12 cents in 180 ms starting at 380, 430 or 480 ms. The 1.05 s duration preserves natural short tails without looping audio. A shared normalization applies equally to both paths.
- Single includes 32 variable-rate AM and 32 vibrato controls with one harmonic source. Treat a pursuit request here as a false assignment.

Recorded scoring uses the motion9 source_reference estimator on each isolated source before mixing. It requires harmonic agreement, maps source time onto the rendered sample clock and applies the exact local speed. Its answers can be approximate, especially with strong stretch, vibrato, resonant neighbors and faint tails. A missing guide is retained as an unavailable reference. A static input means there was no imposed turn. The recorded sources can still drift naturally.

## Reading the results

Each observer folder has profile-independent trials, snapshots, aggregate scores and generation fingerprints. In frames.csv.gz lower_hz and upper_hz are frequency-ordered line estimates, pursuit_hz is the selected moving line, and votes count supporting orders. Outputs that decline to identify the moving source are scored as misses on positive movements. A successful endpoint requires agreement within one cent on at least 10 of the final 13 frames in 300 ms. Count a frame only when both guides exist and differ by more than two cents. This prevents success from an arbitrary source at unison. Report both all inputs and those with sufficient separated reference coverage. For legacy closing and stationary controls no moving endpoint is scored. The settled delay measures the third consecutive accurate post-turn reading from the end of the movement. First motion delay dates a run of three pursuit outputs from movement start, regardless of accuracy. The observer summary column all_outside counts matched frames more than one cent beyond both physical lines at any time.

Native replays use unattenuated PCM and the MIC engine profile without the Android callback, A4 set to 440 Hz. They run all three profiles on recorded pairs and Standard on holdout and single controls. Each native folder has actual measured frequencies plus trial rows labelled native, base and stretch. Only native rows are app-engine measurements. Base and stretch rows show a hypothetical output replacement wherever an observer requests pursuit, even in a native blank. They have no feedback into later engine state. The same native stream digest appears on all three rows of a case. The outside5 column uses a five-cent excess outside the two reference frequencies, over the full stream on voiced frames with both references. Do not compare it directly to all_outside. The changed5 column counts modifications over five cents from a voiced native reading. The check script validates row counts, profile pairing, generation digests and endpoint counts. It does not prove acoustic truth or handset timing.

The separate line-evidence audit uses a wider per-line tolerance of two cents. Its eligibility check requires guides separated by over four cents. It looks for three consecutive hits on both ordered lines simultaneously, before the turn and during the endpoint window. It also writes a version-to-version comparison for unmodified native rows, including every changed published frequency at six-decimal Hz precision. Positive cents mark a rise in the new build. Cents remain empty if one side was unvoiced.
