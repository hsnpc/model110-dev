# Which frequency components are actually present?

The frozen v0.0.7 MONO Strong outputs show two different failure patterns. The [clip summary](clips.csv) and [spectral windows](windows.csv) pair those outputs with the original input. This is an offline diagnosis of selected examples. It does not reveal which internal gate or score produced a given output.

## Direct observations

| Input | Output during first persistent error | Raw evidence |
|---|---:|---|
| Seven WaterGlass cases | 2.770–2.880 times nominal | The nominal line is within 4.01 dB of the largest peak in the attack window for all seven. It is the largest in all 21 subsequent windows. Six stay wrong through the last frame. One returns to the label. |
| Harp G5, `orch_harp_079_mf_f2004d` | 2,344 Hz | The 782 Hz line is strongest throughout. At 190 ms its level exceeds the offending partial by 21.77 dB. |
| Marimba C3, `orch_marimba_048_loud_bfad3b` | 1,320 Hz | The nearest line to 131 Hz remains strongest. The 1,320 Hz region falls from −2.53 dB to −33.41 dB relative to this line. |
| Glockenspiel C6, `orch_glockenspiel_084_single_635f89` | 527 Hz | At 100 ms the 1,053 Hz line dominates. Energy at the strongest local peak near 527 Hz is 67.84 dB lower. The next strong line near 3,097 Hz is inharmonic. |
| Violin G3, `orch_sviolinvib_055_p_c52d8e` | 586 Hz | The nominal 196 Hz line is 45–62 dB down. At 190 ms peaks near 586, 781, 976 and 1,172 Hz fit orders 3 through 6 of roughly 195 Hz. A rule requiring a strong first partial would reject the actual G3. |

## Implications for the next experiment

1. For glass, bars and the harp, log the raw and noise-subtracted line amplitudes separately. Follow the lower candidate through nomination, scoring, selection and persistence while the initial upper line decays. Re-evaluate an active upper pitch when a different, phase-consistent lower line persists across windows. Integer ratios alone cannot explain the glass resonances.
2. For the glockenspiel, distinguish an inferred subharmonic from a directly observed dominant pitch. Require independent support for a missing root, such as a set of partials consistent with one spacing. Use the violin as a counterexample against a blanket missing-root veto.
3. Protect 33 clean v0.0.7 gains above or at C6 in the piano and pitched percussion groups. In ten of these the nominal line is not the strongest in the 100 ms window. In four it is still not strongest at 190 ms. In particular, `meta_100_1` was recognized despite a low 716 Hz transient exceeding the E7 line by 23.59 dB at 100 ms. `orch_glockenspiel_091_single_7045c0` correctly tracks G6 despite a 4,551 Hz mode initially exceeding it by 2.37 dB. These examples make an unconditional largest-peak switch unsafe.

## Reproduction and limits

Run `python3 spectrum.py` with NumPy, SciPy and SoundFile from the v0.0.7 test environment. The default paths assume this prep kit, v0.0.7 Dev and the expanded audio folder are siblings. Use `--dev`, `--audio` and `--out` for alternate paths.

The panel includes screened WaterGlass, Glockenspiel, Marimba and Harp clips, the solo violin above, and the 33 high clean gains. Overlap is counted once. Audio hashes are checked. The 128 original direct inputs are resampled and aligned as in the 48 kHz run. Archived Strong frames cover 0–500 ms. The glass subset requires three consecutive wrong frames after 200 ms with no three-frame wrong run anywhere in the older version. Both incorrect octaves and other wrong frames count. A clean gain requires acquisition in v0.0.7 without wrong frames and no acquisition in v0.0.6.

A 4,096-sample Hann window ends at each of 100, 190, 300 and 480 ms. An extra window ends at the start of the first three-frame wrong run if the full window fits after onset. This yields 533 windows in total. The FFT uses 32,768 points after zero padding. The original bin spacing is 11.72 Hz. Decimal frequencies describe the sampled spectral grid, not sub-cent precision. For each label and first persistent error, the strongest local peak within 50 cents is measured relative to the largest local peak between 50 and 4,900 Hz. The error reference is the median frequency in that first uninterrupted wrong run. Blank fields indicate that no matching peak or run was found. `top_peaks_hz_at_db` contains frequency and relative level pairs. Weak maxima can include sidelobes or noise.

The windows are selected with the benefit of hindsight. Input spectra precede the app's front end, internal floor subtraction, scoring and tracking. Measurements near a known label are diagnostic only. A live estimator cannot assume a correct label or rely on a future window to explain an earlier decision.
