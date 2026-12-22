# MONO recorded movements and field performances

## Reproduce two full host replays

Run on Linux with the reference GCC 14 toolchain, Python, NumPy, SciPy and SoundFile. FFmpeg is required for decoding. Start in the Dev kit root. Supply three unmodified Android source folders (dev1, dev2 and dev3), the expanded RealAudio bank and the three original private videos. Use a new work folder. The conditional checks rely on Python assertions.

```bash
export DEV1_APP BASE_APP FINAL_APP AUDIO RECORDINGS
export SCRATCH="$(mktemp -d)" JOBS=2 PYTHONDONTWRITEBYTECODE=1
export DEV1_CORE="$SCRATCH/build1/core.a"
export BASE_CORE="$SCRATCH/build2/core.a"
export FINAL_CORE="$SCRATCH/build3/core.a"
export FIELD_PCM="$SCRATCH/pcm"
python3 tests/range/native.py --app-root "$DEV1_APP" --out "$SCRATCH/build1"
python3 tests/range/native.py --app-root "$BASE_APP" --out "$SCRATCH/build2"
python3 tests/range/native.py --app-root "$FINAL_APP" --out "$SCRATCH/build3"
python3 tests/release17/field/decode.py "$RECORDINGS" "$FIELD_PCM"
bash tests/v0.1.1-dev3/motion/replay.sh
```

The stages are `dev2 dev2-observer dev3 dev3-observer compare`. They can run separately, in that order. Each main capture runs every native input in [the previous protocol](../../v0.1.1-dev2/motion/README.md) from sample zero. Dev1 is needed to inspect changes to the original controls. Keep the historical development rerun and refresh procedures outside this comparison. All PCM, generated signals, binaries and full captures remain in scratch.

The separate pilot command below replays only the 29 long and off-grid streams that had a published pitch change in dev2. It prints the scores of streams that differ from dev2. It cannot catch newly active inputs. Use the full replay for any final comparison.

```bash
python3 tests/v0.1.1-dev3/motion/preview.py --app "$FINAL_APP" --audio "$AUDIO" --core "$FINAL_CORE"
```

## Reading the output

The primary reports are in `$SCRATCH/paired`. In each main replay folder, `reports` keeps the original comparator's legacy column names. The complete historical comparator is run again in a temporary read-only input layout to compare the two new captures, including field guards. It requires exact reproduction of the archived dev2 changed-stream list, score changes and aggregate measurements. It also verifies that the fixed and own unturned dev2 reference scores agree before using their common baseline. The current dev3 candidate has separate frozen and own controls. A separate set of files with the `dev1-` prefix preserves the direct comparison of dev3 to dev1.

| Tables | Contents |
|---|---|
| identity, changed-streams | Per-panel stream identities and all output digest changes. The field manifest includes build identity. Compare its verified stream digests independently of metadata. |
| overview, paired, groups, changes | Aggregate and per-key numerical comparisons. A dropped event stays visible even when the time distribution improves. |
| stops, stop-groups, stop-trials, stop-changes | Endpoint and post-arrival metrics by movement, source file, family, range, direction, size, starting offset, rate, alignment, profile and other available groupings. Each build has one row per movement in the compressed trials file. Changed trials retain both rows. |
| actions, stop-frames, piano-e3, stop-view | Verified host observer entries for changed historical streams, local pitch and guide detail, and the Iowa E3 quick descent across profiles. |
| earlier, earlier-trials, extensions, extensions-trials | Fresh earlier movement tests for three right-censored recordings and two separate follow-up experiments. |
| field-streams, guards, shifts, plateau | Original recordings, field protections, label sensitivity and plateau tests. |
| chromaharp, chromaharp-partials, chromaharp-frames, chromaharp-trials | Detailed original outputs, grid targets, common-order movement and acoustic coverage on turns 19 and 20. |

## Endpoint and departure rules

