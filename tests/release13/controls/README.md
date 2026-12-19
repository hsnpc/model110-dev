# MONO controls for alternate fundamentals and upper attacks

[Paired results](../../../validation/v013/controls/README.md) · [Signal generator](probes.py) · [Host capture](capture.py) · [Scoring](score.py) · [Verification](check.py)

These synthetic controls ask two questions. Can the tuner tell a weak bass string from separately struck notes with the same combined spectrum? Can it keep the root when a fourth partial grows and still transfer to a real high note? The cases deliberately make those decisions difficult. Use them alongside the field recordings and instrument bank.

## Trial design

The generator makes 122 float32 PCM signals. Standard and Strong each receive all 122 through the MIC path, plus a subset of 44 through the pickup path with direct samples. Each build yields 332 trials and 19,870 output frames. The 90 development and 32 reserved inputs have disjoint root frequencies. The reserved split changes the pitch, phase, envelope and alignment combinations while reusing the same synthesis families. The baseline includes both splits. The split measures robustness to parameter choices, with limited transfer to real instruments.

Every case starts with a fresh engine. Its gain and all pitch history continue through the event. The driver runs automatic chromatic MONO at 44,100 or 48,000 samples per second with Standard response, source references from 390 to 490 Hz and intentional detuning. The gates are −66 dBFS for Standard and −68 dBFS for Strong. The MIC path uses the common 256-sample callback emulation from [play.cpp](../../real/play.cpp). The pickup path directly supplies samples to the pickup input profile. This path does not model an interface, sensor or phone hardware.

| Group | Inputs | Source history and intended estimate |
|---|---:|---|
| weak_root | 16 | One stiff string with eight decaying components. The fundamental starts at a nominal amplitude of 0.014 relative to the fifth harmonic. Follow the root, 14.61–130.36 Hz. |
| missing_23 | 16 | Near-simultaneous orders 2 and 3 of a single missing fundamental. Follow their common root. |
| separate_23 | 16 | Order 2 starts 510–582 ms earlier. Follow the latest and strongest attack at 3f. |
| missing_456 | 16 | Near-simultaneous orders 4, 5 and 6 of a single missing fundamental. Follow the common root. |
| separate_456 | 16 | Three staggered attacks with the middle one halfway through the lead. Follow the latest and strongest attack at 6f. |
| fourth_swell | 14 | Increase the existing fourth partial of a decaying stiff string with continuous phase. Retain the root. |
| upper_pluck | 14 | Start a new tone with its own phase and weak second and third partials over the original ringing string. Follow the new pitch at nominal 4f or offset by −18 or +24 cents. |
| damped_pluck | 14 | Use the same independent upper attack and damp the first string from the new onset with an 8 ms time constant. Follow the new pitch. |

Each sparse missing-root case starts the lower components 5 ms before the final component, using a linear 5 ms ramp on each. Its staggered counterpart moves the lower attacks earlier and preserves their phases. The two raw signals from the final onset through the scoring deadline are **byte-identical**. The driver may transform them differently because of gain history. The latest attack is the guide on the staggered signal, while the common fundamental is the guide on the single-source signal. An isolated segment cannot resolve the ambiguity. Count both members together as well as separately.

The three upper cases share the same prior string. The 14 independent attacks span 394.72–4,542.08 Hz. The initial baseline panel included the ringing attack only. After seeing that every ringing 4f attack failed in both MIC profiles, a damped variant was added before comparing the candidate. All 17,716 original frames were checked for identity on the expanded baseline. No original case was removed.

## How to read the scores

- The observation time is the sample count at output availability. The interval begins at the last attack or start of the swell and ends just before +500 ms. Each interval contains 21 analysis hops. One hop is 1,050 input samples at 44.1 kHz or 1,144 at 48 kHz.
- A guide hit needs three consecutive readings within ±50 cents. Its time is the third reading in that run. The same rule checks guide or prior-note presence in the preceding 200 ms. On transition cases, confirmed hits exclude pre-existing guide runs. A held note in a swell can satisfy the hit rule before the distinctive fourth partial becomes strong. Always inspect the endpoint and late errors too.
- Each scored hop receives exactly one code. G matches the guide. R matches the designated rival in inputs.csv. P matches the previous pitch when it is distinct from both. O is another tracked pitch. A dash is a blank. In the weak-root case the rival is the octave. In a ringing upper attack the old pitch is also the rival and receives R.
- The endpoint requires three correct final readings. A late rival lock requires three consecutive R readings from +200 ms through the end of the interval. A late wrong run counts three consecutive wrong voiced readings even if the wrong pitches differ. A late blank run requires three untracked readings. A trial may exhibit more than one of these behaviors.
- The pair table requires both independent outcomes for the same pitch and input route. It pairs the two sparse histories and pairs the fourth swell with the ringing attack. Weak roots and damped attacks remain standalone controls.
- A changed frame in the paired table has any difference in the recorded sample, tracked flag, frequency, target, clarity or RMS over the entire trial. Changed classes compare the 21 scored hops only. All numeric differences are candidate minus baseline. A new rival lock, wrong run or blank run is counted only on the same trial that lacked that flag earlier. Offsetting gains cannot erase a lost control.

Input hashes use little-endian float32 bytes. The archive includes compressed numerical output for all trials. Its checks cover trace and input digests, sample clocks, complete trial membership, paired waveforms, deterministic classification, timing, pre-existing notes and regenerated comparison tables. Checking the complete PCM digest may require the same NumPy build and host math libraries.

## Verify the archived results

Run from the development root with Python 3.11 or later and NumPy, with assertions enabled. The validation host used Python 3.12.16 and NumPy 2.3.5. Omit the PCM verification flag when checking only the captured traces.

```sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 tests/release13/controls/check.py validation/v013/controls --verify-pcm
```

## Rebuild and reproduce

Use a little-endian Linux host, a C++17 compiler, GNU ar and the Python dependencies of the native helper including NumPy, SciPy and SoundFile. Set OLD_APP and APP to the unpacked Android source roots for v0.0.12 and v0.0.13. Run with a clean temporary output tree.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
LAB="$(mktemp -d)"
CTL=tests/release13/controls
python3 tests/range/native.py --app-root "$OLD_APP" --out "$LAB/bin12"
python3 tests/range/native.py --app-root "$APP" --out "$LAB/bin13"
python3 "$CTL/capture.py" --build "$LAB/bin12" --cpp "$OLD_APP/app/src/main/cpp" --out "$LAB/out/v012"
python3 "$CTL/capture.py" --build "$LAB/bin13" --cpp "$APP/app/src/main/cpp" --out "$LAB/out/v013"
python3 "$CTL/score.py" "$LAB/out" --verify-pcm
python3 "$CTL/check.py" "$LAB/out" --verify-pcm
cmp "$LAB/out/summary.csv" validation/v013/controls/summary.csv
```

Each capture compiles a temporary batch driver against the provided core archive. It checks 16 A4 = 440 Hz MIC trials against the normal host player byte for byte. Generated PCM and the temporary driver are removed automatically. The scorer writes numerical tables in the supplied output tree. The checker uses a separate temporary directory and leaves the archived files untouched.
