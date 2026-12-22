# v0.0.17 tuning response

Use the Dev root on x86-64 Linux with Python 3.12, NumPy, SciPy, libsndfile and GNU C++17. Keep assertions enabled. APP16 and APP17 are absolute paths to the corresponding unpacked Android source trees. AUDIO is the external, expanded InstrumentTuner110_RealAudio directory including sources.csv. This run uses the unchanged v016 baseline tables distributed in validation/v016/motion/v016. Host replays bypass the device microphone and Android callbacks.

~~~bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/tests/release16/motion:$PWD/tests/release16"
export AUDIO
R=tests/release17/motion
WORK="$(mktemp -d)"
OUT="$WORK/results"
python3 tests/range/native.py --app-root "$APP16" --out "$WORK/v016"
python3 tests/range/native.py --app-root "$APP17" --out "$WORK/v017"
export APP="$APP17" CORE="$WORK/v017/core.a" SCRATCH="$WORK/legacy"
bash tests/release16/motion/legacy.sh
bash tests/release16/motion/extended.sh
python3 "$R/review.py" --scratch "$SCRATCH" --out "$OUT"
python3 "$R/sensitivity.py" "$OUT"

python3 "$R/holdout.py" --app "$APP16" --core "$WORK/v016/core.a" --out "$WORK/sweep16"
python3 "$R/holdout.py" --app "$APP17" --core "$WORK/v017/core.a" --out "$WORK/sweep17"
python3 "$R/check_holdout.py" --v016 "$WORK/sweep16" --v017 "$WORK/sweep17" --out "$OUT"
python3 "$R/recorded_holdout.py" --audio "$AUDIO" --out "$OUT" \
    --v016 "$APP16" "$WORK/v016/core.a" --v017 "$APP17" "$WORK/v017/core.a"
python3 "$R/static.py" --audio "$AUDIO" --out "$OUT" --current "$OUT/composite-trials.csv" \
    --v016 "$APP16" "$WORK/v016/core.a" --v017 "$APP17" "$WORK/v017/core.a"
~~~

## Branch attribution

The attribution diagnostic rebuilds the two changes independently. Use fresh scratch trees. The post-dip fields are at the end of the MONO class. The motion variant combines v016 with the shipping post-dip fields and strobe unit. The second variant keeps the candidate detection and decay paths, and uses the v016 strobe unit. The two trailing post-dip fields remain unused in that build. Link one complete library per variant. Build digests and floating-point traces may depend on the toolchain. The attribution check expects exact archived output hashes from the capture toolchain.

~~~bash
cp -R "$APP16" "$WORK/motion"
cp -R "$APP17" "$WORK/decay"
S=app/src/main/cpp/mono
cp "$APP17/$S/strobe.cpp" "$WORK/motion/$S/"
cp "$APP16/$S/strobe.cpp" "$WORK/decay/$S/"
python3 - "$WORK/motion/$S/mono_engine.hpp" "$WORK/decay/$S/mono_engine.hpp" <<'PY'
from pathlib import Path
import sys
old,new=map(Path,sys.argv[1:])
anchor="    double recoveredHz_ = 0.0, recoveredTarget_ = 0.0;\n"
a,b=old.read_text().split(anchor)
_,d=new.read_text().split(anchor)
assert d.endswith(b) and "postDipHz_" in d and "postDipHz_" not in b
old.write_text(a+anchor+d)
PY
python3 tests/range/native.py --app-root "$WORK/motion" --out "$WORK/motion-lib"
python3 tests/range/native.py --app-root "$WORK/decay" --out "$WORK/decay-lib"
python3 "$R/attribution.py" --audio "$AUDIO" --out "$OUT" --current "$OUT/composite-trials.csv" \
    --v016 "$APP16" "$WORK/v016/core.a" --v017 "$APP17" "$WORK/v017/core.a" \
    --motion "$WORK/motion" "$WORK/motion-lib/core.a" --decay "$WORK/decay" "$WORK/decay-lib/core.a"
python3 "$R/verify.py" "$OUT"
~~~

