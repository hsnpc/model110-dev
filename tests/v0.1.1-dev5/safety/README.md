# Guard replay for v0.1.1-dev5

[Paired results](../../../validation/v0.1.1-dev5/safety/README.md)

Run from the extracted Dev directory on Linux. Use Python 3.12 with NumPy, SciPy and SoundFile or the supplied adapter, a C++17 compiler, GNU ar, Bash and Node.js. Keep Python assertions enabled. The prior native manifests were made with GCC 14.2 and NumPy 2.3.5. The preflight checks fail if the reference build or captures differ.

Use separate directories for the two original Android trees. The private 48 kHz streams are 2594.f32, 2607.f32 and 2608.f32, decoded as in the [field guide](../../v0.1.1-dev3/motion/README.md). Both packages omit recordings. The [dev4 inputs](../../../validation/v0.1.1-dev4/build/inputs.sha256) include the original videos and companion bank. The dev5 confirmation table supplies the changed transition set for the separate display check.

~~~bash
export BASE_APP=/absolute/path/to/dev4/InstrumentTuner110_Android
export FINAL_APP=/absolute/path/to/dev5/InstrumentTuner110_Android
export AUDIO=/absolute/path/to/InstrumentTuner110_RealAudio
export FIELD_PCM=/absolute/path/to/decoded-recordings
export PYTHONPATH="$PWD/tests/release18/prestudy/utils:$PWD/tests/release16"
export JOBS=2 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
w="$(mktemp -d)"
export BASE_RUN="$w/base" WORK_RUN="$w/candidate" REPORT="$w/paired"
export CONFIRM="$PWD/validation/v0.1.1-dev5/curves/confirm.csv"
t=tests/v0.1.1-dev5/safety
python3 tests/range/native.py --app-root "$BASE_APP" --out "$BASE_RUN/native"
python3 tests/range/native.py --app-root "$FINAL_APP" --out "$WORK_RUN/native"
ENGINE=dev4 bash "$t/replay.sh" valley drift beats continuity reversals short long travel controls field score preflight
ENGINE=dev5 bash "$t/replay.sh" valley drift beats continuity reversals short long travel controls field earlier
python3 "$t/field.py" "$BASE_RUN" "$WORK_RUN" "$REPORT"
bash "$t/replay.sh" verify-beats native adjacent sensitivity minima neighbor rings transitions additional motion
export BASE_TRACES="$w/holdout/traces.npz"
python3 tests/v0.1.1-dev3/holdout/capture.py --app "$BASE_APP" --core "$BASE_RUN/native/core.a" \
    --audio "$AUDIO" --work "$w/holdout" --jobs "$JOBS"
bash "$t/replay.sh" selected
~~~

For a shared direct long run from the same core, copy its long and traces directories into the relevant motion/dev4 or motion/dev5 directory in scratch. Substitute long-score for long. Discard temporary files only after replay. The paired scorer verifies the engine hash and all stream identities before reading the score tables. In the reported run, the original dev4 captures were verified and reused. The new valley and delayed adjustment controls were measured directly on both engines. The dev4 verification matches the archived beat, reversal and continuity digests in order, every short score column, the interruption/reset control files and the seven general motion panels. Earlier short controls intentionally use the archived dev3 dry column in both engines. Each build's own control is also checked. Historical file and column names in scratch such as dev2 and v018 belong to older runner interfaces. The final comparison labels are dev4 and dev5.

## Added tests

- **valley.py** uses the six distinct waveforms in the 16 observed dev4 post-stop maximum-duration exits. Each profile and seed combination is replayed with a second component at 72% and 98% of the first. The second line fades in from 65 to 110 ms. Its fundamental is in opposition to the first at +170 or +310 ms. Separation is 1.55, 2.15 or 2.85 Hz with sign determined by seed. The pitch command is either zero or a four-cent movement in either direction over 102 ms, starting 42 ms before that opposition. The two frequencies keep a fixed separation in hertz. These are controlled mixtures with a known range of valid component frequencies. Opposing fundamentals can leave strong even harmonics.
- The 192 trials measure missing observations and excursions from +110 through +630 ms, including a separate ±48 ms band around opposition. The range error is zero between the component frequencies. Step error subtracts the commanded primary movement from each observed step. The five-cent step threshold applies to both positive and negative residuals. Hold scores require every scheduled reading to be present and in range from 100 ms after the new movement until the end of the window. A matched zero-turn trial uses the same clock. The independent primary error records distance to the original component.
- **drift.py** repeats the 16 anchors with the same original waveform through +500 ms, then a constant envelope. After one second at rest, the pitch moves linearly over one second by ±0.25 cent, ±1 cent or zero. The continuous hold window is 100 to 600 ms after this second stop. Each turn has a matched no-turn control from the same time positions. A midpoint confirmation requires three successive differences from that control exceeding or equaling half the commanded movement in the commanded direction. Times are measured from the second start. Absolute error is checked against the physical command even if the corresponding dry output drifts.
- **rings.py** uses the packaged strobe code and the existing 60/120 Hz harness from [dev2](../../v0.1.1-dev2/strobe.cjs). Output includes two visible Basic rings or four Pro rings per display update. A speed difference exceeds 0.000001 bars/s. The transition test replays every differing member of the 729-case panel and verifies input and output digests. Optional --cache and --candidate arguments accept NPZ files of native 39-column callback matrices keyed by zero-based trial index. The loader reconstructs and checks the original CSV byte digest. Both routes use identical time and pitch inputs. A run without those options regenerates observations from the original drivers.
- The field verification reads all 81 raw callback files from each build and validates the player, engine, callback counts and content digests against the direct capture manifests. The controls use the historical frequency and duration tolerances for each panel. See [settlement](../../v0.1.1-dev4/settle/README.md), [motion](../../v0.1.1-dev2/motion/README.md) and [dev4 checks](../../v0.1.1-dev4/README.md) for trial definitions. Relative timing and hold scores use comparable observations. Added and lost coverage are separate columns. Full-precision engine streams can differ even if rounded score tables match.


