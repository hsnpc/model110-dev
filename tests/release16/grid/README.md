# Off-grid acquisition and reference invariance

This is a host replay of the MONO chromatic microphone path, including 256-sample simulated input gain. The experiment asks three different questions.

* **Held audio.** Does the measured frequency change when only A4 changes? Each of the eight middle-register sources runs at all 101 integer references from 390 through 490 Hz. The remaining 16 sources run at 390, 415, 432, 440, 442, 466 and 490 Hz. Each replay of a given source has identical PCM bytes and a fresh tuner. Compare Hz to the same recording at A4 = 440 Hz. The desired note label is free to change. All source fundamentals lie comfortably inside the common range.
* **Transposed recordings.** How do natural sounds fare off the equal-tempered grid? Three independent source clips per family cover a lower, middle and upper key. Each source has an on-grid rendition, balanced signed offsets and four uniform random offsets in ±200 cents. Within each family the 42 nonzero fixed offsets are split among the three sources. The grid includes ±0.5, 1, 2, 3, 5, 10, 20, 30, 40, 48, 49, 49.9, 50, 50.1, 51, 52, 65, 80, 100, 150 and 200 cents. All magnitudes have both signs. Compare each rendition with the on-grid rendition of that source at the same rate and A4. Each family includes references at 390, 440 and 490 Hz. These references and the two sample rates vary with source, so this part does not isolate reference effects. The held panel does.
* **Known frequencies.** The harmonic controls use three partials with fixed phase offsets, an 8 ms attack and every fixed offset, including zero. These are mathematical frequency references at four different key, A4 and rate combinations. They cover the half-step boundary without uncertainty in a recorded pitch.

The 1,548 conditions per profile comprise 920 held, 456 transposed (including zero) and 172 synthetic inputs. Modes are Pro Standard at −66 dBFS, Pro Strong at −66 dBFS and Basic Strong at −68 dBFS. The 4,644 replays share many sources and are correlated. This is a sensitivity panel. Its hit rate should not be pooled with the full recording bank or extrapolated to unseen instruments.

## Reproduction

Use Python 3, NumPy, SciPy, libsndfile and GCC with the same Linux host toolchain as the release archive. Commands run at the development kit root with the expanded external recording folder. APP15 and APP16 are the matching Android source roots. CORE15 and CORE16 point to portable core.a files compiled using the existing host build. LAB is an empty scratch directory outside this kit. OUT is a separate empty report directory. Assertions must be enabled. The first run writes the render plan and PCM cache. The second run verifies the same input hashes. If using a new cache, regenerate it from the original recordings and make sure its manifest still matches the v015 metadata.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/tests/release16"
T=tests/release16/grid
python3 "$T/grid.py" --app "$APP15" --core "$CORE15" --work "$LAB" --out "$OUT" --audio "$AUDIO" --tag v015
python3 "$T/audit.py" "$OUT" "$LAB"
python3 "$T/line.py" --app "$APP15" --core "$CORE15" --work "$LAB/line" --out "$OUT" --audio "$AUDIO" --tag v015
python3 "$T/score.py" "$OUT"
python3 "$T/grid.py" --app "$APP16" --core "$CORE16" --work "$LAB" --out "$OUT" --audio "$AUDIO" --tag v016
python3 "$T/line.py" --app "$APP16" --core "$CORE16" --work "$LAB/line" --out "$OUT" --audio "$AUDIO" --tag v016
python3 "$T/score.py" "$OUT"
python3 "$T/compare.py" "$OUT"
~~~

To re-score without audio, copy the validation grid directory to a fresh location and pass that location to score.py and compare.py, in order. These scripts rewrite the result tables. Recorded frames retain post-onset sample times, Hz and selected targets, plus a per-trial digest of the entire emitted CSV block (including pre-roll, clarity and RMS). An extra frame at exactly 500 ms for 44.1 kHz is retained in the capture, then excluded from both pitch and reference scores.

## Selection and uncertainty

The source list is independent of the tuner. Within the screened recording catalog, require over 650 ms available, MIDI 43–102, prominence at least 21 dB, first-line strength at least −12 dB relative to the peak and catalog offset under 22 cents. Prefer MIDI 43–60, 61–78 and 79–102 and different techniques within a family. Tie breaking uses SHA-256 of a fixed prefix and the clip ID. For each candidate, locate the strongest first-line spectral peak within 5% of the key during 80–400 ms using a Hann window and quadratic interpolation of log magnitude. Keep sources with less than 25 cents of key offset and less than 8 cents of deviation of each of two shorter overlapping windows from that guide. The tuner never sees the guide.

A recording is resampled by desired frequency divided by its measured guide. A centered low-pass when needed, 4× polyphase interpolation and a cubic interpolator preserve the requested time ratio and place the documented onset at 500 ms. No target is locked. Offsets are exact relative to the guide but the original note can drift, especially in the attack or decay. Playback speed changes duration. Errors relative to the spectral guide include source variation. Only the synthetic targets are exact. For the held panel the pitch stays unshifted, including the original tuning error.

