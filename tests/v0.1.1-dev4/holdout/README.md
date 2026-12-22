# Recorded movements with half-, one- and two-second follow-up

[Results](../../../validation/v0.1.1-dev4/holdout/README.md) · [Earlier protocol](../../v0.1.1-dev3/holdout/README.md)

## Replay

Run from this directory on Linux with GCC 14, Python 3.11+, NumPy, SciPy and SoundFile or the bundled libsndfile wrapper. Run Python with assertions enabled. Use the pre-existing RealAudio bank and both unmodified Android app source trees. Set `AUDIO` to the folder with `catalog.csv` and `sources.csv`. Set `BASE_APP` and `FINAL_APP` to the dev3 and dev4 project roots. Each portable archive must match its own app headers.

```bash
export BASE_APP FINAL_APP AUDIO
export SCRATCH="$(mktemp -d)"
export BASE_CORE="$SCRATCH/native3/core.a"
export FINAL_CORE="$SCRATCH/native4/core.a"
python3 ../../range/native.py --app-root "$BASE_APP" --out "$SCRATCH/native3"
python3 ../../range/native.py --app-root "$FINAL_APP" --out "$SCRATCH/native4"
bash replay.sh
```

Individual stages are `baseline3`, `confirm3`, `baseline4`, `confirm4`, `compare` and `historical`. The four capture stages write only under the scratch folder. `compare` requires all four. `historical` independently rebuilds the stored dev3 observations and captures dev4 directly. An optional JOBS setting affects only the historical capture. Comparison tables are under the scratch export folder. Each new panel also retains the full-precision callback arrays locally in scratch. Raw PCM is temporary. To verify the published tables alone, run the following command with the same Python dependencies.

```bash
python3 audit.py ../../../validation/v0.1.1-dev4/holdout
```

## Source selection

The two plans each include four distinct recordings from each of eight families. Each recording contributes one acoustic treatment in three microphone profiles. The two plans share no upstream or excerpt digests. The generator rejects flagged and short recordings, prefers sources outside 547 upstream files from seven earlier manifests and favors usable registers and varied instruments. There is no engine-output ranking. Each plan has two organ and four free-reed recordings that already appeared in the selected earlier manifests. These families do not have enough unused recordings. Other sources may have appeared in the large natural bank.

The baseline panel was scored on dev3 during development. The confirmation plan was generated at the same time. Both engines' confirmation outputs were reserved until the first candidate freeze. No input was optimized on a measured failure from these two plans. A fresh waveform can use an existing recording.

Each plan assigns all 16 signed movements twice. Magnitudes are 0.25, 0.5, 1, 2, 3, 5, 10 and 20 cents. References include 390, 440, 442, 490 and fractions between 390 and 490 Hz. Physical frequency is independent of A4. We vary native rate between 44.1 and 48 kHz and rotate through nine alignments. Parameters covary by design. The setup is unsuitable for isolating a sample-rate or reference effect.

## Signal construction

Each row produces four fresh streams per profile. The reference driver applies the historical 256-sample microphone pre-gain model to single-channel PCM attenuated by 42 dB. The profiles are Pro Standard, Pro Strong and Basic Strong. They share each rendered waveform. Each trial uses a new native engine.

- **Dry** uses constant-speed playback. Intrinsic source pitch variations and decay remain.
- **Turn** adds a half-cosine movement lasting 126–230 ms. The destination is then held.
- **Shaped** applies one of two treatments without a turn. In the cycle treatment, frequency oscillates at 1.8–2.69 Hz around the source, with a depth of 11–21 cents. At the scheduled start of adjustment, the modulation stops at its current displacement. In the dip treatment, a smooth 248 ms amplitude notch reaches its minimum 52 ms before, at, or 44 ms after the end of adjustment. This isolates envelope effects. True interference mixtures have separate tests.
- **Shaped turn** applies the same movement as turn to the matching shaped control. Phase is continuous through release. Velocity can change abruptly.

The render uses a 193-tap low-pass, 8× polyphase upsampling, cubic interpolation and an integrated speed trajectory. Clip SHA-256, rendered input digests, exact callback times, trajectory arrays, clock mappings and independent estimates are verified across builds. Before the first modified audio block the two related outputs must agree. The generator asserts sufficient real samples for every interpolation. No looping, padding after decay, or synthesized note extension is used.

