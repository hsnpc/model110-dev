# Dynamic MONO probes for v0.0.6

These tests run the unchanged native C++ core. The primary experiment uses known trajectories to separate genuine tuning motion from beating. A second experiment time-warps recorded notes in matched pairs. The native pitch and first strobe ring are measured at publication. Android capture, screen animation and UI persistence remain untested.

## Findings

The 288 controlled trials produced 40,608 post-onset native frames. At 48 kHz and A4 = 440, both modes acquired all 120 cases within 500 ms. After 600 ms, 110/120 Standard and 112/120 Strong trials retained the correct pitch without interruption through 3.35 s. Each mode settled within half a cent for three frames in 95 of the 100 moving trials. A successful initial acquisition or short settling interval can hide a later dropout.

| Main test, 48 kHz | Standard | Strong |
|---|---:|---:|
| Missing frames after 600 ms, out of 13,800 | 196 | 174 |
| Wrong frames after 600 ms | 1 | 0 |
| Fine pitch crossing, median delay on 5 clear tones | 238 ms | 238 ms |
| Same crossing with modulated decay | 333 ms | 357 ms |
| Same crossing with two beating strings | 286 ms | 286 ms |
| Median chromatic label switch following a slow +50 cent crossing, 20 trials | 388 ms | 388 ms |
| Maximum stationary carrier error in modulated decay, E1 | 1.02 cents | 1.39 cents |
| Maximum stationary carrier error in modulated decay, A4 | 0.11 cents | 0.11 cents |

- The sustained A4 fast turn reached the −5 cent endpoint at 1400 ms. Both modes achieved three successive outputs within half a cent at 1812 ms. They then stopped publishing tracked pitch for 24 hops, from 1859.5 ms until 2431.5 ms. A separate A4 return with modulated decay gave one tracked frame near 3f in Standard at 1049 ms. Both cases were rechecked with the original baseline pitch-only driver. All 564 post-onset native pitch values and tracking flags matched.
- In clear A4 fine turns the first confirmed positive three-frame phase sequence ended 95 ms after crossing in both modes. Published pitch took 286 ms by the same three-frame rule. In modulated decay these delays were 119 and 381 ms in Standard, and 214 and 405 ms in Strong. E1 never supplied a qualified first-ring pair in the main fine-turn test. No phase claim can be made for those trials.
- Across the 56 paired recording comparisons, 24/28 Standard and 23/28 Strong had valid pairs throughout the late window. Within that subset, medians of per-trial median absolute shift error were 0.22 and 0.23 cents. The fading E2 cello pizzicato had a much larger 15.6–18.4 cent discrepancy. Its unshifted and shifted versions both remained in the right note band. This is a case for further investigation. A late comparison could not be made for Meta G#7 mf in either mode.

The synthetic matrix and the paired recordings serve different purposes. Do not pool the results into one real-instrument success rate.

## Reproduction

Run from this directory in a Linux shell. Use Python 3.12, g++ 14 with C++17 support and NumPy 2.3.5. Recorded turns also need SciPy 1.17.0 and SoundFile 0.14.0. Set APP to the folder containing app/ and AUDIO to the extracted audio folder containing clips.csv and the original 657 v0.0.6 clips, including the selected 14 IDs. Use a fresh output directory.

~~~sh
python3 dynamics.py --app-root "$APP" --out replay
python3 score.py --run replay
python3 phase.py --run replay
python3 gaps.py --app-root "$APP" --out replay
python3 gaptrace.py --app-root "$APP" --run replay
python3 recorded_turns.py --app-root "$APP" --corpus "$AUDIO" --out replay
~~~

The programs that accept --app-root can also take --core-lib PATH to reuse a compatible host archive. The supplied run used the v0.0.6 host archive with SHA-256 abc438c2735ef734a70925116d523c2e1dff104b57ea7cb0a0b1115a73c6fdec. Input blocks contain 256 float samples. Every replay starts with a fresh automatic chromatic tuner, microphone profile, standard response, Standard at −66 dBFS or Strong at −68 dBFS. All levels are direct input without phone gain. Frame times use consumed input samples since estimated onset.

## Controlled inputs

At 48 kHz and A4 = 440 Hz, 5 keys × 4 scenes × 6 pitch paths × 2 modes produce 240 trials. Another 48 use A2 and C6, clear and valley scenes, still and fine paths, both modes, and either 44.1 kHz at A4 = 440 or 48 kHz at A4 = 390 or 490. The additional subset is a paired sensitivity check. Keep the two matrices separate when interpreting aggregates.

The sound follows 500 ms of silence. A phase-continuous harmonic series lasts 3.35 s, with up to seven orders cut below 42% of the sample rate. A 6 ms attack time constant, fundamental amplitude scale 0.18 and order-amplitude exponent −1.2 are fixed. Ground truth is the carrier frequency as a function of input time.

| Scene | Physical model |
|---|---|
| clear | Sustained harmonic series |
| decay | Same signal with exponential decay of 42 dB over its duration |
| valley | Same decay plus 95% depth sinusoidal amplitude modulation at 0.94 Hz, normalized to unit crest. The carrier is unchanged by modulation. |
| strings | Equal-amplitude sums of two harmonic series spaced symmetrically around the moving center at ±0.47 Hz. The reported error is relative to their midpoint. Either real string is a plausible lock, especially at E1. This is a diagnostic of two sources and has no single reference phase. |

