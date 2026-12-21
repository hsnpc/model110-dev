# MONO extreme-bass fixtures and boundary contracts

This directory exercises two separate properties. The contract test calls the actual target resolver on a known candidate and checks the exact two rejection predicates taken from the scorer. The replay tests drive the complete native audio engine. Passing the first does not guarantee acquisition in the second.

## Reproduction

Run from the Dev directory with Python 3.12, NumPy, SciPy, SoundFile (or a compatible libsndfile reader), GCC 14, FFmpeg built with the Rubber Band filter and assertions enabled. Use the expanded audio archive with its original catalog. Set APP15, APP16, AUDIO, CORE15 and CORE16 to absolute paths of the two app folders, the extracted archive and the corresponding two portable core.a files. Compile each core against its own app headers using the shared Gemini host compiler. Use one fresh work directory and preserve the rendered PCM until both engines have finished.

~~~bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
T=tests/release16/bounds
W=$(mktemp -d)
V="$W/report"
run_bounds() {
  local version="$1" app="$2" core="$3"
  local opts=(--app "$app" --core "$core" --work "$W" --out "$V" --version "$version")
  python3 "$T/contract.py" "${opts[@]}"
  python3 "$T/replay.py" "${opts[@]}" --audio "$AUDIO"
  if [[ "$version" = v015 ]]; then
    python3 "$T/analyse.py" --work "$W" --out "$V" --version fixtures
  fi
  python3 "$T/analyse.py" --work "$W" --out "$V" --version "$version"
  python3 "$T/counterexamples.py" "${opts[@]}"
}
run_bounds v015 "$APP15" "$CORE15"
run_bounds v016 "$APP16" "$CORE16"
~~~

The candidate must replay the same rendered files. The analysis validates row alignment and input hashes. Native output hashes cover all six emitted fields, including lead-in, with trailing batch separators stripped. A changed hash by itself does not indicate an altered pitch.

## Contract scope

The harness locates the contiguous v015 scoring section at lines 217–221 by text. It extracts the two original predicates and the target variables verbatim to a host-only include. The test executable calls the production MonoEngine resolver using GCC access checks disabled for this translation unit, without changing the production class or core. It tests the pass or exit code, target and matched index. The combinations include 101 whole-Hz A4 values (390–490), 44.1 and 48 kHz inputs and 41 cases per setting.

- Line 217 rejects refined frequencies outside the candidate bank's actual window. Check both sides of the inclusive automatic bounds and bank-specific floors of 85, 880 and 1,145 Hz. Check the quarter-rate upper limit and the different preset and lock floors.
- Line 221 maps the surviving frequency to a target. Check both endpoints at offsets of 0, 49.99, 50.01, 55.999, 56.001, 58 and 80 cents directed outward. Check nearest preset selection, the 120-cent snap boundary and 12-cent hysteresis only on the held preset string. Check lock precedence, unlimited lock and endpoint locks spanning the automatic display margin.

These are finite candidate tests. They do not cover every possible sample rate or malformed input. No release guard is disabled.

## Acoustic panels

Each PCM starts a fresh MONO engine. Inputs are 256-sample direct blocks without simulated callback gain. Standard and Pro Strong use the microphone profile at −66 dBFS. Basic uses the microphone profile at −68 dBFS with Strong suppression. Pickup uses standard suppression at −66 dBFS. These profile names denote the selected DSP settings. The tests do not emulate a specific Android audio device.

