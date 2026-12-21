# Dominant upper partials during acquisition

This independent synthetic control challenges a MONO fallback that can promote a strong short-window resonance before the main bank supplies a stable estimate. It checks how the fallback handles the even stronger upper partial of a real lower tone. No tone label is sent into the tuner.

The initial 48 kHz block covers eight lower frequencies, including common open-string pitches. The loudest component is the second, third or fourth partial where its frequency lies between 220 Hz and 1,150 Hz. The actual fundamental amplitude takes 2.5%, 6%, 12% or 25% of that component, and the consecutive higher partial takes 0%, 9% or 20%. The attack lasts 5 ms, followed by exponential decay. These 228 waveforms informed the subharmonic veto. The 44.1 kHz extension changes the roots, phase, support, leading silence, amplitude ratios and ramp after that choice. Each waveform receives a fresh engine, chromatic A4 = 440 Hz, direct input and the microphone profile in Standard at −66 dBFS and Strong at −68 dBFS. The input block size is 256 samples. Neither noise reduction in the phone nor microphone gain is simulated.

Run from the development kit with Python 3, NumPy, GNU C++17 and assertions enabled. The core files must correspond to the respective app sources. Build each by running `python3 tests/range/native.py --app-root "$APP" --out "$BUILD"` if needed. Keep the two build directories separate.

~~~sh
TEST=tests/release16/resonance/overtone.py
REPORT="$(mktemp -d)"
python3 "$TEST" --tag v015 --app "$OLD_APP" --core "$OLD_CORE/core.a" --out "$REPORT"
python3 "$TEST" --tag v016 --app "$APP" --core "$NEW_CORE/core.a" --out "$REPORT"
python3 "$TEST" --tag compare --out "$REPORT"
~~~

The per-trial CSV includes the waveform SHA-256, output digest and native pitch classes for the first 500 ms from onset. The digest covers the entire six-column stream including header with surrounding whitespace removed. R denotes a reading within 50 cents of the lower root, U denotes one within 50 cents of the dominant upper partial, X denotes any other voiced reading and a dash means unvoiced. A run count is a count of trials with three or more consecutive readings of that class. A trial can meet several run criteria. The added and lost columns are paired. The new frame columns count changed positions, even if a run already existed before the change. The reference is the generated fundamental. A fully dominant upper partial can be perceptually ambiguous. These are stress cases, not a population error estimate.