| Follow-up | Nominal playback speed | Stop after onset | Shaped control | Sources per panel |
|---|---:|---:|---|---:|
| 0.5 s | 1.000× | 455 ms | Cycle | 8 |
| 0.5 s | 0.962× | 475 ms | Dip | 8 |
| 1.0 s | 0.554× | 750 ms | Dip | 8 |
| 2.0 s | 0.318× | 1,345 ms | Cycle | 8 |

Playback speed includes an extra random offset within ±53.7 cents. Slower playback allows longer observation from the 1.2-second bank. It lowers pitch and lengthens the source envelope. Long follow-up is a transposed stress test. It does not reproduce unmodified real-time decay. Short excerpts may not contain enough cycles to activate periodic tracking.

## Scoring

The denominator includes all scheduled callbacks from 100 ms after the stop through the indicated follow-up. The longer rows also contribute to shorter windows. Do not add the windows. Time is measured at the native host callback.

The fixed guide maps each dev3 control to the turned source clock, then adds the known displacement. The own guide repeats that operation with each engine's control. The independent partial guide measures the unwarped source with the existing local harmonic-peak estimator, evaluates it at the rendered source clock and adds the imposed modulation and turn. A missing spectral estimate stays missing. The imposed displacement is exact, but the underlying instantaneous acoustic pitch remains uncertain. A control passing within five cents on a tiny adjustment does not establish that the adjustment was tracked.

- A pair needs finite pitch and reference with residual at most 50 cents. Missing output, unsupported reference and larger finite differences are recorded separately. The first two counts may overlap. The per-trial table also preserves untrimmed absolute-error sums.
- Strict tolerance is one quarter of the imposed turn, capped at one cent. Arrival is the third consecutive paired hit. Follow-up eligibility needs three consecutive usable observations after arrival. Departure needs three consecutive paired misses. Missing readings are never treated as evidence of motion.
- A hold needs 90% of scheduled observations and all last three within tolerance. Strict, one-cent and five-cent masks are separate. A long interval can contain both a departure and a successful hold.
- In the new summaries, gained and lost mean the indicator appeared or disappeared. A gained departure is a regression. In the historical comparison, gain and loss follow the original outcome-oriented rule.

## Historical comparison

The 2,646-stream replay reuses the dev3 generator and scorer. The archived dev2 callback arrays plus every stored dev3 delta reconstruct the baseline. The development check compared those arrays against the retained direct dev3 capture and verified all 2,646 stream digests. No input audio is required to restore dev3. The dev4 capture uses the original bank again. The dev3 dry guide is fixed for the paired scores. The original occupancy, timing, mixture-span and center tests remain unchanged. A separate optional pilot in `prior.py` restricts feedback during development to the 18 previously affected streams. The old schema appends the build digit directly to names that already contain numbers. For example, `hold53` counts five-cent holds in dev3 and `hold54` counts those in dev4.

## Early movement and direction

The release tables are a supplemental analysis of the same calls. They were added after the source freeze and before reviewing any new confirmation output. On each moving trial they score the first completion of three consecutive readings on the correct side of the signed half-displacement. The clock starts at the imposed midpoint and runs through the first half-second after the stop. A quarter-cent motion therefore needs a 0.125-cent crossing. A stationary reading matching its control fails this directional test. The check assumes an accurate unturned guide, so divergence in the guide can still count.

The shared mean absolute error uses the same pair mask in the window from 120 ms before the stop through just before 125 ms after it. We count steps larger than five cents in the opposite direction to the scheduled adjustment, and absolute step errors greater than five cents. These two step counts use adjacent supported readings from movement start through the first half-second after the stop. Changes of target between builds, gaps and unsupported readings stay visible in the stream and outcome tables.

## First candidate and final candidate

The first dev4 candidate used at most five follow-up hops. A separate probe found an abrupt handoff. The final candidate can use up to three further observations under tighter stability checks. Both candidates were replayed from scratch on all 3,414 historical, baseline and confirmation streams. The original confirmation had already been evaluated before the second freeze and serves as a regression check for it.

