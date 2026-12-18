# MONO decisions and targeted controls

Run from InstrumentTuner110_Dev. Extract the application and unchanged expanded RealAudio archive as sibling folders. Use Python 3.10+ with assertions enabled and the same dependencies as [the recording comparison](../range8/README.md). Define B7 and B8 as absolute paths to separate native driver folders built by tests/range/native.py. APP7 is the v0.0.7 source folder. Keep the immutable release results in validation/v008.

~~~sh
OUT="$PWD/build/spot8"
mkdir -p "$OUT"
python3 tests/trace8/trace.py --app "$APP7" --build "$B7" --out "$OUT/trace7"
python3 tests/trace8/trace.py --build "$B8" --out "$OUT/trace8"
python3 tests/pre008/lab/quick.py --build "$B8" --out "$OUT/quick"
python3 tests/pre008/lab/replay.py --candidate --build "$B8" --out "$OUT/diagnostics"
python3 tests/pre008/lab/summarize.py --run "$OUT/diagnostics"
python3 tests/pre008/handoff/replay.py --play "$B8/play" --out "$OUT/handoff"
python3 tests/trace8/overtones.py --play "$B7/play" --out "$OUT/overtones007.csv"
python3 tests/trace8/overtones.py --play "$B8/play" --out "$OUT/overtones008.csv"
python3 tests/trace8/strikes.py "$B7/jobs" "$B8/jobs" "$OUT/strikes.csv"
~~~

## Reading the diagnostic trace

This tool instruments temporary copies of the seed scorer, engine and selector with stderr output. All 11 clips run through Standard and Strong. The check compares the full frame CSV from each instrumented job against the unmodified jobs driver from that same build. A mismatch aborts. The SHA-256 values in checks.json refer to driver stdout. The source archive contains no debug writes. These traces do not measure CPU time.

- A hop record gives raw samples consumed, prior active Hz, NSDF pitch and clarity, onset flag, then raw and cleaned spectral RMS. The direct recording has a nominal 24,000-sample lead at 48 kHz. Only hops reaching the observation stage are instrumented.
- A lines record gives bin width and prominent peak tuples in Hz/amplitude/SNR/sharpness/coherence order. The main bank comes first. A short spectrum appears after the final verification stage when present. Each frame is a non-owning view of its current bank.
- A gate record gives bin width, seed Hz and the last continue site in the scoring source. A score record gives bin width, seed Hz, refined Hz, total score, clarity and resonant-line flag. The tracer uses #line to retain the matching source numbering. A gate can skip one seed while another seed represents the same note.
- The named stages list valid candidates as frequency/score/clarity. In v0.0.8 the additional resonance comparison runs between verifyTreble and selection. The win record gives HMM frequency, score and validity. The pub record gives measured and target Hz after the final tracking and publication checks. The other replay outputs include every published frame.

## Additional controls

The 128 overtones cases span four lower pitches, two harmonic orders, two sample rates and both suppression modes. Three groups change only the existing note (abrupt harmonic growth, re-strike, beating partial). The fourth adds a slightly detuned new attack. L and H are within 3.5% of the original and upper frequencies respectively, X is another result and a dash is silence. Inspect established alongside acquired and any_high. These deliberately broad classifications have a different tolerance from the 50-cent recording tests.

The 108 strike cases use nine high frequencies away from a fixed MIDI grid, two sample rates and both modes. Each pair contains the same generated impulse and broadband noise. Three variants add a short decaying three-line attack, a two-millisecond click, or a harmonic series dominated by its ninth partial. The last group uses the lower fundamental as its target. A click has no expected pitch. The status strings distinguish correct, missing and wrong frames. The parameter sweep is small and was used during development.