- Ten screened recordings span the eight families. For each, transpose the measured guide (nominal frequency adjusted by catalog ref_delta_c) to C0 through G♯0. Rotate 390/440/490 Hz reference, −19/0/+13 cents and 44.1/48 kHz. This rotation is balanced across keys within a source but confounds some combinations. Do not infer isolated reference effects. Use rational polyphase resampling with pitch-ratio error below 0.05 cents. Attack duration changes with playback speed.
- Normalize each raw excerpt to a 0.05 peak before attenuation. Keep the raw, an 85 Hz second-order high-pass variant, and offline spectral masks below 1.25f and 3.25f with a half-harmonic cosine crossover. The masks suppress the first or first three orders. They can introduce pre-ringing. Also create C0 variants with a −10, −20 or −40 dB low shelf on the first order. These are controlled distortions of the same sources. The 85 Hz filter is a stress condition without a calibrated microphone response.
- Render 30 additional duration-preserving shifts using FFmpeg Rubber Band on C0, E0 and G♯0. These are exploratory. Extreme pitch shifts can modify transient timing, partials and even the apparent pitch.
- Audit each rendered recording independently in spectral.csv. Fit a Hann-windowed one-second, 20-order amplitude comb weighted by the inverse square root of order over ±200 cents. Mark the guide as supported when the highest comb lies within 50 cents and at least two local peaks fall within 50 cents of an expected order, each reaching 3% of the maximum magnitude below 2.3 kHz. This is a plausibility screen. It cannot resolve every octave ambiguity. Level columns use the strongest bin within 0.3 times the candidate frequency on either side of each harmonic, relative to the same maximum. Never retune labels in response to the tuner.
- Synthetic boundaries include 390, 440 and 490 Hz at ±60, ±55 and 0 cents with one or several harmonics, plus two missing-order spectra at C0. The full series is replayed on automatic, two-string preset and lock routes. The 60-cent outward shift intentionally exceeds the automatic ±56-cent display margin. Retaining a pitch estimate near an edge or producing an alias must be examined in context. The exact candidate test adjudicates the configured predicate.

The main windows use 250 ms lead and one second from the scheduled attack. Require three consecutive frames within 50 cents of the intended input frequency, counting the third frame under 500 or 1,000 ms. Blank-only trials have no tracked frame. Off3 records any three consecutive off-target voiced frames and octave3 records three within 50 cents of either octave. The track alphabet is + for an in-guide result, O for an octave, x for other voiced frames and - for missing. The conditional late error uses only matching frames after 500 ms and cannot estimate overall accuracy. Median delays in each build include its own successes. The paired columns compare only common successes.

## False low controls

In counterexamples.py, each of eight virtual roots between 16.38 and 67.09 Hz generates six overlaps of two harmonically rich sources. A fifth above or below and a fourth above arrive after a 600 ms sustained note, either exactly or 11.3 cents sharp. The root is absent. Report a held prior separately from a spurious common divisor. Two contrasting positive controls per root instead have simultaneous partials from one real missing-root series. Nine upper attacks with divisors from 9 to 68 come alone or with one of two short decaying impact levels. Nine positive controls play a genuine bass series under a bright upper partial.

Score the first 500 ms after the incoming note. P denotes the previous source, G denotes the hypothesized false low, L denotes any other pitch below both sources by over 50 cents, x denotes other voicing, + denotes the desired note, and - denotes missing. Each three-frame counter can overlap other flags. The guard outputs are deterministic synthetic stress tests and should be interpreted separately from the transposed recordings.

The pickup extension in partners.py includes the same 100 signals as counterexamples.py. At each of ten additional possible roots it tests nine arrivals of a genuine low note below a lingering 1.5f, 2f or 3f source. The low note can be a full, hollow, or sparse series. For the same roots it creates six two-source overlaps (three directions at −17.7 and +6.3 cents). Standard pickup and strong pickup both use −66 dBFS. The host-only pilot routes the existing source memory, pair rejection and partner handoff logic through automatic pickup as well as MIC. The pilot uses standard pickup alone. It changes no scoring constant. Do not add the shared 100 signals to the number of distinct controls.

~~~bash
for version in v015 pilot; do
  python3 "$T/partners.py" --app "$APP15" --core "$CORE15" --work "$W" --out "$V" --version "$version"
done
python3 "$T/partners.py" --app "$APP16" --core "$CORE16" --work "$W" --out "$V" --version v016
~~~

## Isolated rejection experiments

After generating the baseline and synthetic controls, reproduce the additional host-only v015 probe with the following commands. It uses the common scorer instrumentation from the sibling gates directory.

~~~bash
python3 "$T/test_gates.py" --app "$APP15" --core "$CORE15" --work "$W" --out "$V"
python3 "$T/gate_report.py" --out "$V"
~~~