The independent render audit remeasures 80–400 ms after each rendered attack. The measured frequency can shift slightly because the fixed duration window samples a different part of the original envelope. The median absolute difference from the expected guide is 0.207 cents for transposed recordings, p90 is 1.242 and the maximum is 3.315. These differences are larger than some of the fine test offsets. Interpret exact boundary and subcent effects through the analytic controls, where the maximum audit discrepancy is 0.00131 cents.

## Scoring

Evaluate 0–500 ms after onset, excluding the right endpoint. A stable acquisition requires three consecutive measured frequencies within 50 cents of the physical guide. This tolerance follows the historical broad acquisition metric. It is far too wide for precision claims. The timestamp is that of the third correct frame. Any wrong frame, three consecutive nonblank mismatches, a one-octave mismatch within 50 cents, a fully blank trial and a wrong-only trial are separate flags. The path uses + for a match, - for blank and x for a mismatched output. Target deviations over 56 cents are counted on matched frames as diagnostics.

For precision, compute the median signed deviation and median absolute deviation about that median for matched outputs in 200–500 ms when at least three exist. Report the number of measurable trials and percentiles of absolute trial medians. Timing and error distributions are conditional. Use them together with the acquisition, blank and wrong counts. The paired shift error subtracts the anchor's median signed error, removing a constant source bias. Additional measured_abs and measured_shift_abs fields subtract the spectral offset observed in each rendered file to account for first-line motion. These are still estimates on changing physical sounds. The paired analysis uses matched trials on both sides and excludes each anchor from the shift distribution. The held comparisons also count any Hz change, tracked/blank changes, paired voiced differences over 1 and 5 cents, maximum difference and changed acquisition paths. Numeric changes alone can be tiny. The held_pair group omits self-comparisons. Trial counts in overlapping groups are not additive.

### Registration ambiguity

The 24 unshifted source excerpts also have three short spectral reviews per source. The partial-review table reports Hann-window peak levels relative to each interval’s strongest peak, with search half-width max(1 / interval duration, 1.6% of harmonic frequency) at orders 0.5 through 6 in half-order steps. In short windows those search regions can overlap. The two loud organ registrations have real half-order energy. In the C6 registration, the pitch one octave below the nominal key lies within 0.7 dB of the strongest peak during 150–500 ms. The C5 registration also has a strong 1.5× partial. Their lower-octave detections can be musically defensible and are treated as label disagreements under the same scoring rules. In contrast, the violin spiccato clip has a strong 661 Hz line in the first 60 ms and later decay, with its second harmonic nearly as strong at entry. It challenges the configured gain and onset handling. Use by_source.csv to avoid attributing many repeated failures to many different instruments.

## Interference-line follow-up

Five of the exact v015 controls stayed blank in all three profiles. All five were close to multiples of 25 or 30 Hz. The follow-up panel was designed after observing those misses. Its results are separate from the frozen precision panel above.

For each profile, transpose qualifying real sources onto the nearest 25 and 30 Hz multiples in the 90–720 Hz interval. Compare a harmonic stack with a pure sine at each of 22 distinct frequencies per rate. Also play six interference models per rate for each line family. The interference cases comprise a mains fundamental, a two-partial hum, a three-partial hum, a dominant second harmonic with a weak mains fundamental, and two rectified models without the original fundamental. The second rectified model includes three partials. All controls use an 8 ms ramp. A strong 100 or 120 Hz fundamental with exact harmonics and no observable 50 or 60 Hz component can be an intended note or rectified interference. The sampled waveform alone cannot resolve that ambiguity.

The same 0–500 ms window, three consecutive matches and 50-cent tolerance apply to the pitched cases. A flagged case has three consecutive nonblank off-guide readings. In the interference cases, every voiced reading is counted as off-guide and three consecutive readings trigger the flag. The embedded CSV frame strings permit reinspection without the original files.

## Isolated HMM pilot on v015

The v015 HMM uses a changing A4 reference for chromatic state assignment. A separate host variant only changes that assignment to use fixed semitone centers at A4 = 440 Hz, clamped to the range of available states. The app still resolves the displayed target on the user's grid. No other change is in this pilot.

After generating the v015 cache, the variant can be built and replayed from the same development root.

~~~sh
python3 "$T/pilot.py" --app "$APP15" --core "$CORE15" --cache "$LAB" --work "$LAB/pilot" --out "$OUT"
python3 "$T/report.py" "$OUT"
~~~

With only the --out argument this re-scores the supplied pilot and reference captures. The pilot changes 505 of 4,644 post-onset frequency streams. No stable detections are added or lost. Three Standard harmonic trials are one hop slower. Some large pitch differences are reduced but the registration ambiguity and reference-dependent output changes remain. Other parts of the native engine also use the tuning target, including oscillator seeding. Keep this pilot separate from release comparisons.
