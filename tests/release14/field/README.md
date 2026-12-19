# Field replays for MONO v0.0.14

[Paired results](../../../validation/v014/field/README.md) · [Offline viewer](../../../validation/v014/field/index.html) · [Source hashes and audio clocks](sources.json)

The owner recorded a kalimba (2607) and chromaharp (2608) with v0.0.13. The screen shows Pro chromatic MONO, MIC and A4 = 440 Hz. Capture suppression and threshold are uncertain. These checks compare the same decoded soundtracks on two builds. The physical microphone buffers, gain, polling, display and device response can differ. Each alignment reuses one performance. Report paired results and keep them separate from population estimates.

## Verify the shipped scores without recordings

Use Python 3.10+ and NumPy from the Dev archive root. No video, decoded audio or executable is bundled. The archives contain the sample counter, tracking flag, published Hz, target Hz, clarity, RMS and measured 1f to 4f frequencies at each hop. Untracked harmonics are encoded as zero. The verifier checks label hashes, manifests, driver consistency, sample clocks, exact driver CSV hashes and historical v0.0.13 counts. It recalculates and checks all 29 tables. Verification tests numerical reproducibility and can succeed with unmet engineering goals.

~~~sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
suite=tests/release14/field
python3 "$suite/verify.py"
~~~

## Repeat the capture

Use matching Android source trees and host archives produced by the existing range driver build. Keep the two videos in one private directory. The decoder here was FFmpeg 7.1.6. A different decoder may yield a different hash. An alternative is to replace each `--video-dir recordings` argument with `--pcm-dir recordings` and supply the exact 48 kHz little-endian mono float32 files `7.f32` and `8.f32`. Acoustic validation uses SciPy.

~~~sh
export OLD_APP="$(realpath ../InstrumentTuner110_Android_013)"
export APP="$(realpath ../InstrumentTuner110_Android)"
out="$(mktemp -d)"
suite=tests/release14/field
python3 "$suite/acoustics.py" --video-dir recordings
for version in v013 v014
do
    src="$OLD_APP"
    if test "$version" = v014
    then
        src="$APP"
    fi
    python3 tests/range/native.py --app-root "$src" --out "$out/$version"
    python3 "$suite/build.py" --app "$src" --archive "$out/$version/core.a" --output "$out/$version/field"
    python3 "$suite/capture.py" --play "$out/$version/field" --video-dir recordings --jobs 2 --prefix "$out/$version"
done
python3 "$suite/score.py" --old "$out/v013" --new "$out/v014" --out "$out"
python3 "$suite/verify.py" --root "$out"
python3 "$suite/view.py" --root "$out"
~~~

The extended driver imports the gain routine from [play.cpp](../../real/play.cpp). Every trial starts a fresh gain and tuner state. The 256-sample gain blocks and 1,144-sample analysis hops give a joint period of 36,608 samples. Each output sample is mapped to decoded sample `start + sample − silence`, then corrected by the last applicable presentation offset. The 2608 recording contains two discontinuities. All measurement intervals include the left endpoint and exclude the right.

| Profile | Suppression | MIC gate |
|---|---|---:|
| standard | Pro Standard | −66 dBFS |
| prostrong | Pro Strong | −66 dBFS |
| basic | Basic Strong | −68 dBFS |
| control | Standard sensitivity control | −68 dBFS |

The primary panel uses both recordings, the four profiles and nine leading silence lengths from 0 through 2,048 samples in increments of 256 for 72 runs per build. In the stress panel, Standard and Basic each have the following extra checks.

- Seven fresh cuts and seven aligned cuts at nine offsets. The nominal crop times are in capture.py. Each bound rounds up to a 10 ms grid of decoded samples. Fresh cuts apply the nominal padding to a reset tuner. Aligned cuts apply the crop start sample plus the original pad modulo 36,608. That preserves the original gain block and analysis phase. The preceding sound and silence history still differ.
- Two extra pads, 73 and 421 samples, per full recording.
- Three cuts near 20, 37 and 128 seconds at −18, −9 and +6 dB before MIC emulation, each with five offsets from 0 through 2,048 at intervals of 512 samples. The manifests record any samples above full scale. They cannot measure physical clipping.