- Long movements retain the historical reference chosen before dev1. The reference is the clock-matched unturned stream with the same amplitude notch where applicable. The generated panel has an exact oscillator trajectory. Off-grid uses the frozen dev1 unturned controls. Separate `fixed` and `own` results use the original runner's masks. Every strict, one-cent and five-cent hold, arrival, departure, valid count and blank count in the new analysis is checked against the legacy driver.
- The endpoint is 100 through 600 ms after the programmed stop for long trials, 100 to under 475 ms for regular off-grid, and 100 to under 200 ms for late off-grid. Strict tolerance is one quarter of the programmed displacement up to one cent. Holding requires at least 90% of the scheduled endpoint callbacks and the final three inside tolerance. A suffix is an uninterrupted run ending at the final scheduled callback. Its confirmation time is the third observation of that run. Missing readings break the run. Timing statistics include only observed events.
- Historical long arrival and follow-up use the endpoint. Historical off-grid arrival and follow-up use every callback from stop to trace end. The original off-grid loss includes three consecutive failures of any kind, including missing observations. The additional `departed` measure requires three consecutive valid misses for both panels. A high or low departure requires three consecutive valid misses on that side. Opposite directions can occur in one trial.
- `eligible` is the original dry-reference support flag. The paired-arrival subset requires a measured arrival in both builds. The paired-follow-up subset additionally requires at least one run of three usable observations after each build's arrival. The duration fields count valid misses multiplied by the native callback interval. They estimate occupied sample time and exclude missing callbacks. Overshoot is positive in the direction of the final programmed movement. Undershoot is its opposite, recorded as a positive magnitude. A zero peak means no observed excursion in that direction. Blank peaks indicate no usable readings.
- The independent guide estimates harmonic agreement on the original excerpt before time warping. It uses the historical long-panel estimator, also applied to the off-grid excerpt after the original anti-alias filter. It requires two agreeing orders and does not interpolate through missing observations. The source clock includes transposition and the imposed movement. The independent estimates are approximate, especially near attacks, natural pitch changes and amplitude minima. The source columns report their own support. The `common` columns require both builds and both guides at the same callback. All accuracy comparisons retain missing and off-band counts separately. Scores use full precision before display rounding.

## Correction and release checks

The temporary observer is built from the corresponding source and archive. On each changed movement stream, its complete public output must match the direct capture digest. Action 1 is entry, 2 continuation, 3 a bridge, 4 re-entry and 5 an independently confirmed oscillating line. The selected historical streams are identified by exact output differences from dev1. A missing change gives no evidence about an internal branch that left the public output identical. The primary scoring path never uses the instrumented output.

The earlier tests use the available 1.2-second source excerpts. The supplied bank has no longer originals for the organ, recorder or clarinet. The generator checks the unturned prefix against the original renderer. It uses the remaining available source duration with a 192-sample edge guard, preserving the recording, rates, reference, off-grid position, movement amount, shape and duration. The imposed movement starts 30 or 90 ms after onset. Each setting uses all three profiles and nine alignments. The original profile and alignment are separately identified. These are distinct experiments, with correlated repeated observations. No audio is looped or extended synthetically.

Post-stop coverage starts on the first callback at or after the imposed stop. Post-release coverage starts on the first callback after the last observed applied correction. A release needs at least 500 ms between the first and last contiguous usable observations with the same target and a paired dry control. A shorter or interrupted record remains censored. If the correction was never applied, the run is inactive. Neither contributes a recoil score. A recoil requires both a return toward the pre-correction output and increased absolute paired error over the stated threshold on the same callback within the first half-second of follow-up. The original three censored traces remain unscored.

The first earlier schedule left the organ corrections censored and the clarinet inactive. The supplementary tests in `extensions` preserve those initial results. The organ uses the same 30 and 90 ms starts, all nine alignments, and Pro Standard and Pro Strong. To gain follow-up time the render uses A4 = 390 Hz with a 50.3-cent offset, and repeats that setting four semitones lower. The source is transposed together with the grid in the first condition. The extra transposition changes the relationship to the grid in the second. This is an altered physical pitch and timbre. The clarinet keeps its original speed and Pro Strong setting, moves at 180, 270, 360 and 450 ms and covers all nine alignments. These 108 exploratory repeats have their own denominators. In both earlier and extended tables the original-profile-and-alignment flag identifies the original mode and pad only.

## Original field audio

All three field performances run under Pro Standard, Pro Strong and Basic Strong at nine input offsets. The historical endpoint and label-sensitivity tests are retained. Two additional detailed analyses use the original clock mapping and 150 ms output anchors at the nine independent start and end placements. Spectra are recomputed from the verified PCM and checked against the archived order observations. Only orders supported at both ends can contribute a movement estimate. The historic agreement rule is unchanged. A lack of consensus leaves displacement error blank.

The diagnostic separates the change in median target frequency from the change in median output frequency. Their difference is the change in reported pitch offset relative to the target. Transitions require adjacent voiced frames and a changed target within the annotated interval. Timing is relative to the annotated crossing. The separate historical label score and raw frame tables preserve uncertain labels and reveal gaps. Repeated modes and starts do not establish independent musical evidence. The portable host captures do not measure the phone microphone, graphics or user-visible latency.