If a previous candidate replay is also available, run `python3 "$R/candidates.py" "$PREVIOUS" "$OUT"` to regenerate candidate-check.csv. Both folders must contain the review and sweep outputs. Each historical frame digest covers the decoded CSV including its header. Each stream panel digest covers its ordered PCM and output SHA-256 pairs, joined by a comma per line, with no final newline. The intermediate executable and full intermediate traces are excluded from the kit.

## How to read the panels

- The inherited synthetic, unequal beat, overlap, recorded, amplitude modulation (AM), duet and trajectory panels use the same drivers, generators and scoring rules as v016. See [the original protocol](../../release16/motion/README.md). The v017 collector verifies input keys and PCM digests where available, and compares per-stream changes. For synthetic, unequal beat and overlap cases it checks the decoded frame hash against the archive. Equal numeric streams are referenced by digest. The historical equal_archive key compares against v015. Use same_as_v016 for the direct comparison. The check command at the end of the attribution block can also run directly against validation/v017/motion without any audio or rebuild.
- The 48-source composite panel pairs each time-warped movement with a control having the same AM. The signed travel comes from resampling. Each endpoint error subtracts the time-mapped control and the imposed shift. Midpoint success requires three consecutive readings over half the displacement in the intended direction. Settlement requires three consecutive readings within the smaller of one cent and one quarter of the travel, starting at least 100 ms after the ramp. The fixed-AM control uses a dry reference. Common frames require both releases to have a rendered estimate and a mapped control within 50 cents of their guides. The file paired-summary.csv reports endpoint occupancy, reverse displacement past tolerance, overshoot beyond tolerance, mean absolute error and common three-reading opportunities. For fixed AM it reports only envelope minima after 300 ms with gain no higher than 0.20. The shorter late turn has only four endpoint observations per trial.
- The companion common-control-summary.csv freezes the mapped control from v016 for both outputs. A valid pair requires this control and both moving versions to pass the same 50-cent checks. The last3 count requires all three terminal frames. The tail3 count allows the final frame to be missing but still requires the preceding three consecutive frames. The jumps5 count tests an absolute change over five cents in the paired error relative to the imposed movement between adjacent valid frames from ramp start. The backward5 count tests a signed step over five cents against the commanded direction in the measured displacement. A fast intentional correction can also register a jump.
- In open-endpoints.csv, prelock, interval and hit3 use previous, late interval and late moving-string runs of three estimates within one cent. Held requires the moving line within one cent in at least 75% of all final 300 ms frames. Each opening has 13 such frames. The independent two-component experiment is [documented separately](../duets/README.md).
- For the new disjoint panel select three recordings in each of eight families. Exclude upstream hashes shared with both earlier recorded motion panels, the paired fade anchors and partners, and the experimental paired recordings. Favor diverse instruments and bands within MIDI 50–104 with at least 1.19 seconds available and catalog deviation within 25 cents. Reapply the late ±5-cent, 120 ms travel ending at the second minimum as well as dry and fixed-AM controls. These are distinct from the composite development sources. The recordings can appear elsewhere in bank-wide regression tests.
- The independent sweep uses seed 7301295 with 36 off-grid source configurations. For each, synthesize a dry turn, the same turn with AM, fixed AM, and a stationary two-source mixture. Repeat with Standard, Pro Strong and Basic. The motion spans ±0.5, ±1, ±3, ±5, ±10 and ±20 cents with durations between 80 and 800 ms. Ramp endpoints fall at a dip, a rising flank or a crest. Beat rates are 0.25, 1.1, 2.2, 2.8, 4.1 and 6 Hz. Random A4 values span the supported range and pitches include additional independent offsets. This is a sparse design with shared waveforms across modes.
- Sweep timing records the first of three consecutive midpoint readings and the third of three within tolerance from the end of travel. Occupancy and time outside tolerance use the final 500 ms after a 100 ms allowance. A held endpoint requires 75% of these readings within tolerance. The stationary pair uses distance outside its physical interval. Single-voice strobe statistics use the 1f–4f readings from turn start with confidence at least 0.48 and a carrier within 50 cents. Opposite signs require absolute true error above one cent and a reported deviation greater than 0.25 cent in the wrong direction. A large residual is a wrapped phase-step error above π/2 relative to the integral of the known source minus the target over consecutive eligible frames with the same target. These are engine outputs, without UI animation or display timing.
