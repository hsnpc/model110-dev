# Independent MONO attack controls

[Results](../../../validation/v012/attacks/README.md) · [Case generator](stimuli.py) · [Scoring](score.py)

These offline controls ask whether an arriving note takes over while another note rings. Playback begins with a fresh engine per mixture. The prior sound, gain, tracker and strobe state continue uninterrupted across the tested onset. The controls use no soundtrack, time labels or thresholds taken from an individual performance.

## Inspect the archive

From the extracted development kit, run the following with Python 3.11 or later and NumPy. Keep Python assertions enabled. The check validates split boundaries, input equality, capture digests, hop counts, deadlines, a controlled reversion, the two sample clocks and byte-for-byte regeneration of the score tables. It uses the saved numerical traces.

```sh
export PYTHONDONTWRITEBYTECODE=1
python3 tests/release12/attacks/check.py validation/v012/attacks
```

## Reproduce the captures

Use a Linux host with a C++17 compiler, GNU ar, Python, NumPy, SciPy and SoundFile. The release host used Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, SoundFile 0.14.0 and GNU g++ 14.2. Set AUDIO to the separate InstrumentTuner110_RealAudio folder containing catalog.csv, sources.csv and clips. Set OLD_APP and APP to extracted v0.0.11 and v0.0.12 app roots. A fresh temporary directory keeps PCM and native binaries outside both packages.

```sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
LAB="$(mktemp -d)"
TEST=tests/release12/attacks
python3 tests/range/native.py --app-root "$OLD_APP" --out "$LAB/old"
python3 tests/range/native.py --app-root "$APP" --out "$LAB/new"
python3 "$TEST/run.py" --audio "$AUDIO" --work "$LAB/main"
python3 "$TEST/run.py" --audio "$AUDIO" --work "$LAB/extra" --supplement
for panel in main extra
do
    dest="$LAB/results"
    if [ "$panel" = extra ]; then dest="$dest/supplement"; fi
    python3 "$TEST/run.py" --work "$LAB/$panel" --build "$LAB/old" \
      --cpp "$OLD_APP/app/src/main/cpp" --out "$dest/baseline"
    python3 "$TEST/run.py" --work "$LAB/$panel" --build "$LAB/new" \
      --cpp "$APP/app/src/main/cpp" --out "$dest/candidate"
    python3 "$TEST/score.py" "$dest/baseline" "$dest/candidate" --out "$dest"
done
python3 "$TEST/alignment.py" "$LAB/results" --work "$LAB/main" \
  --old "$LAB/old/play" --new "$LAB/new/play"
python3 "$TEST/check.py" "$LAB/results"
```

For iteration, pass `--split development` to the candidate capture and run the scorer against the full baseline. Keep the reserved recordings for the frozen comparison. Floating-point output hashes can vary across platforms. Compare builds replayed on the same machine.

## Input design

The main set has 320 cases per suppression profile. Development and holdout each contain 72 recording mixtures and 88 generated cases. The supplement adds 14 recording mixtures to each split. The split assigns entire bank instruments and their upstream SHA-256 identifiers together. The main set uses 39 and 38 distinct upstream files. The combined set uses 41 and 40. Holdout applies to the first candidate comparison in this transition experiment. The same reserved panel was replayed on the final build after the original aggregate results were available. Previous release panels have evaluated isolated notes from the same library. Repeated samples, transformed variants and paired alternatives make these correlated stress tests.

| Category | Development input | Reserved input |
|---|---|---|
| Tines | Mbira | Kalimba |
| Bars | Sustained vibraphone, xylophone | Marimba, glockenspiel |
| Plucked strings | Harp, electric guitar | Classical guitar, pizzicato violin |
| Struck strings | Felt upright | Kawai upright |
| Air column | Flute | Clarinet |
| Bowed strings | Violin | Viola |
| Bass arrival | Electric bass over harp | Pizzicato double bass over classical guitar |

