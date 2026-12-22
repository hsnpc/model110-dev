# Portable MONO controls for v0.0.17

The scripts replay the v0.0.16 acceptance and diagnostic panels, with the original thresholds. The extra fourth-partial panel tests both genuine and spurious downward note changes. These controls are separate from the full-bank tail study and the new motion experiments.

## Verify the distributed tables

From the Dev kit root, run the read-only check below with Python 3.12 and assertions enabled. It compares case keys, counts, track lengths, archived v0.0.16 data, build digests and the result summaries. It also checks all 250 active historical suite outcomes, allowing a single explicitly reported wall-clock failure. This verifies tables and recorded verdicts. It does not invoke the native engine.

~~~bash
python3 tests/release17/controls/score.py --out validation/v017/controls
~~~

## Run the engines

Use the two Android source trees and the expanded RealAudio kit. These controls require no private videos. The host used GCC 14.2, GNU ar, Python 3.12, NumPy, SciPy, SoundFile or the bundled libsndfile reader, and FFmpeg with the Rubber Band filter. Keep the earlier release tests and validation folders in place. For source and audio identity checks, use the same compiler and FFmpeg builds. Start in the Dev kit root. The following example uses Bash.

~~~bash
set -eu
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$PWD/tests/release16"
APP16="$(realpath ../base16)"
APP17="$(realpath ../InstrumentTuner110_Android)"
AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
T=tests/release17/controls
LAB="$(mktemp -d)"
python3 tests/range/native.py --app-root "$APP16" --out "$LAB/v016"
python3 tests/range/native.py --app-root "$APP17" --out "$LAB/v017"
run_control() {
    local tag="$1" app="$2" stage="$3"
    python3 "$T/replay.py" "$stage" --app "$app" --old-app "$APP16" \
        --core "$LAB/$tag/core.a" --old-core "$LAB/v016/core.a" \
        --audio "$AUDIO" --work "$LAB/work-$tag" --out "$LAB/result-$tag"
}
for stage in fixtures daily live field bounds acoustic retention ambient dynamics low_rates; do
    run_control v016 "$APP16" "$stage"
done
python3 "$T/score.py" --out "$LAB/result-v016" --baseline --write
mkdir -p "$LAB/work-v017/acoustic"
cp "$LAB/work-v016/acoustic/"{*.f32,fixtures.csv} "$LAB/work-v017/acoustic/"
for stage in daily live field bounds acoustic retention ambient dynamics low_rates gemini timing; do
    run_control v017 "$APP17" "$stage"
done
python3 "$T/fourth.py" --old "$LAB/work-v016/field/build/jobs" \
    --new "$LAB/work-v017/field/build/jobs" --out "$LAB/result-v017/fourth"
python3 "$T/score.py" --out "$LAB/result-v017" --write
python3 "$T/score.py" --out "$LAB/result-v017"
~~~

The baseline invocation produces temporary tables with the same filenames as the candidate invocation. Its score check requires the v0.0.16 core hash and v0.0.16 values. The acoustic replay checks every rendered PCM digest, including 510 unique waveforms in 570 waveform and routing combinations across four profiles. The field and retention panels use the previous release's frozen manifests. Legacy scripts restricted to old file labels run in isolated work directories and link the archive supplied on the command line. Only the result names are updated. The first Gemini suite verdict stays in the report. If the historical wall-clock budget fails, a separate single-suite repeat can be recorded once under low host load with `run_control v017 "$APP17" repeat`. The independent two-clock probe keeps the thread CPU and elapsed times for both build orders.

## Interpreting the fourth-partial panel

The driver sends native float32 PCM to automatic mic MONO with Standard or Strong suppression. It bypasses callback gain. Each of eight scenes starts with a stable 4f and two upper partials. Eight off-grid fundamentals from 25.7 to 40.6 Hz straddle the 26 Hz and 160 Hz decision boundaries. Two starting phases, sample rates, references and hop alignments are paired, giving 32 trials per scene. The paired settings do not isolate effects of the clock and reference independently.

- Tail, near-pair and rearticulation keep 4f as the intended note. The two latter cases add weak components near 3f and 7f, displaced by +12 and −10 cents.
- The next-semitone case replaces the carrier with one a semitone higher. Full and rolled spectra require a downward handoff by two octaves. The deliberately ambiguous weak pair contains only 3f, 4f and 7f, with 4f dominant. Its score uses mathematical f as a diagnostic label.
- Mute expects an unvoiced output. Every other pitch match uses ±45 cents. A run needs three consecutive hops. Pre-attack establishment is measured over the last 240 ms. Acquisition uses 0–600 ms after the change. Late match and late wrong runs use 300–700 ms and can both occur in the same trial. An unvoiced frame is a gap, separate from a wrong voiced estimate.

The reported runs use native frame outputs. They do not establish strobe visibility or user-perceived latency on a phone.

### Additional fading spectra

A separate 144-trial panel uses six new fundamentals from 26.8 to 39.4 Hz and two new clock/phase combinations. All start with 4f, 8f, 12f, 16f and 20f at relative amplitudes 1, 0.31, 0.22, 0.15 and 0.10. The envelope decays exponentially. Two controls retain the carrier with or without detuned neighbors. Four other scenes rotate the phase of all carrier harmonics by 0.47 rad and reduce the new level to 72% over 12 ms. The first adds detuned lines near 3f and 7f and expects 4f. Two require f with only a weak or medium pair of exact 3f and 7f lines beside the upper harmonics. The last supplies a clear full lower series. The weak and medium exact pairs are mathematical missing-fundamental checks. A listener could hear the dominant carrier as a separate pitch.

This follow-up was defined after the narrower candidate was built. The 256 original handoff trials were used in development and are reported separately. The optional archived `fourth-pilot.csv` records an earlier build that was dropped. It is not regenerated from either released source tree.