## Adjacent movements

The historical beat table scores 610–1,510 ms after onset. The adjacent report adds the entire replay and a window within 48 ms of fundamental opposition. A step requires two consecutive voiced readings and uses the window of the second reading. Subtracting the movement of the interval midpoint in cents gives a residual for the moving mixtures. This diagnostic midpoint cannot identify which string a listener would choose. Fixed mixtures have zero commanded step. The full replay includes the quiet pre-roll and acquisition. Use the scheduled row to compare missed detections with the original panel. All score and stationary columns must match before the comparison succeeds.

The neighbor check followed the first candidate. It varies the four affected stationary carriers from seeds 13, 14, 22 and 32 by −27.33 or +33.81 cents. Each combines two or three fixed lines. The relative amplitudes range from 0.78 to 1 in both directions. Original frequency spacing is scaled by 0.873 or 1.159 and phase opposition occurs at 473 or 939 ms. The sample rate alternates between 44.1 and 48 kHz. The same 64 waveforms run through Standard, Pro Strong and Basic. Score 300–1,510 ms and the separate 48 ms band on either side of phase opposition. This follow-up uses deliberately related stimuli. It is a sensitivity check on the observed failure. The verification step regenerates all 880 original beat inputs, confirms the PCM digests across 2,640 streams, reconstructs native callback digests, then rebuilds the tables in an independent directory. Host hashes for compressed captures use the uncompressed bytes.

In the fixed multi-line tests, a single scheduled phase minimum need not be the only minimum. The minima script uses the known fundamental phasors of all 660 stationary two- and three-line signals with their original amplitude ratios and individual decays. The magnitude of their complex sum is normalized by total component strength. The common amplitude envelope cancels in this ratio. Each local minimum is bracketed at one millisecond resolution, then refined using a three-point parabola on the squared magnitude. The magnitude at the phase anchor must reproduce the generated depth to 1e-8. The count includes each callback once for each window width, from +100 ms through the last callback. The nearest local minimum may differ from the scheduled anchor. No frequency movement is imposed on these signals.

The additional display run regenerates the delayed, valley and neighboring stationary tests. It verifies each PCM and direct stream digest. If two digests agree a single regenerated matching trace suffices for both display calculations. The remaining traces are regenerated separately. The app.js version must match across builds.

The selected display panel uses 42 earlier oscillator and recording streams. The `BASE_TRACES` file can also come from the dev4 historical holdout step in the parent replay script. The driver checks sampled clocks, matched dry values and equality of all non-pitch callback fields.

## First candidate

The [pilot](../../../validation/v0.1.1-dev5/safety/pilot/README.md) repeats only the beat diagnostics. Run the commands below after the dev4 capture. Use a temporary copy of the accepted source tree.

~~~bash
(
    cp -a "$FINAL_APP" "$w/first"
    patch -d "$w/first" -p1 < "$t/../pilot.diff"
    export FINAL_APP="$w/first" WORK_RUN="$w/pilot" REPORT="$w/paired/pilot"
    python3 tests/range/native.py --app-root "$FINAL_APP" --out "$WORK_RUN/native"
    bash "$t/replay.sh" beats beat-pair adjacent ablation sensitivity
)
~~~

The B and AD archives use the object substitution from the [stage script](../real/stages.py). The dev4 and dev5 columns under pilot label the dev4 and first candidate streams. The replay covers every stream that changed in the original comparison. The final sensitivity file is a deterministic recomputation from observed pitch changes. Each limit clips only the candidate difference relative to dev4.

## Additional control diagnostics

For the 60 unequal stationary cases, the earlier score starts at +650 ms. The supplemental comparison also covers the earlier segment of each replay and attributes a step to its second timestamp. The physical component frequencies are half the programmed spacing on either side of the reference. The original generator stores the normalized fundamental magnitude as h1_envelope.

~~~bash
python3 "$t/mix.py" "$BASE_RUN/motion/dev4" "$WORK_RUN/motion/dev5" "$REPORT"
~~~

The 432-case historical sweep has 108 fixed two-line inputs. Each uses a second line at the base plus the frequency spacing, with the same starting phase and a level ratio of 0.94. For the pair paths the programmed motion and location labels apply to the parallel single-line paths. The audit derives each actual fundamental minimum from relative phase. It examines all callbacks from onset, the window beginning 100 ms after the companion movement ends, and the union of ±48 ms bands around all minima from 100 ms after onset. The comparison requires matching historical scores including the single-line harmonic tables. Retain both auxiliary probe captures.

~~~bash
python3 "$t/pairs.py" "$BASE_RUN/motion/dev4" "$WORK_RUN/motion/dev5" "$REPORT"
~~~
