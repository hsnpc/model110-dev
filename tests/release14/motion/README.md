# Reproduce the v0.0.14 motion, beat and interval panels

[Paired findings](../../../validation/v014/motion/README.md) · [New interval and partial-swell controls](intervals.py) · [2603 harmonic comparison](harp.py) · [Protected motion](run.py)

Run from the Dev kit root in a little-endian Linux environment with Python 3.11 or newer. Install NumPy, SciPy and SoundFile. The reference used GCC 14.2, Python 3.12 and NumPy 2.3.5. The binary and waveform digest checks are strict. Keep assertions enabled.

~~~sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
R=tests/release14/motion
V=validation/v014/motion
python3 "$R/check.py" "$V"
~~~

The offline check reconstructs all 261 sweep inputs, scores the 783 traces from each version, repeats the chromaharp band comparisons, restores the 18 earlier field streams with checked deltas, re-scores the 738 response trajectories and recomputes the aggregate summary from the archived measurements. It also checks the six standard fields against the 2603 legacy capture if that archive is present. The result confirms that the supplied numbers reproduce. Check the underlying measurements separately against performance targets.

## Replay from source

Set OLD_APP and APP to unpacked v0.0.13 and v0.0.14 Android project roots. Set AUDIO to the recorded instrument corpus. PCM must contain the [six original motion recordings](../../motion9/field/README.md), PCM89 must contain the [additional chromaharp](../../release10/field/README.md), PCM94 must point to decoded 94.f32 and PCM3 to the [2603 recording](../../release13/field/README.md). All private inputs are 48 kHz mono little-endian float32. No input recording is bundled. Use absolute paths and a clean output tree.

~~~sh
LAB="$(mktemp -d)"
python3 tests/range/native.py --app-root "$OLD_APP" --out "$LAB/bin13"
python3 tests/range/native.py --app-root "$APP" --out "$LAB/bin14"
for version in 13 14; do
    source="$APP"
    if [ "$version" = 13 ]; then source="$OLD_APP"; fi
    python3 "$R/intervals.py" --build "$LAB/bin$version" --cpp "$source/app/src/main/cpp" \
        --out "$LAB/out/intervals/v0$version"
    python3 "$R/harp.py" --build "$LAB/bin$version" --app "$source" --pcm "$PCM3" \
        --tag "v0$version" --out "$LAB/out/harp"
done
python3 "$R/intervals.py" --compare "$LAB/out/intervals" --out "$LAB/out/intervals"
python3 "$R/harp.py" --compare "$LAB/out/harp" --out "$LAB/out/harp"
python3 "$R/run.py" --old-app "$OLD_APP" --old-build "$LAB/bin13" --app "$APP" --build "$LAB/bin14" \
    --audio "$AUDIO" --pcm "$PCM" --pcm89 "$PCM89" --pcm94 "$PCM94" --jobs 2 \
    --work "$LAB/work" --out "$LAB/out/protection"
python3 "$R/check.py" "$LAB/out"
~~~

The interval panel needs only the host drivers. The harmonic diagnostic needs only the host drivers and PCM3. The historical runner accepts a subset via `--panels`. The optional `--cache89` must contain all four v0.0.13 trace CSVs with exact archived digests. Otherwise the baseline is replayed. Use `report.py` with the protection directory as its sole argument to review a subset.

## New interval sweep

The [deterministic generator](intervals.py) covers three decaying timbres. A sine isolates a single spectral line. A weakly inharmonic tone adds independently decaying components at 3.32 and 6.29 times the fundamental with amplitudes 4.6% and 5.7%. The harmonic control uses orders 1–5. The previously struck note rings throughout the trial.

Three conditions use A4 at 390, 440 and 490 Hz with initial pitches displaced by +17, −11 and +29 cents. They vary level, onset phase, duration and sample rate together. They are sensitivity checks and cannot isolate a reference-frequency effect. Bidirectional steps range from 100 to 1,200 cents and include 619, 620, 621, 680, 700, 720 and 735 cents. Each timbre also has a repeat and two controls where the original second or third partial swells in phase without another note. Each of 261 inputs gets Pro Standard at −66 dB, Pro Strong at −66 dB and Basic Strong at −68 dB. The 256-sample MIC gain path is shared with the ordinary host player. Twelve A4 = 440 Hz traces per build are checked for exact agreement with the ordinary player.

- One observation is a native output hop. The window starts at the second onset and ends immediately before +500 ms. G marks a reading within 50 cents of the guide, P marks a residual prior pitch, X marks another voiced pitch and a dash marks a blank. A repeat or swell can score G by retaining the existing root.
- A hit needs three consecutive G readings. Hit delay is measured at the third one. A quick hit is confirmed in under 250 ms. An endpoint needs G on the final three readings. A reversion needs three consecutive P readings after a hit.
- Late error and blank runs require three consecutive X or blank readings at +200 to under +500 ms. Count P and X separately. An up or down count means a newly present or newly absent flag on the same input.
- A false octave is an X reading within 50 cents of the second harmonic or half the new guide frequency. This excludes the natural carry of a prior note in a genuine octave transition. The hop table counts every change between G, P, X and blank on actual steps. Delay deltas use common hits only, with 24 ms as the one-hop tolerance. The archived frequency and tracking flags allow independent inspection of each failure. For the small number of repeat and partial-swell controls, endpoint retention is more informative than a pre-existing guide hit.

## Protected references and bands

The v0.0.13 [synthetic, beat, overlap and recorded panels](../../release10/motion/README.md) are checked before comparison. The first three reuse byte-identical decompressed traces from the v0.0.9 archive. The recorded warps changed in v0.0.13. They use its archived frames, response data and restored [trial details](v013-recorded-trials.csv), checked against the previous paired trial export. This preserves the improved v0.0.13 response times. The six older field replays restore each intervening release in order, with digest checks on all 18 candidate streams including bands. Each changed field interval is reviewed using retrospective local spectral peaks.

The separate 2603 diagnostic uses precisely the historical Standard +256 start. It writes all four emitted frequencies, cents, phases and confidences to a separate stream and verifies that the six native CSV fields stay byte-identical. The compressed 20-column stream retains the previous header for historical digest compatibility. Its first four columns are sample, tracked flag, main Hz and target Hz. Each succeeding quartet carries Hz, cents, phase in radians and confidence for one band. An opposing update requires both cent errors outside ±3 cents and on different sides of the target. This check includes fallback estimates even if they are weak. Native timestamps exclude Android capture, display and scheduling delays.
