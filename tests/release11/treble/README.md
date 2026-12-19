# Weak upper-register attacks

## Decision

Three quiet repeated C8 attacks in recording 2594 carry energy near 4,245 and 4,260 Hz. Lower action noise dominates the short spectrum. In v0.0.10 the short and main spectra can both show that upper line without producing a usable observation. The [field comparison](../field/README.md) keeps these three strikes separate from the four louder repeats and from the two chromatic passes.

The added observation applies to Standard MONO with microphone input and automatic chromatic selection. Its lower limit follows B7 on the current A4 grid. The engine keeps its existing C8 margin and target checks. It leaves other notes to the ordinary path when there is a resolved lower series, a valid short candidate, or an existing observation above 1.0.

- The line must reach at most 20% of the amplitude of the strongest musical peak, contribute 20–68% of the high-band RMS in amplitude and stand out within the band above 2,550 Hz. The short and main estimates must agree within 0.75%.
- Entry requires an onset, short-window phase coherence and a separate phase check on two non-overlapping blocks. Competing upper lines and coherent integer divisors through order six can veto entry. The ordinary transient and HMM checks still run.
- During the first three voiced hops the fallback can support only the existing state within 16 cents, with a score below both entry thresholds. It cannot create a different target during that support period.

## Rejected variants

The initial scratch implementation looked for a masked line from 2,700 Hz in both modes. In an isolated replacement of the v0.0.10 treble unit, Strong gained seven of the 27 quiet-repeat trials but lost five louder trials, dropping from 34/36 to 29/36. A marginal early reading could interfere with the rest of the attack. Strong therefore retains its prior acquisition path.

The Standard-only 2,700 Hz version recovered 16 of 27 quiet repeats, but promoted early overtones of lower guitar, bowed string, wind and piano notes. The initial direct-recording comparison flagged 26 cases for review. During the piano descent with 512 leading samples, the G5 to F sharp 5 transition was also late. The first F sharp 5 reading moved from 30.800 to 30.966 seconds, outside the 30.930 second scoring cutoff.

Raising the lower bound to the B7 grid alone allowed a C sharp 4 guitar recording to nominate another upper peak near 4,228 Hz. The final check also rejects an independent line above 2,550 Hz farther than 48 cents away, at least 40% as strong and with local prominence of at least 3. All 26 flagged direct trials regained their v0.0.10 pitch classification strings in the narrowed replay. These development comparisons informed selection. Use the [regression suite](../regression) for the full release totals.

## Reproduce the extra controls

Use the two native batch drivers built by `tests/range/native.py`, NumPy and SciPy. Start in the development archive root. Set `OLD_BIN` and `BIN` to the v0.0.10 and v0.0.11 build directories. The input is the exact private 48 kHz mono float32 PCM of recording 2594. The script checks its digest against the [field manifest](../field/inputs.csv). No audio is archived.

~~~sh
python3 tests/release11/treble/check.py \
  --pcm /path/to/decoded/94.f32 \
  --baseline "$OLD_BIN/jobs" --candidate "$BIN/jobs" \
  --out build/treble
~~~

The comparison draws the three weak attacks from `field/piano.csv`. Each extract starts 60 ms before the annotated onset and ends 310 ms after it. Five references (390, 415, 440, 466 and 490 Hz) and three offsets (−75, −26 and +20 cents from nominal C8) yield 45 trials per treatment. The resampling ratio uses the nearest numerator over 1,000 and the actual ratio determines the shifted guide. Changing playback speed also changes attack duration and decay. Each clip has 500 ms of leading silence and 250 ms of trailing silence. The batch driver sends direct samples at their rendered level into a new Standard MONO engine with the microphone input profile. The separate full-recording replay uses callback gain emulation.

The four treatments are applied before resampling.

| Treatment | Input | Meaning of a near-high reading |
|---|---|---|
| source | Original excerpt | The engine follows the intended upper line. |
| lowpass | Zero-phase 14th-order Butterworth low-pass at 2,900 Hz | The high component was attenuated. A surviving response warrants inspection. |
| brief | Low-pass residual plus the removed band under a Gaussian envelope centered 43 ms after onset with 2 ms e-folding half-width | A short high-frequency impulse should have little persistence. |
| lower_root | Original excerpt plus a sine at half the 4,250 Hz guide, peak scale 0.003, 3 ms rise and 170 ms exponential decay | Two octave-related components coexist. This checks whether the upper component wins in the presence of a lower root. |

A near reading is within ±50 cents of the transposed upper guide in the first 500 ms following onset. Stable requires three consecutive near readings. The lower-root condition contains genuine upper and lower components. It measures ambiguity in MONO selection. A silent result and a lower-note result both count as no upper response here.

[Per-trial results](../../../validation/v011/treble/transposed.csv) and the [summary](../../../validation/v011/treble/summary.csv) keep the upper response definition identical for every treatment. Source gains are desirable. More upper responses under the three controls merit scrutiny. The transformed examples reuse three excerpts of the same key in one session and cannot estimate population-wide performance.

## Extra control outcomes

| Upper guide | v0.0.10 stable | v0.0.11 stable | v0.0.10 any | v0.0.11 any |
|---|---:|---:|---:|---:|
| Original transposed | 27/45 | 30/45 | 27/45 | 30/45 |
| Low-pass | 0/45 | 0/45 | 0/45 | 0/45 |
| Brief impulse | 0/45 | 0/45 | 0/45 | 0/45 |
| Lower root added | 0/45 | 2/45 | 0/45 | 16/45 |

Both stable changes in the octave mixture occurred at A4 = 390 Hz and −75 cents. The two cases had five and three near-high frames respectively. The extra lower-reference columns in the per-trial table show stable lower-root readings for the same nine of 45 mixtures in both builds. One of those trials also had a stable upper reading in v0.0.11. If the lower sinusoid is the intended target, these are upper-octave errors. The original upper component remains present in the input. Testing a stronger early half-frequency veto on genuine high notes and lower-note harmonics is a follow-up.
