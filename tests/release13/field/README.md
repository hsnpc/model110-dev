# MONO field replays · 2602 and 2603

[Results](../../../validation/v013/field/README.md) · [Kalimba strikes](strikes.csv) · [Chromaharp turns](turns.csv) · [Input hashes and sample clocks](sources.json)

Two private videos recorded under v0.0.12 Pro Standard, automatic chromatic MONO, MIC, A4 = 440 Hz. The Strong runs exercise the profile also used by Basic. The host receives the decoded soundtrack. The phone could have had different microphone data, input gain, buffering, frame timing, or screen retention. Neither the original videos nor decoded audio is in this package.

## Recalculate results from the archived traces

Run these commands at the development archive root with Python 3.10 or newer and NumPy. The verifier checks the label hashes, all trace keys, native row counts, sample clocks, exact native CSV digests and the historical primary scores. It recalculates all comparison tables in a temporary directory and compares the bytes with the shipped tables. A verified result may contain failed improvement targets.

```sh
python tests/release13/field/verify.py
```

Each archive contains all six driver columns as float64 arrays. The CSV manifest records each trace's ordered key, clip, mode, alignment, protocol, analysis hop count, decoded sample bounds, above-full-scale sample count, driver digest and native CSV digest. The original format is `sample,tracked,hz,target_hz,clarity,rms`. The score uses published Hz and the exact sample clock. The driver does not export individual harmonic bands.

## Replay original inputs

Point `--video-dir` at a directory containing both files named in [sources.json](sources.json). FFmpeg 7.1.6 was used for the reference decode. A different decoder may produce a different PCM digest. Alternatively use `--pcm-dir` with verified 48 kHz mono float32 little-endian `2.f32` and `3.f32` inputs. The acoustic verifier also requires SciPy. Use the host `play` driver built against the desired engine and a fresh prefix.

```sh
suite=tests/release13/field
python "$suite/acoustics.py" --video-dir recordings
python "$suite/capture.py" --play build/v012/play --video-dir recordings --prefix replay/field/v012 --jobs 2
python "$suite/capture.py" --play build/v013/play --video-dir recordings --prefix replay/field/v013 --jobs 2
python "$suite/score.py" --old replay/field/v012 --new replay/field/v013 --out replay/field
python "$suite/verify.py" --root replay/field
```

Both capture and score accept `--panel primary` or `--panel stress`. Without that flag, both panels run. New driver digests can differ by compiler. The original input PCM and frozen label checks are mandatory for these comparisons.

### Timing and variants

- One analysis hop is 1,144 samples or about 23.83 ms. Each run starts with fresh tuner and gain state. The MIC gain emulation uses 256-sample blocks.
- The primary panel contains 216 runs per build. Full replay uses two recordings, two profiles and nine leading silence lengths of 0 through 2,048 samples at increments of 256. Five additional crops use both profiles and all nine offsets twice.
- `fresh` uses the nominal padding after cropping. `aligned` matches the full replay sample positions of both the hop and the gain block by taking the original pad plus the first crop sample modulo the least common multiple of 256 and 1,144. This does change the silent warm-up and cannot isolate prior note state from all other histories.
- Each output sample maps to packed audio position `start + sample - silence`. The clock adds the latest applicable presentation offset from the source manifest. The four offsets for 2603 account for discontinuities in the original audio timestamps. The scoring intervals are left-closed and right-open.
- The stress panel adds 188 runs per build. Eight full replays use 73 and 421 leading samples. Three fresh crops, K28, H34 and H155, are scaled by −24, −18, −12, −6, +6 and +12 dB before MIC gain. Each trim uses both profiles and five pads of 0 through 2,048 in increments of 512. The manifest counts unbounded input samples above unit magnitude. It cannot establish whether the physical microphone clipped.

| Crop | Video start in seconds | Diagnostic interval in seconds | Main issue |
|---|---:|---:|---|
| K28 | 27.42 | 27.83–28.83 | Multiple ringing pitches fit a low candidate |
| K112 | 111.90 | 112.20–112.62 | Brief 219 Hz reading before a phone gap |
| H34 | 32.00 | 33.65–36.52 | Fading fundamental and strong fourth partial |
| H120 | 118.35 | 119.95–122.76 | About 58 Hz on the phone |
| H155 | 152.00 | 154.90–158.30 | About one third of the acoustic guide |

### Frozen acoustic references

The 188 manually reviewed attacks in 2602 include 32 repeats and 67 distinct changes with less than 400 ms to the next attack. Six uncertain labels are retained and also excluded in the `clear` sensitivity check. Strike IDs are inherited from onset proposals and are intentionally nonconsecutive. The acoustic verifier checks the measured spectral peak near each annotated pitch with the original analysis windows. It uses 12 kHz resampled PCM, a Hann window and interpolated log-magnitude FFT peaks. It verifies the guides conditional on the chosen note labels. It does not infer the labels from an engine output.

