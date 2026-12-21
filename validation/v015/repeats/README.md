# Additional C8 strikes in digital piano recording 2594

This exploratory check covers 67.000–79.800 s in the same performance as the main piano tests. It was added after a review of changed frames. The six C8 attacks here are separate from the seven labelled repeats at 79.89–84.75 s. Nine shifted starts per attack are correlated measurements. They cannot establish a detection rate for other pianos.

## Results

Strong recovered six previously missed C8 trials and lost three per profile. **The losses are real** and all occurred at the zero-sample start. The attacks at 68.798 and 69.590 s became less reliable across starts. No previously recognised strike lost all nine starts. One strike that Strong missed on all starts now passed once. Standard still missed 68.798 s on every start.

| C8 attack (s) | Pro Standard v014 → v015 | Pro Strong v014 → v015 | Basic Strong v014 → v015 |
|---|---:|---:|---:|
| 67.054 | 6 → 6 | 1 → 4 | 1 → 4 |
| 67.326 | 3 → 3 | 0 → 1 | 0 → 1 |
| 67.960 | 5 → 5 | 2 → 3 | 2 → 3 |
| 68.798 | 0 → 0 | 2 → 1 | 2 → 1 |
| 69.590 | 6 → 6 | 3 → 2 | 3 → 2 |
| 77.728 | 9 → 9 | 9 → 9 | 9 → 9 |
| **Strict hits / 54** | **29 → 29** | **17 → 20** | **17 → 20** |
| **After two blank hops / 54** | **27 → 27** | **17 → 20** | **17 → 20** |

- All six gains in each Strong profile followed a gap. They occurred at 67.054 s with pads 1024, 1280 and 1792, at 67.326 s with pad 1536, and at 67.960 s with pads 768 and 1792. The three losses occurred at 67.960, 68.798 and 69.590 s. Earlier C8 output did not persist into the lost windows. The baseline reached the third matching hop at 316, 360 and 307 ms respectively.
- Across 1,044 C8 frames per profile, Strong gained 11 matches (166 → 177), removed ten blank frames (834 → 824) and removed one other reading (44 → 43). Standard gained one match (255 → 256), with 753 blank frames in each build. Matched C8 trials had identical third-hit times in both versions.
- The 11 intervening C7–B7 attacks retained the same 96/99 successful trials in each profile. Median third-hit times changed from 225.25 to 222.42 ms in Standard and from 246.17 to 238.58 ms in each Strong profile. Standard improved five trials with no delays. Each Strong profile improved seven trials and delayed two by a single 23.83 ms hop (A7 at 70.664 s, pad 0, and D7 at 72.656 s, pad 1024). The second consecutive C7 can include carryover. A prior or ringing pitch is counted as other when outside the guide, so this count alone cannot identify a harmonic error.

## Method and reproduction

The input is the unscaled 48 kHz mono float32 PCM for clip 94, verified against the release11 field manifest. To find attacks independently of tuner output, the script scans 24 ms Hann windows every 2 ms. A burst needs four consecutive windows above 0.42 in unnormalised FFT magnitude in bins 100–105 (4167–4375 Hz). Bursts less than 100 ms apart are grouped. This amplitude threshold applies only to this recording. Each timestamp is the centre of the first qualifying window and approximates the acoustic onset. Intervening pitches and onsets were marked manually from the spectrum. A separate 128 ms Hann spectrum checks the strongest line from 1800 to 4450 Hz against every guide. The measured C8 peaks lie between 4239 and 4243 Hz. The shared C8 guide is 4250 Hz to allow for the piano's stretch and split modes.

Strict matches require three consecutive native outputs within 50 cents before the next attack or 500 ms, whichever comes first. The gap check also requires two blank outputs immediately before the first run. The latter is primarily meaningful for repeated pitches. The replay is continuous from the start of the recording. Cropping to the attacks would discard adaptation history.

Use the two full-length, ten-column host captures named by mode and zero padding (for example, standard-256.csv). Use the v014 baseline and the v015 candidate that supplied the supplementary streams. Their SHA-256 digests are in streams.csv. The script reads existing captures and never launches a player. With Python and NumPy installed, run from the directory containing InstrumentTuner110_Dev and work.

```sh
python3 InstrumentTuner110_Dev/tests/release15/repeats/score_repeats.py \
  --pcm work/94.f32 --reference work/reference/piano --candidate work/release/piano
```

These 48 kHz captures use the release engine. Raw audio and host binaries are excluded. The following command verifies summary.csv from the packaged trials.csv without those inputs.

```sh
python3 InstrumentTuner110_Dev/tests/release15/repeats/score_repeats.py --verify
```
