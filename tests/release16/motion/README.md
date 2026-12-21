# MONO tuning motion and beat interference

Use Python 3.12, GNU C++17, NumPy, SciPy and SoundFile on little-endian Linux. The capture host used a read-only libsndfile adapter. No clips or compiled executables are part of this kit.

## Reproduction

Work in the Dev root with the unchanged motion9 generators and historical archives present. For each build use the portable archive produced from that app's source, with the matching headers. Set AUDIO to the external expanded library. Keep Python assertions enabled.

~~~sh
set -eu
T=tests/release16/motion
V=validation/v016/motion
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
LAB="$(mktemp -d)"
for tag in v015 v016; do
    export APP="$(realpath "../$tag/InstrumentTuner110_Android")"
    export SCRATCH="$LAB/$tag"
    mkdir -p "$SCRATCH"
    python3 tests/range/native.py --app-root "$APP" --out "$SCRATCH/native"
    export CORE="$SCRATCH/native/core.a"
    bash "$T/legacy.sh"
    bash "$T/extended.sh"
    python3 "$T/score16.py" --scratch "$SCRATCH" --tag "$tag" --out "$LAB/results"
done
python3 "$T/attacks.py" --baseline "$(realpath ../v015/InstrumentTuner110_Android)" \
    --candidate "$(realpath ../v016/InstrumentTuner110_Android)" \
    --old-core "$LAB/v015/native/core.a" --new-core "$LAB/v016/native/core.a" \
    --audio "$AUDIO" --scratch "$LAB" --out "$LAB/results/composite-differences.csv"
python3 "$T/legacy_delta.py" "$LAB/results"
python3 "$T/eligibility.py" "$LAB/results"
python3 "$T/check.py" "$LAB/results"
~~~

To validate the included digests, input pairing and summary tables without native replay, use `python3 tests/release16/motion/check.py validation/v016/motion`. This does not estimate acoustic truth or verify the compiled Android app.

## Four established panels

The original motion9 programs regenerate 546 synthetic trials, 60 sustained unequal pairs, 32 transitions over ringing tails and 738 movements imposed on 82 real recordings. The archived comparison validates decompressed frame digests on v0.0.15. For v0.0.16 a matching digest reuses the historical stream, otherwise the changed stream is included. The four paths also use historical settings including direct MIC Standard at −66 and Strong at −68 dBFS. The synthetic tests include pickup cases. See the original [recorded motion protocol](../../motion9/recorded/README.md).

The strict recorded metric requires three successive relative readings past the first half of the ramp. It dates the response at the first reading of that run. Settlement dates the third of three late readings within the smaller of 1 cent and a quarter of the final change. Frame records include missing measurements. Overlap hits require three readings of the newer note within 50 cents. Fixed AM and unequal-pair diagnostics select frames after 650 ms where the smallest modeled partial envelope is at most 0.20. AM deviations use the imposed frequency as reference. Two-source excursion is distance outside the interval between the two physical frequencies. Instantaneous mixed-signal phase can leave that interval even if both sources are still.

## New recordings with amplitude minima

From the screened corpus excluding the previous 82 recordings, select six clips in each of eight families with at least 1.19 s after onset and MIDI at most 107. Selection prioritizes available registers and instruments and breaks ties by a fixed hash of the clip ID. The 48 clips are separate from the earlier motion set but can occur in other tests. Use one of six paired tunings per clip, rotating A4 values 390, 415, 432, 442, 466 or 490 Hz and noninteger offsets −37.7, +19.2, +49.7, −49.3, +36.5 or −25.1 cents. Durations and inharmonic partials follow the warped source. The schedule covers 44.1 and 48 kHz, with direct MIC Standard −66, Pro Strong −66 and Basic Strong −68 dBFS. No Android gain, HAL effects or UI are emulated. These paired settings do not independently identify reference or rate effects.

