# MONO decision trace

The probe identifies where observations change between candidate scoring and publication. It operates in a temporary copy of the native code. The Android module, its ABI, its build and its microphone permissions are unchanged. All patch sites must match exactly once. A changed source anchor stops the build for review.

## Run

Use Linux, GCC 14, Python 3.12 and NumPy. Recorded panels also require SciPy and soundfile. Run from the development kit root. Point APP to the extracted Android project and AUDIO to the folder containing catalog.csv. Choose a clean output directory outside both projects. No external recordings are needed for the 108 synthetic probes.

~~~bash
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
T=tests/v0.1.1-dev1/trace
OUT="$(mktemp -d)"
python3 "$T/trace.py" --app "$APP" --out "$OUT" --audio "$AUDIO" --workers 2
python3 "$T/gates.py" "$OUT"
python3 "$T/review.py" "$OUT"
~~~

Omit the audio parameter to run synthetic controls alone. Skip review.py in this case. The review is a replay audit for the frozen 0.1.0 core and fails on changed outputs. For a new implementation, retain its own fresh trace and run gates.py independently. Compare streams with matching PCM hashes, modes, routes, paths and sample counts. Endpoint scores must use matched controls recorded with that build or a clearly identified fixed reference.

Run a single custom float32 mono stream with the following command. The optional second command joins the original chromaharp recording to the zero-alignment Standard terminal grid after verifying the audio digest. It requires the dev1 field results. The field recording belongs to the developer and is excluded from the distribution.

~~~bash
python3 "$T/trace.py" --app "$APP" --out "$OUT/2608" --pcm "$PCM/2608.f32" \
    --route mic --rate 48000 --profile auto --mode standard --a4 440
python3 "$T/gates.py" "$OUT/2608"
python3 "$T/field.py" "$OUT/2608" validation/v0.1.1-dev1/field/terminal.csv
~~~

For custom PCM, supply --target in Hz for manual or preset tests and --stop in seconds for relative timestamps. The clock begins at input sample zero. No extra padding, normalization or resampling occurs. The direct route bypasses playback pre-gain. The mic route applies the frozen 256-sample pre-gain from tests/real/play.cpp. The pickup profile selects InputProfile::pickup, independently of the route. The preset uses three strings separated by five semitones and a 180-cent snap range. The manual lock has an unlimited capture range. The simulated Standard and Pro Strong gates are −66 dBFS, with −68 dBFS in Basic Strong.

## Coverage

* The synthetic controls have three register/reference pairs, three signal paths, three suppression profiles and four targeting/input paths. They exercise a sign reversal, a deep amplitude minimum and a sudden rise on a single sinusoid. A2 uses 44.1 kHz at A4 390. A4 and A6 use 48 kHz at A4 440 and 490. Signals start off the nominal grid. These probes test observability, target routing and parity. Their unequal spectra and sample rates limit causal comparisons.
* The 738 short shifts reuse the complete 82-recording schedule in tests/motion9/recorded. Every transformed input must match its archived PCM checksum. The paired control is time-mapped and the goal is the control estimate plus the imposed shift. It can contain source drift and tracker bias. Cells without usable pairs stay in the denominator and are counted separately.
* The 60 previously selected decay windows use the original late-queue, reference pitches and half-open times from release18. The catalog band and the specified upper order are compared separately. The previous lock group is assigned from the earlier screen. The HMM prior available on a particular current hop can differ from this historical label.
* The 2608 run is an additional single performance alignment. Its terminal grid uses the legacy guide, whose frequency can differ from the fundamental in a stretched string. Each selected hop is checked against the field replay. Counts of repeated observations from the same source do not estimate the number of independent instruments.

## Reading the files

The two native executables share a playback loop and all unmodified object files. For each input, both serialize every public Frame field with integer or 17-significant-digit decimal output, including four ring phases, amplitudes, confidences and all eight inactive string slots. Their complete byte streams must match exactly. Per-stream digests are in streams.csv. The diagnostic channel runs on the same thread as each offline callback and resets after every emitted frame. The development capture does not estimate wall-clock latency or phone CPU consumption.

The compressed CSV includes public fields except the inactive strings, plus the probe columns in build.json. A blank probe means that its code was never reached at this hop. Zero is an observed value. Detection 1 is tracked. All frequency fields are Hz. Internal pitch offsets use the local loop target, which may change at a semitone boundary. Velocities are cents per second. The sample field gives input samples consumed. The center field refers to the analysis window. after_ms uses input availability relative to the programmed stop, or absolute PCM time for the fixed tails and the default custom stream.

