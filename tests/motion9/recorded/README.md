# Recorded MONO pitch-motion panel for v0.0.9

The existing 14-recording panel in `tests/dynamics/recorded_turns.py` is retained. This separate panel extends it to the eight instrument families and all available octave-band strata of the expanded corpus. The source sounds are real recordings, but the imposed motion is synthetic.

## Selection and replay

The frozen `manifest.csv` contains 82 recordings, selected deterministically before inspecting any engine output. Each family × band cell contributes three different recordings when available (two for the two smallest cells). Candidate sources must have no existing review exclusion and at least 1,150 ms available after the annotated onset. The selection prioritizes underrepresented instrument kinds, source collections and dynamics; hash ordering resolves remaining ties. This is a diagnostic panel rather than a random estimate of population-wide accuracy. The panel does not contain extreme-low C0 recordings.

Each source is replayed in both Standard and Strong suppression with A4 = 440 Hz, automatic chromatic mode, microphone profile, the existing native driver in direct-input mode and each clip's original sample rate. Replays begin from a fresh engine with 500 ms lead-in. A single no-warp control per source/mode is shared by four or five variants. This yields 738 variant comparisons and 164 controls (902 total replays).

| Path | Movement | Timing after annotated onset |
| --- | --- | --- |
| Fine | ±0.5, 1, 3 or 5 cents | 300–550 ms |
| Medium | ±10, 20 or 40 cents | 280–520 ms |
| Late | ±3, 10 or 20 cents | 600–790 ms |
| Wide | ±70 or 125 cents | 250–520 ms |
| Reverse | 20 cents in one direction followed by 32 cents in the other | 250–440 ms and 580–800 ms, in alternating sources |

Every variant then holds its final offset until 1,100 ms. Direction and amplitude are balanced across the deterministic schedule. This corpus contains short clips, so multi-second sweeps and deep late-decay experiments remain in the synthetic and field panels. No artificial sustain looping is introduced.

A centered 193-tap FIR low-pass at 90% Nyquist is applied identically before all resampling. Common headroom scaling, 16× polyphase upsampling and cubic interpolation produce the control and its variants. The integral of 2^(cents/1200) sets the time map. Thus the phase remains continuous and the real source's timbre, modulation and attack evolve along the same warped source clock. A faster playback clock also changes the envelope timing and inharmonic content. This does not fully model the physical changes of string tension, reed dynamics or a moving slide. All cases assert identical native output before the imposed movement, and store a digest of the actual float32 input.

For joint beat and motion tests, use the independently synthesized panel and actual recordings of beating. A single global pitch warp preserves and time-warps whatever beating the original recording contained, but cannot prescribe its depth, phase or separation.

## Measures

- `frames.csv.gz` contains post-motion native outputs, the exact time-warp cents, mapped source time, a time-mapped unwarped engine output and an independent approximate spectral reference. Only finite neighboring observations are interpolated.
- The independent spectral path is derived from a centered 90–260 ms Hann window with peak interpolation and a consistent cluster of at least two partials around the catalog label. It is **approximate** and may be biased by natural vibrato, inharmonicity, ensemble beating and unresolved low notes. Missing evidence is recorded explicitly, and the catalog spectral offset serves as the fallback for coarse 50-cent scoring. Do not interpret this path as sub-cent acoustic ground truth.
- `post_missing` and `post_wrong` count separate events. Wrong means a tracked output more than 50 cents from the warped coarse source reference. Octave counts use ±60 cents around one or two octaves of error. These are not absolute app failure counts, especially near the ends of the source samples.
- Paired response is the warped output minus the no-warp output at the mapped source time, compared to the imposed cents. Pair eligibility requires both tracks, and the unwarped control within 50 cents of the coarse reference. Valid pairs additionally require the warped result within 50 cents of the expected pitch. Relative scoring can conceal an absolute bias common to both paths; the coarse-reference counts therefore remain separate. Never count missing pairs as accurate.
- `late_error_median_c` measures median absolute relative error in the final hold (after 120 ms of settling, or 970 ms if earlier). `settled_1c` marks three consecutive eligible frames in that interval within 1 cent. `midpoint_delay_ms` measures when an eligible track first crosses half of the imposed initial ramp against the mapped control. Negative times can occur from noise and natural variation. No reported crossing is a distinct outcome, not zero delay. For the reverse path the search stops at the end of the reverse ramp. The 1-cent target is a comparison metric, not an absolute tuning guarantee.
- `compare.py` verifies trial identity, sample digest, native frame clocks and reference data before comparing candidate and baseline. It reports missing/wrong/coverage changes, midpoint gains/losses, settling counts and the relative errors on exactly the **same** valid late frames from both versions (at least three common frames per trial). Summaries include family, register, path and suppression mode. Report per-trial regressions alongside aggregate gains.
- Sample timestamps describe the native audio stream, not phone display latency. Independent spectral evidence at very short terminal tails can disappear, and the coarse reference fallback can differ from audible pitch. Inspect disputed cases rather than silently excluding them.

## Reproduction

Install Python 3 with NumPy, SciPy and SoundFile (the project already uses these in `tests/dynamics`). Build each native `play` from its corresponding app source using the existing `tests/range/native.py` driver. Use the same corpus, native driver configuration and manifest for all versions.

```sh
python3 run.py --corpus /path/to/InstrumentTuner110_RealAudio \
    --play /path/to/v008/play --out recorded008
python3 compare.py recorded008
python3 run.py --corpus /path/to/InstrumentTuner110_RealAudio \
    --play /path/to/v009/play --out recorded009
python3 compare.py recorded008 recorded009
```

The run metadata records driver hash, manifest hash and generator hash. The manifest also records source clip digests. Source audio and app code are not bundled into this test panel. Keep waveform and midpoint metrics separate from the old recording acquisition panel and the controlled beating regressions.

### Small-motion follow-up

Run `python3 response.py recorded008 recorded009` after both runs. This stricter complementary metric requires a three-frame midpoint crossing and three consecutive late frames within the smaller of 1 cent or 25% of the imposed final motion. For a ±0.5-cent test this is ±0.125 cent, so an unchanged output cannot appear settled merely by remaining within a whole cent. Interpret such small values only as relative time-warp response. Natural fluctuations, the source clock mapping and detector errors can contaminate relative measurements. A missing crossing remains unscored and must be counted. In `response.py`, the first ramp crossing for reversal must precede the second ramp.

A quicker engineering screen is available in `quick.py`. It selects twelve named clips including the baseline stalls and easier controls across the eight families. It uses the same full-manifest indices and source inputs, extracts corresponding baseline rows without rerunning v0.0.8, and captures the candidate in a requested output directory. It is deliberately biased and does not replace the complete panel.

```sh
python3 quick.py --corpus /path/to/InstrumentTuner110_RealAudio \
    --baseline recorded008 --play /path/to/candidate/play --out quick-test
```