The source is low-pass filtered and interpolated at 16× with a continuous phase integral, with 400 ms before onset and 990 ms after. A dry control preserves the source envelope. A fixed control applies a 2.5 Hz amplitude cycle starting at 200 ms with a minimum of about 2% at 400 and 800 ms. This models amplitude dips, not independent sources. Four more variants preserve that modulation while pitch moves in alternating directions.

| Path | Absolute change in cents | Ramp after onset |
| --- | ---: | ---: |
| trough | 3 | 400–600 ms |
| fast | 18 | 360–440 ms |
| slow | 12 | 220–780 ms |
| late | 5 | 680–800 ms |

Three-reading midpoint and settling measurements use the fixed AM control at the mapped source time, with interpolation only between valid samples. A valid pair needs both frequencies within 50 cents of the appropriate catalog guide including its estimated source offset. That is an approximate coarse check. The pre-ramp numerical output must match the fixed control. Settlement starts at least 100 ms after motion ends and uses the scaled tolerance above. Early crossings remain in the distribution and are counted explicitly. The AM-only static comparison measures excursions from the dry control at times with imposed envelope at most 0.20 after 300 ms. On moving cases this difference can also reflect normal lag. Dry rows use those same timestamps as a control. Missing and off-guide frames are counted separately. Unknown source drift, short treble decays and time alignment limit sub-cent interpretation.

## New two-string controls

Each signal has six decaying partials per component. One string has fixed frequency f and relative amplitude 0.48 or 0.88. The louder string starts up to 24 cents or 2.47 Hz higher, whichever gives closer spacing. At 900 ms the two fundamentals are in phase opposition. The louder string stays fixed, rises 12 cents, or closes to unison over 350 ms. Each of six keys is shifted under three reference and rate settings. These 108 synthetic streams run under the three profiles above.

Use the instantaneous interval between the physical components for excess beyond half a cent. Valley frames have first-harmonic envelope at most 0.40 after 600 ms. Moving trials can leave the interval through ordinary tracking delay. Inspect the static rows separately. Opening crossings are eligible only when the louder string was within 1 cent for three consecutive readings in the 180 ms before the turn. Closing already has a string at the target. Report post-motion interval recovery and agreement with the moving string instead of assigning a crossing to an ambiguous mixed signal. A late hit needs three samples within 1 cent after 1,450 ms.

New reports retain each trial's input and complete 30-column native output SHA-256, summaries, and reduced per-hop data. A row is a profile and condition, not a separate recording. A successful midpoint need not imply accurate settlement, and the reverse is also possible.

## Early turns and vibrato

A further 360 synthetic profile trials combine five MIDI pitches, two coupled reference/rate/direction settings, two vibrato depths and six paths. At a 48.3 or −47.1 cent base offset the tests hold steady, move just after attack, stop then restart, overshoot and come back, accelerate, or reverse. Curves are in shapes.py. The reference center is either unmodulated or carries 10 cents of sinusoidal vibrato at 5 Hz. Only the host measurement averages one approximate vibrato cycle in a trailing 200 ms window. Missing samples invalidate this estimate. The engine does not receive that smoothed signal. This deliberate measurement lag makes its midpoint times unsuitable for direct comparison with the historical delay metric.

A three-reading crossing uses the initial direction and midpoint and must precede reversal. The pause check requires three successive center estimates accurate to 1 cent before the turn resumes, after allowing 200 ms from the first plateau. The final settlement check uses the same tolerance after a 250 ms grace interval. Summary rows separate fixed from moving and list late missing, unscorable, outlying and incorrect center readings.

## Eligibility and failed measurements

In each version, `composite-opportunity.csv` accounts for every recorded turn. Failures are assigned in order. A window failure lacks three timestamps. A control failure has no consecutive in-guide run on the mapped, unwarped AM control. A rendered failure has no three simultaneous near-guide readings in the control and moved signal. A criterion failure has paired coverage but misses the midpoint or settling criterion. This is a diagnostic classification using the stored microsecond times. Short late windows and acoustic decay can still reduce opportunities. No category is removed from the total.
