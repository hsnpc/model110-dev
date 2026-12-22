# Long movement audit and bass stress test

Run from the development tree on the same host toolchain used for the archived dev3 run. Set AUDIO to the bank directory containing catalog.csv and sources.csv. APP3 and APP4 point to the two Android projects. CORE3 and CORE4 point to the native host archives built from those projects. Set WORK to an empty absolute path. Python needs NumPy, SciPy and soundfile.

```sh
export PYTHONPATH="$PWD/tests/release18/prestudy/utils:$PWD/tests/release16"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
S="$PWD/tests/v0.1.1-dev4/settle"
R="$WORK/report"
for v in 3 4
do
  if [ "$v" = 3 ]
  then
    app="$APP3"
    core="$CORE3"
  else
    app="$APP4"
    core="$CORE4"
  fi
  run="$WORK/dev$v"
  python3 tests/release18/motion/panel.py --app "$app" --core "$core" --audio "$AUDIO" \
    --out "$run/long" --scratch "$run/traces" --workers 2
  python3 "$S/bass.py" --app "$app" --core "$core" --blind --out "$run/low.csv"
done
python3 "$S/stability.py" --base "$WORK/dev3" --candidate "$WORK/dev4" --audio "$AUDIO" --out "$R"
python3 "$S/filter.py" --base "$WORK/dev3" --app "$APP3" --core "$CORE3" --audio "$AUDIO" --out "$R"
python3 "$S/bass.py" --base "$WORK/dev3/low.csv" --candidate "$WORK/dev4/low.csv" --out "$R/bass.csv"
```

## Audit procedure

- To recover the dev3 cohort before any candidate work, omit `--candidate` in the stability command. Its roster digest must match the historical dev3 archive. Every capture must reproduce its PCM hashes and public probe digests across both builds. Unchanged non-pitch fields are required for comparisons. Keep both .npz files alongside the bass captures.
- The long panel uses five imposed movements and two matched controls at 44.1 or 48 kHz in Standard, Pro Strong and Basic. Each recorded family supplies twelve separate recordings. The generated controls supply known trajectories. Each mode of the same clip is a repeated measure. The `fixed` guide retains frozen v0.0.17 unturned responses mapped to source time. The `own` guide uses each build's own response. The `spectrum` guide uses a source-side harmonic estimate. All three add the imposed motion.
- The 100–600 ms window starts after each movement stops. Arrival requires three consecutive usable readings within the tighter of 1 cent or 25% of the imposed change. Eligible follow-up requires three consecutive usable readings strictly after confirmation. Departure requires three consecutive paired misses, with separate wider tests at 1 and 5 cents. The final three readings define terminal recovery. A historical hold requires at least 90% of scheduled frames and all final three in range. The existing paired mask retains only output and reference within 50 cents of the expected band. Missing observations interrupt these runs.
- In peaks.csv, freeze the dev3 confirmation and its largest subsequent absolute paired error, then measure both builds at those same positions. Use a dev4 anchor only on newly introduced departures. Control, spectrum and guide fields are changes in cents between those positions. Error fields compare changes against the same-order estimate. The classification belongs to the anchor version. Relative motion has a different meaning from absolute distance to the paired dry control.
- orders.csv independently measures peak displacement on the rendered waveform, using log-magnitude peak interpolation in centered Hann windows of 140 and 200 ms below 90 Hz or 60 and 100 ms otherwise. Orders 1–12 must have a local peak above 2.5% of the window maximum at both times. Two widths must agree within 2 cents. A cluster within 2 cents of the median must retain at least two orders and a strict majority of width-consistent orders. The median of that cluster is an offline guide. Blank cells indicate missing support, including positions too near the clip boundary.
- cases.csv stores individual scores. deltas.csv lists changed movement metrics as dev4 minus dev3, with absolute arrival times for each. frames.csv lists every changed pitch output, including any outside the scoring window. handoffs.csv applies the established four-hop recoil diagnostic at each run of consecutive changes, relative to dev3. These are comparative differences between builds. An output difference alone cannot establish when a particular internal correction stopped.
- filter.py is specific to the dev3 source layout and its host archive. It instruments a temporary copy of the phase and filter code. Hash equality with the uninstrumented driver is mandatory on all 119 affected movements and their 76 distinct controls. D counts post-dip outputs, M counts motion outputs, turn counts corrections in refineTurn, and called counts observed invocations. Filter equality uses a tolerance of 0.00001 cent.
- bass.py uses the fixed blind seed set to render 18 new bass configurations, four scenes per configuration and three modes. The fundamental is weak, the upper orders decay at independent rates, and static stretch is applied. Fixed scenes have an interfering 2f pair and no tuning. Turn scenes omit that pair and change pitch. Split scenes combine the two. Dip scenes also impose a 97.5% common notch. The commanded curve is the reference for every scene. Error totals and jumps use the interval from 100 ms before the start to 1,100 ms after the stop. Arrival requires three consecutive in-range readings after the stop. The 500 and 1,000 ms hold metrics require every scheduled reading, beginning at +100 ms, to be voiced and in range. These stricter metrics are separate from the historical panel.

## Additional audit of the internal candidate

`revision.py` compares the three direct captures used during development, including an interim build. This additional audit requires the original interim archive or its captures. It is independent of the two-build comparison above.

For each build, create the long, travel and control captures with `bash tests/v0.1.1-dev2/motion/replay.sh long travel controls`. Set APP, AUDIO, CORE, SCRATCH and JOBS as in the host workflow. Keep a separate SCRATCH folder per build. Produce the matching blind bass captures as above. Run the comparison using those three capture directories and their blind bass CSV files.

```sh
python3 "$S/revision.py" --dev3 "$WORK/dev3" --pilot "$WORK/pilot" --dev4 "$WORK/dev4" \
  --bass "$WORK/dev3/low.csv" "$WORK/pilot/low.csv" "$WORK/dev4/low.csv" --out "$R/revision.csv"
```

The script pins the historical core hashes from the original motion captures. Each result row records the number of changed streams and a SHA-256 digest of the manifest or decompressed frame table. The extra bass test uses stream and waveform digests in each CSV. Its raw tables have no embedded core identifier.