This adds 350 runs per build. For cropped strikes the pre-attack window and strict interval must both be available across every start. Only complete annotated turns are included.

## Interpret the score tables

- [strikes.csv](strikes.csv) freezes 78 annotations with nonconsecutive onset IDs. The primary clear group retains 70 certain changes, excluding repeats and three uncertain labels. A repeat can pass on a pitch already held. Frequencies use interpolated peaks near reviewed labels on audio downsampled to 12 kHz. The nominal analysis window begins 18 ms after onset and ends after 195 ms or 7 ms before the next attack. The short E6 window uses −18 to +60 ms. This checks the reference peak conditional on the label.
- The result tables `strikes`, `labels` and `attacks` give paired trials, per-attack totals and grouped totals. A strict match requires three consecutive readings within 50 cents of the guide before the next strike or 500 ms, whichever comes first. Stable time is measured at the third qualifying hop. Fast changes have less than 400 ms to the next attack. A return needs three consecutive readings of the previous distinct pitch after the first strict match. Previous-note hops are included in voiced wrong hops. A missed deadline can reflect a held note, a wrong pitch, a blank or a late match.
- Kalimba register flags count one-hop flashes, two-hop flashes and runs of three or more readings below 240 Hz or above 1,400 Hz within each strike window. The octave and divisor columns count trials with at least three consecutive voiced wrong readings within 50 cents of twice or half the guide, or one third or one quarter, excluding the previous note. These are diagnostics. An overtone can be physically present. Never add overlapping flags as unique errors.
- The separate `register_detail` and `register` tables use only clear changes. For each of six types, flag three or more consecutive wrong voiced pitches within 50 cents of one another hop by hop. Exclude the preceding note. Check twice, half, one third and one quarter of the guide in separate categories. Check the low and high bands separately. A new flag requires that category to be absent on the matched old start and present on the new one. Each type group counts a start at most once. The displayed trajectory is a sequence of median Hz times hop count. The outside-register flag is a conservative screen for possible locks. It includes real upper partials and does not establish a particular cause.
- [turns.csv](turns.csv) freezes 25 movements and guide crossing ticks. A 165 ms Hann window every 25 ms, 16,384-point FFT and interpolated peaks identify the selected component above −64 dB in the reference calculation. Divide by the order to estimate the sounding fundamental. The guide and output use the first of three consecutive readings past the geometric midpoint in the expected direction, bounded by the pitch endpoints extended by 1.1 times their difference on either side. Delay in milliseconds is relative to the guide. Timely means at least zero and under 500 ms. The paired median and p90 use common successful crossings. A reversal requires three readings back across the midpoint. Terminal cents use the last three voiced hops against an approximate endpoint. The terminal estimate is absent if any of the last three hops is unvoiced. This measure alone cannot establish settlement. See `motions`, `turns` and `tuning`.
- [windows.csv](windows.csv) defines ten suspect bands and broad reference bands where available. Affected starts contain at least three consecutive suspect readings. Inspect `substitutions` to see how individual hops changed between a suspect range, an approximate reference range, another voiced pitch and silence. A reduction in suspect readings can include substitutions by blanks. The K26 band represents the previous note. K39, K47 and K50 have no reference band. Some intervals overlap.
- The `harmonics` and `strobe` tables compare tracked harmonic frequencies divided by their order against main Hz on whole recordings. Opposite signs require each estimate to exceed three cents on opposite sides of the target. A large gap exceeds ten cents. These checks also respond to real inharmonicity. They do not measure the displayed animation. `differences` counts native changes across every stream. Summary targets cover the three user profiles, while the Standard −68 dBFS profile remains a sensitivity control.

Open the viewer locally to compare a full replay across all four settings. Fresh and aligned cuts are available for their covered events in Standard and Basic. Use the offset buttons or arrow keys on the plot. Frequency marks round to 0.01 Hz. Scoring uses full native precision. The optional UI check accepts a Playwright Chromium installation or a Slicer binary with Qt WebEngine.

~~~sh
python3 "$suite/view.py"
python3 "$suite/check_view.py" --slicer /path/to/Slicer
~~~