`freeze.py` compares all source clocks, rendered input digests, stream keys, target values, pitch and support fields. `freeze.csv` also records an ordered digest per panel. Each line of the hashed UTF-8 text contains the key, profile, path and raw callback digest separated by tab characters and ending in a single LF. For a comparison, pass the separate scratch roots used for each candidate to `freeze.py`. Each must contain `old/dev4`, `baseline/dev4` and `confirm/dev4`.

## Additional confirmation after the second freeze

The new plateau panel uses a fresh waveform pair for one recording from each family. It probes an oscillating tone that stops changing at a nonzero displacement. It does not include an added peg turn. The existing two movement panels already include both dry controls and turns.

The source selection excludes recordings from the two new movement plans and tries to avoid the original historical panel. Only the free reed shares a historical recording. Eligible clips are unflagged, at least 1.198 s long after onset, originally MIDI 79–102 and within 25 cents of the nominal pitch in the bank. Among the eligible clips in each family, the selection maximizes the smaller of two measurements, the lower quintile amplitude of 1f and three times the lower quintile amplitude of 2f. Each estimate uses eleven 98 ms Hann windows 115–1,035 ms after onset. This intentionally favors a stable played tone with two audible partials. The generator consults no tracker output. Source recordings can occur in other bank tests.

Playback at 0.52–0.55× lengthens the available note. The interpolator and anti-alias filter are shared with the movement tests. A sinusoid at 1.93–2.45 Hz with 15.5–18 cents of modulation reaches its final phase at 1.285–1.307 seconds. The displacement then remains fixed. A separately rendered dry control uses the same playback speed. Each signal uses all three microphone profiles. The original waveform, natural drift, timbre and decay all slow down. This is an imposed trajectory on recorded sound.

The endpoint table uses the pre-existing held-pitch score from 100 to 600 ms after the imposed stop. The strict band is ±1 cent. The four timing bins cover the final 400 ms of oscillation, the first 125 ms after the stop, the next 175 ms and 300 to 600 ms. Each starts at its lower bound and excludes its upper bound. An adjacent pair must fall entirely inside one bin. The 125–300 ms span brackets likely handoffs, but the detector runs at its own cadence. No internal transition is inferred solely from that clock.

`jumps5` counts adjacent pitch moves over five cents. `step5` counts changes in error over five cents. Both require two supported readings. `peak` and `peak_step` give the respective maxima. The MAE denominator uses common support across all three engines. Analyses retain separate dry-control and independent spectral guides. The NPZ archive carries no raw audio. In each array rows 0–3 hold callback time, source clock, modulation and approximate partial estimate. The next three groups of four hold pitch in cents relative to nominal playback pitch, target in Hz, clarity and RMS for dev3, the first candidate and final dev4 respectively.

## Optional replay of the three-build comparison

After the standard two-build replay, create a temporary copy of the final project and apply the archived [five-hop diff](../../../validation/v0.1.1-dev4/pilots/five.diff) only to that copy. The following commands assume the shell exports and working directory from the first section.

```bash
export FIRST_APP="$SCRATCH/five"
export FIRST_CORE="$SCRATCH/native5/core.a"
cp -R "$FINAL_APP" "$FIRST_APP"
patch -p1 -d "$FIRST_APP/app/src/main/cpp" < ../../../validation/v0.1.1-dev4/pilots/five.diff
python3 ../../range/native.py --app-root "$FIRST_APP" --out "$SCRATCH/native5"
bash extra.sh
```

For only the eight additional recordings, run `bash extra.sh plateau` at the last step. The full script also compares the historical and two original panels between candidates. To regenerate the roster by the independent source selection, use `python3 plateau.py --audio "$AUDIO" --out "$SCRATCH/selected" --plan-only`. The replay uses the archived roster with digest verification to avoid variation in floating-point preprocessing.

To rescore the eight recordings without rebuilding, run `python3 audit.py ../../../validation/v0.1.1-dev4/holdout`. This checks the previous captures, verifies both ordered candidate digests and scores the archived plateau callback arrays again in a temporary directory. The additional panel is scored separately because the trial lengths and support criteria differ from the earlier 384 movements.