| Stage | Key fields | Interpretation |
|---|---|---|
| Evidence | nsdf_valid, nsdf_hz, nsdf_clarity, prev_hz, pll_hz | Periodicity and prior state at entry to the current decision |
| Selection | highest_hz, candidate_hz, win_valid | Highest surviving score immediately before HMM, then its selected candidate |
| Observation | raw_hz, raw_c, limited_c | After weak-candidate fallback, before and after raw pitch limits |
| Re-pluck | clamp_before, rearm, clamp_enter, clamp_after | Countdown entering the loop, reset to nine, countdown before limiting, then remaining hops |
| Phase | inliers, crests, phase_agrees, common_null, slew | Phase consensus, treble alternative, common amplitude minimum and slew indication |
| Fusion | median_c, fused_c, kal_input_c, landing_c | Limited observation history, fusion before optional landing and actual filter input |
| Filter | kal_before_c, vel_before, kal_after_c, filtered_hz | State relative to current loop target and its absolute estimate |
| Continuation | dip_applied_hz, motion_applied_hz, follow_hz | Values written by two optional paths and their resulting output |
| Repair | publish_hz, recovered_hz, decay_hz, hz | Prior to recovery, after lower-series repair, after decay extension and actual final frame |

The gate report distinguishes arming from refreshing a nonzero countdown. A clamped observation requires both a positive entering countdown and a change in the raw cent value. A separate early limit or weak-tail limit can also change observations, so the broader limits count in streams.csv includes them. A limited observation can be overridden by other evidence. Counts alone cannot establish the benefit of removing any gate.

## Carrier evaluation

An empty carrier_stage means the optional settledCarrier path was never invoked. Codes 1–7 identify the group that returned early. Stage 8 supplies a shift to the caller, which still checks direction and size. The last stage column in 2608/turns.csv named carrier_stage counts calls, while landing_c counts applied updates.

| Stage | Final test reached |
|---|---|
| 1 | Minimum history, cycles per hop and sampling limit |
| 2 | Current root amplitude, phase spread, direction, difference and minimum step |
| 3 | Most recent plateau |
| 4 | Earlier slope, direction and travel |
| 5 | Recent amplitude envelope |
| 6 | Root share of peak energy |
| 7 | Additional partial agreement or isolated root |
| 8 | Supported shift returned |

carrier-root.csv reconstructs all simultaneous stage 2 failures at full precision. The spread is the absolute difference in cents between two adjacent phase slope estimates. Recorded spread values above 0.6 block this path even if all other root tests pass. The check covers this release only. Review its logic before applying it to a changed implementation.

## Targeted tables

* short.csv separates unpaired endpoint cells from comparisons at fixed one- and five-cent tolerances. short-candidate-near.csv lists events whose selected HMM candidate was within one cent of the time-mapped goal while output missed by over five cents. hand-chime.csv includes both suppression settings on the known B♭4 reversal.
* tail.csv maps each late cell through selection and repair. The symbols are + for nominal, u for the specified upper order, x for another frequency and - for an absent value. In tail-summary.csv the denominator is the remaining upper cells. The second-order checks can also run on third- and fourth-order mistakes because measuredLower examines only factors two and three.
* 2608/terminal.csv joins a single native alignment to the existing acoustic guide. 2608/turns.csv reports medians separately for the available candidate, filter and output observations, plus paired output minus candidate. This is an instrumentation view of the existing field evaluation.

## Audit without recordings

From the Dev root the following checks reconstitute every serialized public frame, verify ordering, active probe alignment, per-stream output digests, original source hashes and probe identity. The archived checks are for dev1 only. Public double fields use decimal round-trip serialization, so the digest verifies observed values without depending on native structure padding.

~~~bash
T=tests/v0.1.1-dev1/trace
OUT=validation/v0.1.1-dev1/trace
python3 "$T/audit.py" "$OUT" --app "$APP"
python3 "$T/audit.py" "$OUT/2608" --app "$APP" --streams 1
~~~

transfer.csv uses only eligible, time-mapped endpoint pairs. It cross-tabulates accuracy of the HMM winner and final output for both tolerances. The limited group has an actual observation change while the re-pluck countdown was positive. Other observations are in the unlimited group, which can still experience different kinds of damping. These are observational comparisons. Neither group predicts the effect of disabling a gate.