| Motion | Time from onset and imposed pitch |
|---|---|
| still | Constant 0 cents |
| slow | −40 to 0 cents from 800 to 2200 ms |
| fast | +25 to −5 cents from 1150 to 1400 ms |
| fine | −2 to +2 cents from 950 to 2150 ms, crosses zero at 1550 ms |
| return | −9 to +4 cents from 900 to 1400 ms, hold until 1650 ms, then return to 0 by 2100 ms |
| boundary | +42 to +58 cents from 1000 to 1800 ms. The correct chromatic target changes at 1400 ms. |

## Reading results

- frames.csv.gz records the published pitch and selected target relative to the starting key, the known trajectory, native first-ring cents relative to its selected target, confidence and phase. A blank field indicates a missing value. Valley flags span ±100 ms around each minimum of the modulation or of the paired fundamentals.
- trials.csv reports acquisition as three consecutive frames within 50 cents of the moving reference during [0, 500) ms. Continuity and maximum absolute errors cover 600 ms through the end. An incorrect tracked pitch is at least 50 cents from the instantaneous reference, even if the output is lagging a turn. Counts of missing outputs are separate. Valley and rest percentages in summary.csv compare tracked frames more than one cent from the reference. For a direct check of spurious movement use the still rows, especially valley/still.
- For moving paths the first correct frame to pass the final ramp midpoint determines the signed midpoint delay. Target switch latency measures the chromatic label change separately. Early crossings are possible. Settling uses the third of three consecutive outputs within 0.5 cents after the ramp. A blank settling time means the condition was never met before the sound ended. Overshoot is the largest positive excess in the final ramp direction among correct post-ramp measurements. Tail continuity within half a cent requires every frame from 2750 ms onward. Timing medians exclude unavailable measurements. Native publication cadence limits timing resolution.
- phase.csv examines the still and fine paths. A pair requires adjacent tracked first-ring outputs with confidence at least 0.48, pitch within 50 cents and equal selected targets. For the fine-turn test, phase velocity is measured from the wrapped adjacent phase difference divided by elapsed time. Velocities here are referred to the starting key. The first run of three positive readings after the ramp begins ends at positive3_ms relative to the physical zero crossing. The off-zero denominator requires absolute input detuning of at least 0.5 cents. Opposite-direction counts require a measured magnitude of at least 0.1 cents with the opposite sign. Missing phase evidence stays unscored. For the general frame table the signed residual is the wrapped phase advance minus the integrated input phase relative to the selected target.
- run.json records the host build and source digests. Each summary row is specific to one sample rate, A4 setting and suppression mode. A phase residual alone cannot measure visual strobe quality.

## A4 follow-up

gaps.csv retests the clear A4 fast turn with a fresh engine for each input. At 440 Hz, 0, 6, 12 and 18 ms of extra silence test alignment at both sample rates. A second group at 48 kHz uses A4 = 439, 441 and 442 Hz with the original alignment. The input follows each reference. All 22 trials, including the two repeated main conditions, show exactly 24 consecutive missing hops after the turn. The gap lasts 571.4 ms at 44.1 kHz and 572.0 ms at 48 kHz. This is a repeatability probe on one harmonic synthesizer.

gaptrace.py instruments temporary copies of three translation units from v0.0.6. It checks that native pitch, selected target, first-ring detection, confidence, phase and cents agree with the saved unmodified run to its recorded precision for both modes. It then saves internal observations for A4 (state 62) between 1000 and 2650 ms. No application file changes.

- In both traces the A4 observation disappears for three consecutive hops at 1811.8, 1835.7 and 1859.5 ms. The phase tracker still reports about 438.72 Hz with confidence 1.0. The observation is already absent at the first checkpoint after analyseMidrange. See [the seed and fitting trace](INITIAL.md) for the rejection within this stage.
- The third empty hop switches to unvoiced. The 438.73 Hz candidate returns at 1883.3 ms. For all 23 subsequent missing hops, the correct candidate is valid, the release-tail guard is active and the observation contribution is −1.60. At 2431.5 ms the guard expires, the contribution rises to +3.40 and tracking resumes.
- A future change should test both the initial loss of evidence and same-note reacquisition during the 24-hop guard in mono/tracker.cpp. Recheck stale remnants and two-string beats before changing the guard across the entire register.

## Paired recorded turns

Fourteen original clips cover bowed and plucked strings, woodwinds, brass and pianos at native sample rates. Each filtered control is compared with both a +15 and a −15 cent ramp from 450 to 700 ms, held to 1150 ms. The control and variants share a centered 193-tap low-pass filter and a 16× polyphase interpolation stage. Cubic interpolation at the integrated speed curve supplies phase-continuous samples. The driver asserts identical output before the warp begins. This method changes time structure as well as pitch. It does not simulate string tension.

The 56 comparisons in recorded.csv use 84 native replays. Valid pairs require both outputs to be tracked and less than 50 cents from their nominal unshifted and shifted labels respectively. Compare the difference in published pitch at matching output times against the imposed shift. Late statistics use 950 to 1150 ms and exclude invalid pairs. Fast decay, vibrato, fading below the input gate and shifts in the recording's timing can affect residuals. These are relative responses with no claim of sub-cent acoustic ground truth. recorded-frames.csv retains the matched traces from 400 ms onward.