- The recording pack supplies measured line frequencies and individual onsets. A screened source needs at least 900 ms of material, absolute reference offset below 38 cents, line within 19 dB of the strongest peak and agreement with the estimated reference within 17 cents. Choose the nearest available key with deterministic ID ordering. Some mixtures use two transpositions of one excerpt. Polyphase resampling transposes the entire sound and also changes its duration. The guide follows the measured line times the actual speed ratio. Individual transpositions can reach six semitones.
- Main recording mixtures include 64 semitone or whole-tone changes, 20 octaves, 12 other intervals, 16 returns, 16 repeats and 16 bass arrivals. A return is an A–B–A sequence with the last A scored. Detuning and the configured A4 of 390, 435, 440, 465 or 490 Hz move the pitches away from a fixed grid. The main recordings use 150–530 ms leads. Their nominal relative onset levels range from −9 to +12 dB after normalizing each attack's first 140 ms RMS and before applying separate decay envelopes. The instantaneous ratio to the remaining tail varies.
- Generated leads span 150–1,200 ms. Cases include 32 sparse changes around several boundaries, 16 true octaves with additional components paired with 16 isolated second-partial swells, and 16 simultaneous bright lower strikes paired with 16 independent high strikes at the same upper frequencies. The modal ratios span about 4.01 to 9.46. The common one-line attack can be ambiguous. Pairs share phases and noise. The holdout generator varies seeds, ratios and frequencies.
- Six staggered upper-note mixtures test false common divisors. Each has three alternatives with coherent true bass, absent 1f or staggered bass partials. The low guide for true arrivals spans about 43–170 Hz. The 56 remaining controls cover ringing, close stationary tones, amplitude troughs, continuous sweeps, vibrato, repeated plucks and swelling upper partials.
- The separate supplement retains the original 16 recorded bass tests and pairs each with a causal tenth-order Butterworth high-pass on the arriving bass at 1.51 times its guide. A Hann projection from 130 to 490 ms measures 1f and 2f amplitude change on that isolated component before final mix scaling. Filtered bass still contains residual 1f. Six generated cases in the main set omit 1f entirely. Twelve additional mixtures stretch the preceding recorded note down in pitch to keep it audible at leads of 760–1,200 ms. Tail RMS covers the following 80 ms of that component alone, before final scaling.
- Both native clocks receive mono little-endian float32. The companion jobs driver enables the release microphone gain emulator in 256-sample blocks and sets A4 per case. At A4 440, every capture is compared byte for byte to the stock play executable in MIC mode. These captures omit the phone's acoustics, audio processing and UI polling.

## Scoring

`inputs.csv` supplies onset sample, rate, guide, prior note, seeds, levels, source identifiers and hashes. The numerical frames retain full exported precision. Each run receives one window from onset inclusive to 500 ms exclusive. The first stable match requires three consecutive tracked estimates within ±50 cents of the guide. The moving bend and vibrato use their known instantaneous trajectories. The two-tone control uses the lower component as nominal guide.

- `first_ms` starts the qualifying run. `stable_ms` ends it. A fast hit completes by 250 ms. Delay changes use integer hops of 1,144 samples at 48 kHz or 1,050 samples at 44.1 kHz. The paired median uses completion times from jointly successful cases only.
- `pre_target` and `pre_old` mark any match in the previous 100 ms. `pre_stable` requires three target matches in that interval. `confirmed` excludes hits with any pre-existing target match. Repeats and continuous motion belong to the retention group. A correct continuation cannot establish whether a fresh strike was recognized.
- Each hop is counted exactly once in `correct`, `previous`, `other` or `blank`, in that order. Near a semitone boundary the two acceptance ranges may overlap. A correct match takes precedence. Prior-note duration sums the previous-note hops times the hop duration. `late` uses 100–500 ms. A reversion counts prior-note hops after first confirmation. `reverted` requires a consecutive run of at least three.
- `upper` counts wrong voiced estimates within ±50 cents of the explicitly constructed upper line. `up` and `down` count unrelated wrong hops one octave from the guide, excluding the prior note. `sub190` counts outputs below 190 Hz only in the staggered upper-only mixtures. `divisor` counts estimates near their designated false roots. These diagnostics are subsets of the error counts. `wrong_run` excludes blanks. Run lengths are in hops and group values are maxima.
- The `changes` rows in groups.csv exclude retention controls. The `source` rows include them. Group breakdowns overlap. The review file flags lost hits, extra delay over one hop, lost fast hits, fewer correct hops and increases in other pitches, blanks, sustained reversions, suspect upper or false bass readings. It intentionally retains mixed outcomes such as a gained hit with a later reversion.

Use the tuning and strobe protection panels for sub-cent tracking, phase and short amplitude valleys. This transition test's broad pitch window cannot establish stability at that scale.

## Targeted alignment review

Two development mixtures had mixed outcomes in Strong during early trials. The separate alignment panel revisits those two cases after adding 0–2,048 silent samples in steps of 256. It checks exact agreement at zero padding and stores the complete numerical traces. The additional starts share one underlying signal per case. Report them separately from the main success counts and reserve them for diagnosing alignment sensitivity.

## Additional high-order diagnostic

After the first release candidate was built, a separate generator paired pitches corresponding to adjacent 10th through 17th partials of a low frequency, in both directions. Six cases play only the high tones. Twelve more keep those tones ringing and add a genuine lower series 217 ms after the second strike, either complete or without 1f. The six guide roots span 21.54–66.73 Hz. Score the last onset in each case. These deliberately selected signals are separate from the frozen controls. Identical output can demonstrate preserved behavior on these inputs. It cannot prove that an internal safety check fired.

```sh
python3 "$TEST/orders.py" "$LAB/old/play" "$LAB/new/play" --out "$LAB/results/orders.csv"
```
