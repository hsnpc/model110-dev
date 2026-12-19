# MONO output follower in isolation

The P4 build replaces only v0.0.12's `mono/strobe.cpp` with the v0.0.13 version. The integrated run also includes the release candidate's bass and upper-partial changes. All three host builds replayed the complete 2603 chromaharp soundtrack with 256 leading zero samples, 48 kHz MIC gain emulation, Standard, automatic chromatic and A4 at 440 Hz. This alignment was selected during diagnosis. See the [full field panel](../field/) for other alignments and profiles.

## Selected midpoint delays in ms

| Guide crossing, s | v0.0.12 | P4 | Integrated | Integrated 1f |
|---|---:|---:|---:|---:|
| 61.063 | 864.83 | 316.67 | 316.67 | 459.67 |
| 105.013 | 1,101.83 | 434.50 | 434.50 | 196.17 |
| 166.859 | 218.67 | 147.17 | 147.17 | 75.67 |
| 167.959 | Miss | 262.67 | 262.67 | 167.33 |
| 196.784 | Miss | Miss | Miss | Miss |
| 212.909 | 143.17 | 143.17 | 143.17 | 143.17 |

The [34 turns](crossings.csv) use the first of three qualifying readings. Each harmonic is divided by its order, without a stiffness correction. High-order crossings can therefore differ from the fundamental even with consistent motion. Blank cells mean no qualifying run. This diagnostic uses exported Hz. Actual screen timing and strobe direction were not measured.

All 9,945 hops retained the same voicing in this replay. P4 changed 209 published MONO frequencies and 160 harmonic records counted by hop. The [observer stream digests](streams.csv) matched across all three builds for the logged pre-publication fields. The observer records valid candidates at four stages, selected state, onset flags, filter and phase diagnostics. Precision ranges from 0.01 for some confidence and cent fields to 0.001 Hz for frequency. It does not record every state variable or post-selection recovery.

**Residual discrepancy.** Faster midpoint crossings do not imply continuous 1f agreement. At 61.904 s the integrated output was 189.29 Hz and 1f was 185.02 Hz. At 105.710 s the pair was 159.96 and 155.79 Hz. A band can revert to its slower estimate while the MONO correction holds through a short gap in corroboration. Both cases also occur with P4 alone. The 106.83 s dip and the untracked turn near 196.78 s remain concerns. Inspect the [per-hop excerpts](excerpts.csv) for raw band frequencies and confidence. These observations cannot diagnose the original phone display at 174 s.

## Isolated protections

The [decompressed frame digests](motion-streams.csv) match the inherited reference on all 73,710 synthetic and 8,100 two-source holdout rows, including all four bands. The earlier, less restrictive prototype changed E2 and A2 unequal-source beat readings and was discarded. On 738 imposed turns from recorded instruments P4 retained 499 crossings and 384 strict settlements. [Eight midpoint crossings](motion-deltas.csv) were 47.62–119.17 ms earlier, including viola, harmonica and felt upright piano. Two settlements were earlier. No scored crossing or settlement was later. The crossing median was 162.62 ms and the 90th percentile changed from 338.17 to 337.14 ms. This panel uses the inherited v0.0.9 reference traces that were unchanged through v0.0.12. The [combined checks](../protection/) evaluate the release separately.

## Reproduce from the Dev root

Use Linux, Bash, GNU g++ 14.2, GNU ar, Python, NumPy 2.3.5, SciPy and SoundFile. Export absolute paths for `OLD_APP` and `APP` to the corresponding v0.0.12 and v0.0.13 app roots, `PCM3` to decoded 2603 mono float32, `AUDIO` to the archived real-instrument corpus and `WORK` to a new scratch directory. The [field guide](../../../tests/release13/field/README.md) describes the private recording and clock. The observer adds prints only to temporary files. Compare table bytes using the original toolchain.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
bash tests/release13/isolation/replay.sh
bash tests/release13/isolation/motion.sh
for result in streams crossings excerpts motion-streams motion-deltas
do
    cmp "$WORK/out/$result.csv" "validation/v013/isolation/$result.csv"
