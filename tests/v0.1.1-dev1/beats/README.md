# Native MONO tests with independently detuned strings

This suite exercises beats during pitch changes. All 880 rendered inputs are synthetic. The 44 seeds vary pitch, direction, reference, timing, balance and sample rate. They are reused across 20 paired scenarios, each replayed with three microphone profiles. The 2,640 streams share conditions and should stay separate from tests on recordings.

## Reproduction

Use a Linux host with GCC 14, Python 3, NumPy and SciPy. Set APP to the Android project and run from the Dev root. The included libsndfile wrapper supports importing the historical test helpers. No recording or network access is needed. An existing core built from the same Android sources with tests/range/native.py can also be used.

~~~sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/tests/release18/prestudy/utils"
T=tests/v0.1.1-dev1/beats
V=validation/v0.1.1-dev1/beats
W="$(mktemp -d)"
python3 tests/range/native.py --app-root "$APP" --out "$W/core"
python3 "$T/render.py" --app "$APP" --core "$W/core/core.a" --out "$W/result" --jobs 2
python3 "$T/score.py" "$W/result"
python3 "$T/verify.py" "$W/result"
python3 "$T/compare.py" "$V" "$W/result" "$W/difference.csv"
~~~

For a standalone check run `python3 tests/v0.1.1-dev1/beats/verify.py validation/v0.1.1-dev1/beats`. This regenerates every PCM digest, checks the archived native text fingerprints from the lossless binary trace, tests the endpoint logic, and reproduces all score tables in temporary storage. A fresh native render is required to exercise new code. Exact fingerprints may depend on toolchain, math library and NumPy versions.

## Design

The host driver uses the archived release16/motion/composite.py helper. It constructs a new MONO tuner for each input. It sends 256-sample float blocks directly to the microphone profile without Android gain, phone acoustics, UI timing, presets or manual lock. Pro Standard and Pro Strong use −66 dBFS. Basic Strong uses −68 dBFS. The rate is 44.1 or 48 kHz. A4 spans 390–490 Hz with eight distinct settings. Inputs include offsets close to either side of a semitone boundary and multiple onset alignments.

The waveform integrates each oscillator's instantaneous frequency separately. Partials 1–6 have order-dependent decay with a ceiling of 42% of sample rate. The starting frequencies are equally spaced in hertz about a center frequency. Adjacent separation ranges up to 6.2 Hz and is limited to 1.4% of the center to keep bass pairs close. The strings have equal weights, unequal weights or unequal decay. Fundamental phases are aligned for cancellation at 610, 760 or 910 ms after sound onset. In equal-weight conditions the fundamental cancels at the designated sample. In other conditions the manifest records the residual coherent fraction in `depth`. The complete waveform can retain upper partials at cancellation. The anchors describe the imposed phase relation, without assuming that every total-amplitude minimum occurs at that sample.

| Strings | Cases per seed | Paths |
|---|---:|---|
| 1 | 3 | Fixed, coordinated turn and reversal |
| 2 | 11 | Fixed and coordinated turns at all three anchors, reversal ending at the last anchor, one moving at either end, diverging and converging pair |
| 3 | 6 | Fixed and coordinated turns with the middle and last anchors, reversal and one moving with the last anchor |

Coordinated turns apply identical cents travel to each string. Signed distances cover 0.5, 1, 2, 3, 5, 10, 20, 35, 50, 75 and 100 cents. The main ramp goes from 610 to 910 ms. Reversals reach the opposite offset by 420 ms, wait until 610 ms, then traverse twice the signed distance. A one-moving case shifts just one outside partner. The diverging and converging cases scale the spacing about a fixed center to 200% and 15%. Conditions for size, rate and seed are partially coupled. Only compare matched cells when attributing changes to engine revisions.

## Output and interpretation

- `identity.json` records the compiled core, probe source, rendering code and NumPy version. `manifest.csv` gives input and native trace digests. `frames.f64.gz` contains rows of 30 little-endian doubles per native observation in manifest order. The six leading values are sample count, tracked, Hz, target Hz, RMS dBFS and clarity. Each of the four six-value ring groups contains tracked, Hz, cents, amplitude, confidence and phase radians.
- `trials.csv` and `summary.csv` score every output hop using the input-sample clock. The observation interval is 610–1510 ms. The end interval is 100–600 ms after ramp end. Missing output remains in these denominators. The three consecutive observations required for `pre_lock` must be within the simultaneous frequency span plus 50 cents during 200–610 ms. The anchor interval extends 48 ms on each side of its designated sample.
- `outside5` and `outside50` count voiced readings beyond the lowest or highest actual component by over 5 or 50 cents. `outside5_run` counts trials with three consecutive such observations at the tighter tolerance. These excursions include lag during motion. `near_any5` requires a reading near at least one actual component. The wider envelope permits positions between components. `step5` counts absolute changes over five cents between adjacent voiced frames near the components, including genuine motion in moving cases. `signed_step_back` is the subset going against the final motion.
- `solo` includes 132 stationary controls. Only the 264 moving solo cases have single-source physical pitch truth. For `together`, the imposed shift is known but a single acoustic pitch is ambiguous. Use the arithmetic center in Hz as a diagnostic guide and report it separately. Paired scores subtract the deviation of a fixed control with the same seed, number of strings, anchor and mode at the same sample. The phase relationship can evolve differently outside the anchor. Paired observations require both estimates within 50 cents of their respective centers, keeping the full denominator. `stationary` and `ambiguous` have no required single target. The latter includes one moving or changing spacing.
- `strict` requires at least 90% of the end interval including the last three observations within the smaller of one cent and a quarter of the final signed offset. `hold1` and `hold5` use fixed thresholds. `envelope_held5` uses the component span plus five cents. `hit` requires only three consecutive strict hits. `exit` means three consecutive misses, including gaps, after a hit. `mid_ms` measures time from the final ramp start to the third consecutive midpoint crossing within the span plus 50 cents. A reversal requires prior evidence of the opposite direction. `settle_ms` measures time from stop to the third strict hit. Report counts alongside conditional p50 and p90. `compare.py` computes paired time differences on shared arrivals only. Counts labeled up and down refer to numerical movement.
- `strobe.csv` and `strobe-summary.csv` report valid native harmonic pairs during the end interval, excluding target changes. Phase residual is the absolute wrapped difference between the phase increment and 2π times current frequency deviation from the ring target times elapsed time. `gt90` counts residuals above π/2. This flags internal discontinuities for investigation. Interference, rapid movement, sparse coverage and phase wrapping affect interpretation. These values do not measure the rendered Android display.

Counts within a grouping can be combined. Groupings overlap each other. Use per-seed outcomes to avoid treating repeated modes as independent evidence.

### Stable-control check for stationary beat phases

`stationary.csv` separately measures non-moving pairs and triplets near the imposed cancellation sample. `aligned` requires three consecutive prior hits, 230–70 ms before that sample, for the detuned group inside its span plus 5 cents and the fixed solo control within 5 cents. `eligible` further requires uninterrupted solo agreement from 70 ms before to 240 ms after the scheduled cancellation. `new_out_run` and `new_blank_run` count eligible groups with three consecutive outside-span readings or three consecutive gaps in that interval. This stable-control subset filters out pre-existing solo problems and failed acquisition. Keep the unconditional stationary rows and the eligibility denominator alongside the subset. Eligibility can change with the engine and should be intersected by index before comparing versions.
