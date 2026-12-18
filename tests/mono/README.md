# MONO regression and diagnostic tests

From the development kit root, run `python3 tests/verify.py --daily-only`. This builds the companion Android project's portable C++17 core, runs 36 transitions and scores 315 independent synthetic inputs. Of those 315 inputs, 259 have acceptance criteria and 56 are diagnostic. The verifier continues with independent groups after a failed check and returns a nonzero exit code for any failed group.

For v0.0.7 the verifier also runs `limits.cpp` and writes `limits.csv`. The 24 checks cover native lock and preset configuration, out-of-range rejection, unchanged POLY limits and guide-tone output at both 44.1 and 48 kHz. They use C0 at A4 = 390 Hz and C8 at A4 = 490 Hz. The guide test measures the rendered signal 55 cents beyond each outer note. These are configuration and synthesis checks, separate from pitch acquisition and historical suite totals.

To run the same new checks against an older release, supply that version's header directory and matching static library. Failures are expected where an older version lacks extended range support.

```sh
cpp=../InstrumentTuner110_Android/app/src/main/cpp
g++ -std=c++17 -O3 -Wall -Wextra -Werror -I"$cpp" tests/mono/limits.cpp \
  build/host/libtuner110_core.a -pthread -o build/host/limits
build/host/limits > build/host/limits.csv
```

To reuse a compatible archive, pass `--core-lib build/host/libtuner110_core.a` to the verifier or run the daily matrix directly. Rebuild the archive after changing the source.

```sh
python3 tests/mono/run.py --app-root ../InstrumentTuner110_Android \
  --core-lib build/host/libtuner110_core.a \
  --csv build/mono/trials.csv --frames build/mono/frames.csv
```

`--csv` and `--frames` are optional and replace files at the paths given. Select a compiler with `--cxx` or `CXX`. A failed guarded trial returns status 1. Errors in compilation, execution or scoring also return nonzero.

## Reading the measurements

Each trial starts with a fresh automatic chromatic MONO instance, A4 = 440 Hz, standard response and one of three input profiles. The Standard and Strong microphone thresholds are −66 and −68 dBFS respectively. Pickup uses Standard at −66 dBFS. Time starts at the onset and uses `Frame.inputSamples` at publication. It excludes microphone and display latency.

- `noHit` counts trials with no correct frame. `hadErr` counts trials with any wrong frame. A trial can contribute to both.
- `correct`, `missing` and `wrong` count all frames after onset. Missing includes acquisition and decay. The `window_*` fields restrict the counts to the scoring interval.
- The tolerance is ±50 cents for `weak_start`, `quiet_room` and `parallel`, and ±35 cents otherwise. `down_oct`, `down_2oct` and `up_oct` classify errors near −1,200, −2,400 and +1,200 cents. Other errors are grouped under `other`.
- `first_ms` records the first tracked output, including an incorrect one. `first_correct_ms` records the first correct pitch. Blank cells indicate an unavailable or inapplicable measurement. Latency summaries exclude trials without a correct frame.
- `peak_abs_c` and `upper_median_abs_c` describe absolute cents error on tracked frames in the scoring window. For an even sample count, the latter uses the higher of the two middle values. `settled_after_turn_ms` measures time after the ramp ends until three consecutive frames are within ±0.5 cents.

## Guarded inputs

All rows require the first correct frame by the deadline and at least the specified consecutive run. Wrong tracked notes after onset fail the trial, except during pickup C0 acquisition. Where a later scoring window exists, every frame in it must be correct.

| Group | Trials | Deadline | Run | Stimulus and additional checks |
|---|---:|---:|---:|---|
| `weak_start` | 200 | 150 ms | 3 | C6–C8, 25 semitones, 44.1 and 48 kHz, two modes and 500 or 511 ms of zero input. A 250 ms note with amplitude scale 0.002, a 150 ms fundamental decay and weaker partials near 2f and 3f. |
| `quiet_room` | 12 | 150 ms | 3 | C6, G♯6 and G♯7 with continuous seeded noise at peak scale 0.0001. |
| `boundary` | 18 | 150 ms | 6 | Damped sinusoids at 1,149, 1,150, 1,151, 1,152, 1,155, 1,157, 1,159, 1,160 and 1,161 Hz. |
| `lower_root` and `upper_root` | 4 | 150 ms | 6 | G♯5 dominated by its second partial and G♯6 dominated by its fundamental. |
| `phase` and `phase_motion` | 12 | 200 ms | 25 | A4 stationary and ±3 cents at both rates. At least 25 valid adjacent phase pairs over 600–1,400 ms. Maximum stationary step 0.01 rad and maximum moving residual 0.03 rad. |
| `hold` and `turn` | 4 | 200 ms | 30 | A2 partials 1–7 with 95% amplitude modulation at 0.94 Hz. Stationary peak error ≤0.20 cents over 450–2,200 ms. For a −3-cent turn from 1,000 to 1,150 ms, upper median error ≤0.35 cents over 1,350–1,650 ms and three settled frames by the end. |
| `subbass` | 3 | 500 ms | 25 | C0 with only partials 5–10. Score sustain over 600–1,400 ms. Pickup attack errors remain visible in the CSV. |
| `bass_control` | 6 | 220 ms | 25 | C2 fundamental only or partials 2–3 only. Score sustain over 600–1,400 ms. |

Phase tests use consecutive correct frames whose tracked first partial has confidence of at least 0.48. The expected phase step is `2π × (input Hz − 440) × elapsed seconds`. The detuned cases detect a constant phase output that would pass a stationary check.

## Diagnostic inputs

| Groups | Trials | What changes |
|---|---:|---|
| `parallel` and `mixed` | 12 | A weaker G♯5 under G♯6 or G♯7, or additional low partials entering with G♯6 or 80 ms later. The intended high note can be acoustically ambiguous. |
| `thump` and `knock` | 24 | A 134 Hz impact with or without 830.61 or 932.33 Hz energy. These tests alone emulate the v0.0.5 pre-gain model in 256-sample blocks. |
| `sparse_hold` and `sparse_turn` | 6 | A2 with two partials, stationary or −3 cents, and A3 moving +3 cents. |
| `two_strings` | 2 | Fundamentals at 109.53 and 110.47 Hz with second partials. The reference is their 110 Hz midpoint. |
| `sparse_bass` | 12 | E1 with partials 1, 1–2 or 2–3, and C2 with partials 1–2 across all three input profiles. |

## Direct high-note transitions

`transitions.cpp` switches from 600 ms of A4 to C7, G♯7 or C8 at 1×, 4× or 10× amplitude, across both rates and microphone profiles. At least four A4 frames must occur in the final 150 ms before the transition. The new pitch must be within ±35 cents by 85 ms and appear for at least nine frames in the next 300 ms. Other tracked pitches and a return to A4 after the first correct new note fail the case. See `transitions.csv` for the 36 measurements.