The 34 manually selected turns in 2603 use independent acoustic guide crossings. Each guide is an identified spectral component divided by its order. The second component provides a sensitivity check. The verifier uses a 165 ms analysis window every 25 ms, a 16,384-point FFT, local peak interpolation and the original level criterion. `cross_tick` and `control_tick` are video-clock ticks at 48 kHz. They avoid rounding the guide times before scoring.

The moving guide in [harp-decay.csv](harp-decay.csv) uses the third component divided by three. A point is valid when the third and fourth components both measure at least −65 dB in the reference calculation and their divided frequencies agree within 15 cents. Interpolate these independent guide samples over 33.65–35.30 s. The later fade is always uncertain even if an upper component remains visible. All 68 frozen sample points passed the component check. This is a register test and does not imply cent-level tuning accuracy.

## Reading the paired tables

Every result keeps Standard and Strong separate. The same performance replayed with several alignments measures sensitivity to alignment. These trials do not constitute an independent sample of instruments.

- `strikes.csv` contains paired output by label and pad. A strict match requires three consecutive readings within 50 cents of the guide by the next strike or 500 ms, whichever comes first. The grace rule allows up to 100 ms into the next note within the 500 ms cap except before a repeat. Timing is measured at the third qualifying hop. `preexisting` records three guide matches in the preceding 100 ms. `previous` is a subset of voiced wrong hops. `held` means a grace miss with a prior note held for all readings from +100 ms to the strict limit. `reverted` requires a return to the previous distinct note for three consecutive hops after a strict match. `labels.csv` aggregates each strike. `attacks.csv` groups aggregate, fast, change-only, repeat and clear subsets. The delay comparison uses common strict hits.
- `motions.csv` records the first of three consecutive output readings beyond the geometric midpoint, in the direction of change, within the endpoint interval extended by 1.1 times the frequency change on each side. A negative delay is counted separately. Timely means at least zero and less than 500 ms. `control_delay_ms` uses the second guide component. A reversal flags a subsequent three-hop return across the midpoint. Terminal cents use the final three readings when all are voiced and the annotated ending frequency as a rough reference. A turn crossing does not prove settlement. `turns.csv` and `tuning.csv` group results by turn and profile. Paired percentiles use common successful trials only.
- `windows.csv` contains diagnostic counts by pad. `bands.csv` gives profile-level totals. `affected` requires a three-hop suspect run. `worst_run` is the largest run on any alignment, in hops. Recovery uses the first suspect run start through confirmation of the next good run within that window. Unresolved means no such confirmation before the window closes. H34-guide and H34-tail are subwindows of H34. Never add them to the overall H34 counts. The H115, H120, H147 and H155 controls use broad ±50-cent bands about 174, 174, 180 and 391 Hz respectively.
- `substitutions.csv` follows every reference hop to its candidate category. The six exclusive categories are guide match, previous distinct kalimba note, suspect band, other voiced result, blank and unclassified voiced late fade. This exposes changes into silence or different wrong notes. Suspect counts are local diagnostic measures and never global hallucination rates. `differences.csv` additionally counts changes along each whole stream, including intervals without an acoustic annotation.
- `primary/targets.csv` lists the engineering thresholds from the plan for each profile. `met` is one for an achieved target. The section labelled protection covers previous scores and timing safeguards. Additional regression checks on other sources live outside the field suite.
- `register.csv` and `register_detail.csv` count out-of-register kalimba readings on complete streams. The labeled notes span roughly 260–1,322 Hz. A positive reading below 240 or above 1,400 Hz is counted separately from a guide match, a match to one of the three immediately preceding labels, an unclassified in-register reading or a blank. All six categories are exclusive. The performance range includes sustained tails. The strict range ends at the next strike or 500 ms. The post100 sensitivity range omits each strike’s first 100 ms. Consecutive runs of three or more are also counted. This is an intentionally conservative proxy for large errors. It misses octave errors still within the played register. Frequencies outside that register may include real sounding partials.

## Offline field viewer

Open [index.html](../../../validation/v013/field/index.html) locally. Choose an error window, one of the 188 kalimba labels or one of the 34 turns. The pitch traces, labels, profiles, offsets and available cut protocols are embedded. Select any offset button or inspect the plot with touch, pointer or keyboard. A hollow square and a filled circle at the same position mean the versions agree. The graph uses a logarithmic frequency axis for wide intervals and a linear scale for narrower turns. A guide line on a tuning turn denotes its midpoint. A separate vertical line shows the measured acoustic midpoint time. The graph quantizes frequencies to 0.01 Hz while the scores retain full driver precision.

Rebuild the viewer from archived primary results using NumPy. Its optional UI check needs Playwright with a working Chromium executable or a Slicer installation exposing Qt WebEngine. The renderer and the page itself do not require either browser automation tool.

```sh
python tests/release13/field/view.py
python tests/release13/field/check_view.py
```

To run the same interactions in Qt WebEngine use `check_view.py --slicer /path/to/Slicer`. Both paths check offset changes, full and cut protocol availability, both profiles, all three measure types, responsive layout and cursor movement.
