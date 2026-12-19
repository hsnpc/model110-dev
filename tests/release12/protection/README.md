# MONO protection replay for v0.0.12

[Results](../../../validation/v012/protection/README.md) · [Numerical comparison](../../../validation/v012/protection/summary.json)

The suite measures whether a change in note selection also changes pitch tracking during a turn, beat-trough behavior, output settings or older recordings. It pairs v0.0.11 and v0.0.12 at identical sample times. The kalimba recording and the three later piano and chromaharp recordings have separate panels.

## Review from the archive

Run in the Dev root with Python 3.11 or later. This rebuilds the compact report from numerical tables, checks the four decompressed reference traces and compares the logged band outputs. No audio or Android SDK is required.

~~~sh
python3 tests/release12/protection/report.py validation/v012/protection > /tmp/protection12.json
cmp /tmp/protection12.json validation/v012/protection/summary.json
~~~

## Native replay

Use Linux with g++, GNU ar, Python, NumPy, SciPy and SoundFile. Retain the frozen generator versions. Set OLD_APP to the v0.0.11 source root and APP to v0.0.12. Set AUDIO to the separate InstrumentTuner110_RealAudio corpus. PCM contains the six earlier float32 files and PCM89 contains 89.f32. PCM94 points to 94.f32 itself. See the [first six recordings](../../motion9/field/README.md), [clip 89](../../release10/field/README.md) and [clip 94](../../release11/field/README.md) for decoding. All PCM and scratch directories stay outside both release archives.

~~~sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
LAB="$(mktemp -d)"
python3 tests/range/native.py --app-root "$OLD_APP" --out "$LAB/bin011"
python3 tests/range/native.py --app-root "$APP" --out "$LAB/bin012"
python3 tests/release12/protection/run.py \
  --old-app "$OLD_APP" --old-build "$LAB/bin011" --app "$APP" --build "$LAB/bin012" \
  --audio "$AUDIO" --pcm "$PCM" --pcm89 "$PCM89" --pcm94 "$PCM94" \
  --jobs 3 --work "$LAB/work" --out "$LAB/results"
~~~

The original host build used GNU g++ 14.2.0 and NumPy 2.3.5. Different compiler or numerical library versions may yield different hashes. The runner checks the frozen v0.0.11 native archive, player and source inventory. A fresh replay regenerates clip 89 from both builds. To reuse v0.0.11 frames, supply `--cache89 DIR` with all four CSVs from the release 11 replay89 directory. The runner checks each stream digest before scoring. The release comparison used this option.

Use separate empty work and output directories for each invocation. The following subset works without separate audio. Other panel names are `motion`, `field89` and `treble`. To re-score a complete capture use `--panels motion --score-motion` with the original motion work directory and a new result directory.

~~~sh
python3 tests/release12/protection/run.py --panels transitions thirds beat3 bass output \
  --old-app "$OLD_APP" --old-build "$LAB/bin011" --app "$APP" --build "$LAB/bin012" \
  --jobs 3 --work "$LAB/generated-work" --out "$LAB/generated-results"
~~~

## How the comparison is scored

- **References.** The [release 11 definitions](../../release11/protection/README.md) still apply. The four v0.0.11 motion tables have the same decompressed CSV digests and frame counts as the archived v0.0.9 tables. The wrapper verifies both identities. The six continuous replays differ between releases. It reconstructs v0.0.10 first, then applies v0.0.11 row changes by sample index and verifies each reconstructed stream. Older scorers read temporary aliases. In paired columns, old and baseline refer to v0.0.11. New and candidate refer to v0.0.12. Screen values describe the original phone recordings only.
- **Tuning and beating.** After 650 ms, a trough has at least one modeled partial at or below 20% of its peak. Single-pitch AM errors are relative to the known carrier. In the two-source holdout an excursion is over 0.5 cents beyond the interval between components. The maximum reports the full distance outside that interval. The dominant-third stress is separate and uses a 25% threshold. The primary and holdout traces include all four strobe bands, including tracking, confidence, phase and pitch when present. Individual phase residuals have narrower eligibility criteria. See [controlled motion](../../motion9/synthetic/README.md).
- **Response.** A crossing requires three consecutive qualifying frames. Delay is measured to the first frame in that run. Settlement uses the third qualifying frame. For [recorded sources](../../motion9/recorded/README.md), strict tolerance is the smaller of 1 cent and one quarter of the imposed final change. Comparisons of delays include paired successes only. Gains and losses are counted separately. The earlier phone-onset latencies are rounded to the nearest millisecond. A delay above 24 ms exceeds one hop at both 44.1 and 48 kHz.
- **Recordings.** Clips 41, 84 and 85 have 428 partly overlapping attack windows. The unique correct-frame count can therefore differ from summed per-window counts. Guitar and chromaharp clips 86–88 contain prior tuning curves and observed amplitude dips. Clip 89 uses a separate set of fixed acoustic references. Its 124.2 Hz window is reported once, outside the generated bass totals. Unlabeled differences or changes in active output alone cannot establish whether a physical note was present.
- **Harmonic alternatives.** The [collision generator](../../release11/transitions/README.md) checks each input hash and compares all 156 new responses with archived v0.0.11 digests and scores. The [weak upper-register test](../../release11/treble/README.md) regenerates 180 transposed excerpts and checks the freshly measured v0.0.11 rows before scoring v0.0.12. The half-frequency mixture contains both pitches. It does not uniquely identify a correct target. Other controls cover [third partials](../../release10/thirds/README.md), [third-partial beat stress](../../release10/beat3/README.md), [bass](../../release10/bass/README.md) and [published outputs](../../release10/output/README.md).
- **Review.** Script completion confirms input alignment and capture integrity. Review paired results for any new losses, delays and changed pitch or harmonic records. Host replays cannot measure Android rendering latency, capture processing or microphone placement effects.

## Additional review windows

A development build changed two chromaharp passages outside the original acoustic windows. After running both `motion` and `field89`, this optional check extracts the same five short intervals from full, continuous release replays. The comparison is deliberately separate from the frozen totals.

~~~sh
python3 tests/release12/protection/inspect_tail.py "$LAB/work" "$LAB/results" --pcm89 "$PCM89/89.f32"
~~~

The windows use video timestamps, include their start and exclude their end. The two indicated frequencies describe observed components or plausible lower alternatives, with a ±50 cent radius. Other voiced readings count toward neither range. These passages were chosen after seeing the prototype. Their counts describe known risks and cannot establish a general error rate.

The optional PCM argument reproduces the clip 89 spectral spot checks. A 6,144-sample Hann window centered at each indicated video time is zero-padded to 65,536 samples. The table retains up to 12 local maxima above 55 Hz, at least 22 FFT bins apart, relative to the strongest retained peak. Zero-padding refines the plotted frequency grid without resolving components closer than the window permits.
