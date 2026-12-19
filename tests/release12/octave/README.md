# Octave tests in the 880–1,145 Hz band

[Results](../../../validation/v012/octave/README.md) · [Comparison](../../../validation/v012/octave/summary.csv)

The [earlier probes](../../trace8/overtones.py) use roots from 625 Hz upward. This panel reuses their generator and frame classifier with six lower roots. It tests whether a new upper note wins while the original note rings and whether the existing 2f partial alone can trigger the same switch.

## Cases

Roots of 440, 463, 497, 524, 560 and 572 Hz put unshifted 2f at 880–1,144 Hz. Each root has four scenes, two sample rates (44.1 and 48 kHz) and two suppression profiles. The total is 96 deterministic trials. Each uses a fresh chromatic MONO engine at A4 = 440 Hz, MIC profile and Standard response. The gate is −66 dBFS for Standard and −68 dBFS for Strong. The driver uses direct samples without callback gain.

After 500 ms of silence the root and its partials enter with a 3 ms ramp. For three scenes a 4 ms change starts at 1.1 s. The modulation runs throughout its scene. Amplitudes below are relative to the initial root. The generator applies an overall 0.04 scale.

| Scene | Stimulus | Expected pitch |
|---|---|---|
| harmonic_surge | Increase 2f from 0.26 to 4.26 with a fixed root | Root |
| restrike | Increase the root to 3 and 2f to 8.26 | Root |
| modulated_partial | Cycle 2f between 0.26 and 4.26 at 3.3 Hz | Root |
| upper_attack | Add a tone at 2.008f and its weak upper partner at 4.046f | Upper octave |

The highest independent attack reaches 1,148.576 Hz, crossing the 1,145 Hz boundary. The declared target in each scene follows the generator's source identity. An isolated dominant upper sinusoid can be ambiguous on one channel.

## Flags

The prior sequence covers [0.7, 1.1) seconds and the scored sequence covers [1.1, 1.6). L and H mean readings strictly within 50 cents of the root or its double. X means any other pitch and a dash marks an untracked frame. The four fields low, high, other and silent count scored frames.

- established requires three consecutive L readings in the prior interval.
- acquired requires three consecutive H readings in the scored interval. any_high requires one.
- false_octave flags acquired on a root scene. missed_upper flags failure to acquire the independent upper attack.
- changed counts trials with a different prior or scored class sequence from v0.0.11. Equal classes can conceal small differences in frequency.

The summary counts all cases, including any without an established prior. Each file records a SHA-256 digest of the generated float32 PCM. The summary checks the input identities, flag consistency and sequence lengths before comparing builds.

## Reproduce

Run from the Dev root. Use extracted companion Android projects with OLD_APP pointing to v0.0.11 and APP pointing to v0.0.12. The original host used GNU g++ 14.2.0, GNU ar and NumPy 2.3.5. The existing native build helper also imports SciPy and SoundFile.

~~~sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
LAB="$(mktemp -d)"
python3 tests/range/native.py --app-root "$OLD_APP" --out "$LAB/bin011"
python3 tests/range/native.py --app-root "$APP" --out "$LAB/bin012"
g++ -std=c++17 -O3 -Wall -Wextra -Werror -I"$OLD_APP/app/src/main/cpp" \
  tests/real/play.cpp "$APP/app/src/main/cpp/mono/treble.cpp" \
  "$LAB/bin011/core.a" -pthread -o "$LAB/isolated"
CHECK=tests/release12/octave/check.py
python3 "$CHECK" --play "$LAB/bin011/play" --tag v011 --out "$LAB/results"
python3 "$CHECK" --play "$LAB/isolated" --tag isolated --out "$LAB/results"
python3 "$CHECK" --play "$LAB/bin012/play" --tag v012 --out "$LAB/results"
python3 "$CHECK" --out "$LAB/results"
cmp "$LAB/results/summary.csv" validation/v012/octave/summary.csv
~~~

The isolated executable compiles the new treble translation unit against the previous headers. Its definitions resolve before the linker scans the v0.0.11 static archive. The old treble object stays unused. Both source trees remain unchanged. The isolated run excludes other v0.0.12 changes. The generator writes temporary PCM in a scratch directory and deletes it after capture.

For a results-only check, copy the archived CSVs into a temporary directory and run the summary command. This step needs Python and NumPy.

~~~sh
LAB="$(mktemp -d)"
cp validation/v012/octave/*.csv "$LAB"
python3 tests/release12/octave/check.py --out "$LAB"
cmp "$LAB/summary.csv" validation/v012/octave/summary.csv
~~~