The baseline trace must match the complete native stream digest before any bypass runs. These checks cover Standard and Basic direct input on each of 390 varispeed and 100 control fixtures. Each trace row contains the zero-based index in v015.csv or guards-v015.csv and a list of tuples. Each tuple records the exit line, total candidates, candidates within 50 cents after onset, unique near-guide hops, and first observed rejection sequence. For two-source and upper-only negatives, proximity is measured against the hypothetical false root. For positives it refers to the intended bass frequency. Upper-only negative fixtures and two-source fixtures are particularly useful to distinguish an improvement on weak bass from a new false low.

Replay line 1215, 1252 or 1352 individually on every trial where that condition rejects a near candidate. For the remaining sites listed in test_gates.py, restrict the targeted additional probes to varispeed failures before 500 ms and two-source or upper-only negatives. In either case the one switch applies to the complete input and every pitch, including earlier hypotheses. Further gate evidence from the general instrument suite is independent of this selection. A change in the status string counts classification changes at one or more frames. Timing or pitch differences inside a category can alter the output digest without changing the string. Totals across lines cannot be summed as recovered trials.

## Recorded overlap and transfer checks

The first pickup pilot also enabled a microphone-specific recovery branch. The comparison includes a second build with the extra dominance checks in splitBassPair and a third build routing only the source memory and two common-divisor vetoes to pickup. Compare these with the v016 release built from its actual sources. The v015, pilot and v016 synthetic commands above are complemented by the following.

~~~bash
for version in strict routed; do
  python3 "$T/partners.py" --app "$APP15" --core "$CORE15" --work "$W" --out "$V" --version "$version"
done
for version in v015 routed; do
  python3 "$T/recorded.py" --app "$APP15" --core "$CORE15" --audio "$AUDIO" --work "$W" --out "$V" --version "$version"
done
python3 "$T/shifted.py" --app "$APP15" --core "$CORE15" --audio "$AUDIO" --work "$W" --out "$V" --version v015
for panel in recorded shifted; do
  python3 "$T/$panel.py" --app "$APP16" --core "$CORE16" --audio "$AUDIO" --work "$W" --out "$V" --version v016
done
~~~

For each instrument or technique, select a single clip per key with at least 900 ms available and the smallest absolute spectral guide offset up to 20 cents. For each interval keep at most four evenly spaced eligible pairs, with a low enough starting key to put a possible false root or an intended destination in the bass. The source labels and levels, but no engine outputs, determine the arrangement. Each voice has a 20 ms faded lead. Normalize the first 200 ms of each voice to the same RMS, space onsets by 460 ms, exponentially taper the previous tone after the second attack and set the peak to 0.08. Check 70 rising fifths, 33 falling octaves and 23 descents by 19 semitones. The last two test the risk of suppressing a real lower note. The two pickup profiles each receive identical 48 kHz audio. The target is the catalog spectral guide for the arriving note. The suspected false root is one octave below the incumbent for the rising fifth. For downward tests, the suspect is an octave below the new target.

The shifted panel uses the same arrangements with two alternative renderings. The first uses 44.1 kHz, −31 cents globally and an additional +9 cents on the incoming note, onset spacing 330 ms, new level 0.62 times the prior and a 3.1 per second exponential tail decay rate. The second uses 48 kHz, +19 cents globally and an additional −14 cents on the incoming note, spacing 540 ms, gain 1.48 and decay rate 6.1. Both use a 0.05 peak and 154 ms initial lead. Rotate pickup Standard and Strong across trial and condition. Use the actual, rationally rendered shift when calculating the expected frequencies. No threshold was chosen using this shifted panel. It checks transfer under new conditions on shared source recordings. The recordings come from the expanded library and do not represent separate captures using a physical pickup.

After all panels are complete, run the following command to create the paired summary and check the trial keys, input identity, contract results, matching run flags and stored digests. Omit `--write` for a read-only archive check. The checker also works without audio or third-party Python dependencies.

~~~bash
python3 "$T/verify.py" --out "$V" --write
~~~