done
```

| Tested input | SHA-256 |
|---|---|
| v0.0.12 strobe.cpp | `e4b93ef496642c83856151f97e1d62c284e4e32522768f8818e4611ef0dedd7f` |
| P4 and integrated strobe.cpp | `6d1a074c431cf65c05a4fbd4e461b1b54dcaa44f99d95d269fa1c25dd41345f1` |
| Integrated attack.cpp | `3cfeadd3ce4ca7a7de9587d6402e51782c8bd0e46c0d3c1339d38d8e48482ee1` |
| v0.0.12 core.a | `3005dc30ea185eb66ec5805462324b238c580a82c6a8abfd6bf0b663d3637393` |
| P4 core with candidate.o | `37b75d0e074e4a10f953ba55ef13aab7ef1b4ca9473247e69b890a683b4ba3df` |
| Integrated core.a | `e9809a02febba03624dd0e953c66a45d12818683eab7c2f1bb25a945e649ed6e` |

## Band consistency and acoustic evidence

The [band comparison](bands.csv) covers all emitted 1f–4f values in this diagnostic alignment. It uses the cent values published by the engine. It includes low-confidence fallback values and cannot infer which frames were drawn. An opposite reading requires the main and band errors to be on opposite sides of the target, both outside ±3 cents. These thresholds and the following line analysis are diagnostic checks added after examining the replays.

| Indicator on 2603 Standard +256 | v0.0.12 | Output change alone | Integrated |
|---|---:|---:|---:|
| Hops with a nonzero 1f value | 7,969 | 7,969 | 7,937 |
| 1f and main separated by over 10 cents | 663 | 670 | 675 |
| Longest such sequence, hops | 58 | 28 | 28 |
| Opposite readings, 1f | 135 | 155 | 158 |
| Longest opposite sequence, hops | 20 | 20 | 20 |
| Opposite readings, 2f / 3f / 4f | 185 / 186 / 555 | 192 / 199 / 577 | 191 / 200 / 578 |

Some increased disagreement reflects the main reading moving first. Some reflects momentary return to a slower band reading after a successful correction. In the 61 s turn the number of opposite 1f readings rose from zero to eight. In the 168 s turn the number of 1f gaps over 10 cents fell from 48 to three. The 174 s phone report did not recur at this alignment. The median 1f was 389.506 Hz in both app versions. No 1f gap exceeded 10 cents in the three short dip windows. These sample counts should not be extrapolated to other alignments or to visible flicker. Higher partials can legitimately differ owing to inharmonicity.

For an independent check I measured local spectral peaks in the audio, with one pass per harmonic and no engine value used for peak selection. See [paired data](trajectory.csv) and [errors](line-errors.csv). Each estimate uses a 165 ms centered Hann window on the video soundtrack resampled to 12 kHz. Search within the annotated turn range plus a margin of 25% of the travel or 1.5% of the lower frequency, whichever is larger, scaled by order. Require a peak above −60 dBFS, 6 dB clear of any runner-up in that band. Compare only hops where both versions emit a nonzero frequency. Order 0 is the main reading, order 1 the first band. Both are compared to the same acoustic fundamental. Other bands use their own spectral peaks. This comparison includes normal causal lag and the reference can include other ringing strings. It cannot certify static accuracy in cents.

| Turn | Paired hops | Median absolute error in main reading, cents | Median absolute error in 1f, cents | 1f errors over 10 cents |
|---|---:|---:|---:|---:|
| 61 s | 77 | 24.77 → 3.67 | 28.84 → 3.68 | 44 → 30 |
| 105 s | 100 | 37.09 → 15.47 | 20.85 → 16.71 | 75 → 70 |
| 167 s | 56 | 4.43 → 4.43 | 2.93 → 3.04 | 5 → 5 |
| 168 s | 68 | 19.61 → 3.18 | 2.63 → 2.60 | 6 → 7 |
| 174 s | 79 | 2.39 → 2.39 | 2.66 → 2.66 | 1 → 1 |
| 197 s | 70 | 52.83 → 52.83 | 50.56 → 50.56 | 47 → 47 |

The first band improved on the two longest measured stalls. This supports the faster follower even though occasional reversions still need work. Retain independent band evidence during future changes. For a repeatable device test, obtain a time-aligned trace of the accepted frame and first-band source and speed on the phone.

After the observer replay, rerun the extra checks from the Dev root.

~~~sh
python3 tests/release13/isolation/bands.py "$WORK/old/band.csv" "$WORK/isolated/band.csv" "$WORK/final/band.csv" --out "$WORK/out/bands.csv"
python3 tests/release13/isolation/trajectory.py "$WORK/out" --measure "$PCM3" "$WORK/old/band.csv" "$WORK/final/band.csv"
python3 tests/release13/isolation/trajectory.py validation/v013/isolation
~~~
